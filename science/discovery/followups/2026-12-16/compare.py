"""Preserve entire pointings when exchanging role labels. Bootstrap whole blocks."""
from collections import Counter
import csv
from itertools import combinations
import numpy as np
from observe import OUT, HERE, read, write, table

prior = HERE.parent/'2026-12-15'
def rows(p):
    with p.open() as fp:
        return list(csv.DictReader(fp))

scans=['0045','0046','0047','0048','0049','0050']
groupings=list(combinations(scans,3))
paired=[g for g in groupings if all(len(set(g)&set(scans[i:i+2]))==1 for i in [0,2,4])]
def report(folder):
    events=rows(folder/'events.csv')
    keys=set((e['scan'],e['window_id']) for e in events)
    blocks=sorted({int(e['window_id'].split('-b')[1].split('-')[0]) for e in events})
    assert len(keys)==len(events)==len(blocks)*192
    assert {e['scan'] for e in events}==set(scans)
    assert all(float(e['threshold'])==5.359151704977687 for e in events)
    count=Counter((int(e['window_id'].split('-b')[1].split('-')[0]),e['scan'])
                  for e in events if float(e['score'])>float(e['threshold']))
    v=np.array([[count[b,s] for s in scans] for b in blocks])
    on=v[:,::2].sum(axis=1)
    off=v[:,1::2].sum(axis=1)
    delta=(on-off)/96
    ix=np.random.default_rng(20261216).integers(0,len(v),(20000,len(v)))
    def tally(g):
        return int(sum(v[:,scans.index(s)].sum() for s in g))
    rec=dict(blocks=blocks,windows=len(events)//6,counts=dict(zip(scans,v.sum(axis=0).tolist())),
        on=int(on.sum()),off=int(off.sum()),n_per_role=len(events)//2,
        delta=float(delta.mean()),delta_block_interval_95=np.quantile(delta[ix].mean(axis=1),[.025,.975]).tolist(),
        pair_differences=(v[:,::2]-v[:,1::2]).sum(axis=0).tolist(),
        at_least_of_20=sum(int(tally(g)>=on.sum()) for g in groupings),
        at_least_of_8=sum(int(tally(g)>=on.sum()) for g in paired))
    return rec,[dict(block=b,**dict(zip(scans,values.tolist()))) for b,values in zip(blocks,v)]
old,oldrows=report(prior/'fourth')
new,newrows=report(OUT)
assert (old['on'],old['off'])==(128,92)
assert not set(old['blocks'])&set(new['blocks']) if OUT==HERE else True
table(OUT/'counts.csv',newrows)
write(OUT/'comparison.json',dict(original=old,followup=new))
print(new)
