"""Resample paired differences by full GBT block, not by individual frequency."""
import csv
import numpy as np
from observe import OUT,write
with (OUT/'benchmark.csv').open() as fp:
    rows=list(csv.DictReader(fp))
rng=np.random.default_rng(20261216)
blocks=sorted({int(r['window'].split('-b')[1].split('-')[0]) for r in rows})
n=len(blocks)
ix=rng.integers(0,n,(20000,n))
summary={}
for amp in ['0','8','16']:
    paired={}
    for r in rows:
        if r['amplitude']!=amp:
            continue
        hit=r['above']=='True' and (amp=='0' or r['localized']=='True')
        paired.setdefault((r['scan'],r['window'],r['seed']),{})[r['method']]=int(hit)
    values=np.zeros(n)
    for (_,k,_),v in paired.items():
        values[blocks.index(int(k.split('-b')[1].split('-')[0]))]+=v['pulse']-v['short']
    delta=values*n/len(paired)
    summary[amp]=dict(n=len(paired),pulse_only=sum(v['pulse']>v['short'] for v in paired.values()),
        short_only=sum(v['pulse']<v['short'] for v in paired.values()),delta=float(delta.mean()),
        interval_95=np.quantile(delta[ix].mean(1),[.025,.975]).tolist(),block_differences=delta.tolist())
write(OUT/'paired.json',summary)
for k,v in summary.items():
    print(k,v['delta'],v['interval_95'])
