"""Resolve integer frequency offsets around the earlier ATA contrast."""
from observe import OUT,read,write,file_digest,table
from recurrence import series
from search import MID
from ata import score
from itertools import product
from pathlib import Path
import numpy as np
import sys
prior=OUT.parent/'2026-12-20'
p=prior/'previous'
lead=read(p/'selection.json')
ident=lead['candidate_id']
m=read(p/'ata-samples.json')[ident]
scans=sorted(m)
assert len(scans)==35
cache=Path(sys.argv[2])
cube=np.full((2,2,35,961),-np.inf)
for j,scan in enumerate(scans):
    h=m[scan]['0']
    assert h['tstart']==m[scan]['1']['tstart'] and h['src_dej']!=m[scan]['1']['src_dej']
    df=h['foff']*1e6
    origin=MID+(lead['anchor_mhz']-h['center_mhz'])*1e6/df
    z=[]
    for i in '01':
        a=np.load(cache/f'{scan}-{i}-{ident}.npy',allow_pickle=False)
        assert file_digest(a)==m[scan][i]['sha256']
        z.append(series(a))
    assert 2<lead['duration_s']/h['tsamp']<3
    for phase in range(12):
        for duration in [2,3]:
            vals=np.stack([score(x,origin+phase,h['tsamp'],df,duration,lead['rate_hz_s']) for x in z])
            contrast=vals-np.maximum(vals[::-1],0)
            a=cube[:,:,j,phase::12]
            both=np.stack([contrast.max(axis=(2,3)),contrast[:,:,2,:].max(axis=2)])
            np.maximum(a,both[:,:,:a.shape[-1]],out=a)
assert np.isfinite(cube).all()
def stats(v):
    x,y=np.median(v,axis=1)
    delta=x-y
    groups=np.arange(35)//5
    draws=[]
    for swap in product([False,True],repeat=7):
        a,b=np.median(np.where(np.array(swap)[groups][None,:,None],v[::-1],v),axis=1)
        draws.append(a-b)
    draws=np.stack(draws)
    i=len(delta)//2
    return delta,dict(positions=len(delta),difference=float(delta[i]),rank=int((delta>=delta[i]).sum()),fixed=int((draws[:,i]>=delta[i]).sum()),grid=int((draws.max(axis=1)>=delta[i]).sum()),best_offset=int(delta.argmax()-i))
_,old=stats(cube[0,:,:,::12])
ref=read(prior/'median-check.json')
assert abs(old['difference']-ref['held_out']['difference'])<1e-8 and [old['rank'],old['fixed'],old['grid']]==[ref['held_out']['difference_rank'],ref['fixed_at_least'],ref['grid_at_least']]
a,full=stats(cube[0])
b,exact=stats(cube[1])
table(OUT/'grid.csv',[dict(integer_offset=k,relative_hz=k*df,adjusted=a[k+480],exact=b[k+480]) for k in range(-480,481)])
rec=dict(candidate_id=ident,original=old,filled=full,no_adjustment=exact,assignments=128,exploratory=True)
write(OUT/'grid.json',rec)
print(rec)
