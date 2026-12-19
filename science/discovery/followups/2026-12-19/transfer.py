"""Exploratory chronological transfer. Select each position's slope on early visits only."""
from robustness import study,ranks,base,lead,names
from observe import read,write,table
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np

def evaluate(bank,slopes,beam):
    train=bank[:,beam,:20].max(axis=1)
    idx=np.argmax(train,axis=0)
    # A baseline using the GBT slope at every position has the same 21 late visits.
    fixed=int(np.flatnonzero(slopes==lead['rate_hz_s'])[0])
    records=[]
    for j,k in enumerate(idx):
        for model,i in [('early_peak',k),('GBT',fixed)]:
            v=bank[i,beam,20:,j]
            control=bank[i,1-beam,20:,j]
            records.append(dict(beam=beam,method=model,offset_bins=int((j-40)*12),
                slope_hz_s=float(slopes[i]),early_peak=float(train[i,j]),late_peak=float(v.max()),
                late_median=float(np.median(v)),late_wins=int((v>control).sum()),
                late_median_difference=float(np.median(v-control)),late_peak_scan=names[20+v.argmax()]))
    for r in records:
        for field in ('early_peak','late_peak','late_median','late_wins','late_median_difference'):
            r[field+'_rank']=sum(x['method']==r['method'] and x[field]>=r[field] for x in records)
    return records

if __name__=='__main__':
    slopes=np.arange(-40,41)/20
    with ProcessPoolExecutor(3,mp_context=get_context('spawn')) as pool:
        bank=np.stack([m for rate,m in pool.map(study,slopes)])
    assert bank.shape==(81,2,41,81) and np.isfinite(bank).all()
    ref=read(base/'robustness.json')
    assert ranks(bank[:,0].max(axis=0))==ref['free']
    r=evaluate(bank,slopes,0)+evaluate(bank,slopes,1)
    anchor=[e for e in r if e['offset_bins']==0]
    assert anchor[1]['late_peak_rank']==ref['last21']['rank']
    table(base/'transfer.csv',r)
    peak=np.unravel_index(bank[:,0,:,40].argmax(),(81,41))
    write(base/'transfer.json',dict(early_visits=20,late_visits=21,anchors=anchor,
        full_search_best_slope=float(slopes[peak[0]]),full_search_best_scan=names[peak[1]],
        full_search_rank_without_winner=ranks(np.delete(bank[:,0].max(axis=0),peak[1],axis=0))['rank']))
