import sys
"""Exploratory sensitivity of the ATA result to scan removal and drift choice."""
from observe import HERE,ROOT,read,write,table
from ata_low import analyze
from ata_holdout import aggregate
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np

base=HERE/sys.argv[2]
lead=read(base/'selection.json')
k=lead['candidate_id']
data=read(base/'ata-samples.json')
names=sorted(data[k])
def study(rate):
    rows=analyze(data,{k:(lead['anchor_mhz'],rate,lead['duration_s'])},ROOT/'ata')
    summary,by=aggregate(rows)
    peak=np.full((2,len(names),81),-np.inf)
    for r in rows:
        index=(r['target_beam'],names.index(r['scan']),40+r['anchor_offset_bins']//12)
        peak[index]=max(peak[index],r['margin'])
    return rate,peak
def ranks(x):
    v=x.max(axis=0)
    wins=(x>=np.sort(x,axis=1)[:,-4,None]).sum(axis=0)
    m=np.median(x,axis=0)
    return dict(maximum=float(v[40]),rank=int((v>=v[40]).sum()),median_rank=int((m>=m[40]).sum()),
                top4=int(wins[40]),count_rank=int((wins>=wins[40]).sum()))
if __name__=='__main__':
    records=[]
    combined=None
    with ProcessPoolExecutor(4,mp_context=get_context('spawn')) as pool:
        for slope,v in pool.map(study,[i/20 for i in range(-40,41)]):
            for i in range(2):
                records.append(dict(rate_hz_s=slope,beam=i,**ranks(v[i])))
            if slope==lead['rate_hz_s']: fixed=v
            combined=v if combined is None else np.maximum(combined,v)
    assert ranks(fixed[0])['rank']==read(base/'ata-summary.json')['0']['rank_of_81']
    deletion=[]
    for i,name in enumerate(names):
        deletion.append(dict(removed=name,**ranks(np.delete(fixed[0],i,axis=0))))
    table(base/'drift.csv',records)
    table(base/'deletion.csv',deletion)
    result=dict(fixed=ranks(fixed[0]),reverse=ranks(fixed[1]),free=ranks(combined[0]),
        free_reverse=ranks(combined[1]),without_strongest=deletion[int(fixed[0,:,40].argmax())],
        first20=ranks(fixed[0,:20]),last21=ranks(fixed[0,20:]))
    write(base/'robustness.json',result)
    print(result)
