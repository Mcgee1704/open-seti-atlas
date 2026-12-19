"""Post-selection diagnostic for the 7181 MHz visit. Compare both beams at all 81 positions."""
import sys
from robustness import study,base,lead,names
from observe import read,write,table
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np

if __name__=='__main__':
    assert sys.argv[2]=='previous'
    rates=np.arange(-40,41)/20
    with ProcessPoolExecutor(3,mp_context=get_context('spawn')) as pool:
        bank=np.stack([m for rate,m in pool.map(study,rates)])
    winner=bank.argmax(axis=0)
    free=bank.max(axis=0)
    near=np.abs(rates-lead['rate_hz_s'])<=.10000001
    records=[]
    for mode,cube in [('fixed',bank[rates==lead['rate_hz_s']][0]),('near',bank[near].max(axis=0)),('free',free)]:
        for i in [0,1]:
            for j in range(81):
                v=cube[i,:,j]
                order=np.argsort(-v)
                records.append(dict(mode=mode,beam=i,offset_bins=(j-40)*12,maximum=float(v[order[0]]),
                    second=float(v[order[1]]),scan=names[order[0]],free_slope=float(rates[winner[i,order[0],j]]),
                    max_rank=int((cube[i].max(axis=0)>=v.max()).sum()),
                    second_rank=int((np.sort(cube[i],axis=0)[-2]>=v[order[1]]).sum())))
    table(base/'slope-controls.csv',records)
    anchor=[r for r in records if r['offset_bins']==0]
    cutoff=anchor[2]['maximum']
    assert abs(cutoff-4.778463355375249)<1e-6
    result=dict(anchors=anchor,exceeding_at_any_slope=[int((x.max(axis=0)>=cutoff).sum()) for x in free],
                exceeding_at_near_slope=[int((x.max(axis=0)>=cutoff).sum()) for x in bank[near].max(axis=0)],
                tested_rates=rates[near].tolist(),selection='Exploratory after viewing the two highest free contrasts. No calibrated false alarm probability.')
    write(base/'slope-controls.json',result)
