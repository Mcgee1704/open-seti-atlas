"""Exploratory paired contrast after noticing a high median on the reserve."""
from pathlib import Path
from itertools import product
import csv,json
import numpy as np
base=Path(__file__).parent
def read(name):
    with (base/name).open() as fp:return list(csv.DictReader(fp))
def load(folder):
    rows=read(folder+'/ata-events.csv')
    scans=sorted({r['scan'] for r in rows})
    a=np.full((2,len(scans),81),-np.inf)
    for r in rows:
        k=int(r['target_beam']),scans.index(r['scan']),40+int(r['anchor_offset_bins'])//12
        a[k]=max(a[k],float(r['margin']))
    assert np.isfinite(a).all()
    return a
def metrics(a):
    x,y=np.median(a,axis=1)
    diff=x-y
    paired=np.median(a[0]-a[1],axis=0)
    ranks=lambda v:int((v>=v[40]).sum())
    return dict(target=float(x[40]),reverse=float(y[40]),difference=float(diff[40]),
        target_rank=ranks(x),reverse_rank=ranks(y),difference_rank=ranks(diff),
        paired_median=float(paired[40]),paired_rank=ranks(paired),
        target_wins=int((a[0,:,40]>a[1,:,40]).sum()),visits=a.shape[1])
a=load('previous')
assert a.shape==(2,35,81)
v=metrics(a)
groups=np.arange(35)//5
draws=[]
for swap in product([0,1],repeat=7):
    mask=np.array(swap)[groups]
    x,y=np.median(np.where(mask[None,:,None],a[::-1],a),axis=1)
    draws.append(x-y)
draws=np.stack(draws)
assert draws[0,40]==v['difference']
drift=read('previous/drift.csv')
rec=dict(exploratory=True,held_out=v,pilot=metrics(load('../2026-12-19')),
         first=metrics(a[:,:17]),last=metrics(a[:,17:]),assignments=len(draws),
         fixed_at_least=int((draws[:,40]>=v['difference']).sum()),
         grid_at_least=int((draws.max(axis=1)>=v['difference']).sum()),
         leave_group_out_ranks=[metrics(a[:,groups!=i])['difference_rank'] for i in range(7)],
         first_place_rates_hz_s=[float(r['rate_hz_s']) for r in drift if r['beam']=='0' and r['median_rank']=='1'])
(base/'median-check.json').write_text(json.dumps(rec,indent=2)+'\n')
