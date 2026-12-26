"""Blind transfer test on two pointing pairs. No discovery threshold."""
import numpy as np
from pathlib import Path
from paired import pair,measure,reference_check,residual,Native
import json,sys,hashlib
root=Path(sys.argv[1])
engine=Native(sys.argv[2],1)
rng=np.random.default_rng(411)
cut=4.873900135412369
hashes=json.loads((root/'frames/hashes.json').read_text())
if hashes!=json.loads(Path(__file__).with_name("pins.json").read_text()):raise ValueError("archive pins")
def data(s,c):
    name=f'{s}-{c}.dat'
    b=(root/'frames'/name).read_bytes()
    if hashlib.sha256(b).hexdigest()!=hashes[name]:raise ValueError(name)
    return np.frombuffer(b,dtype=np.int8).reshape(-1,4)
def stats(a):
    flat=abs(a).max(0)
    return float(flat.max()),int(flat.argmax()+1)
def inject(x):
    y=x.astype(float)
    q=rng.choice([-.55,.55],size=(2048,1))
    for j in [16,3088]:
        y[j:j+2048,:2]*=np.sqrt(1+q)
        y[j:j+2048,2:]*=np.sqrt(1-q)
    return np.clip(np.rint(y),-128,127).astype(np.int8)
rows=[]
for scan in [13,15]:
    for c in [1,2]:
        A,B=data(scan,c),data(scan+1,c)
        for i in range(60):
            sl=slice(8208*i,8208*(i+1))
            x,y=A[sl],B[sl]
            p=pair(engine,x,y)
            coeff=p.pop('coefficients')
            if i==0:
                for key,score in p.items():
                    a=x if key.startswith('on') else y
                    arr=a[16:] if key.endswith('raw') else residual(a,coeff)
                    name=root/f'{scan}-{c}-{key}'
                    arr.tofile(name.with_suffix('.raw'))
                    np.save(name.with_suffix('.npy'),score)
            inj=measure(engine,residual(inject(x),coeff))
            high,lag=stats(inj)
            rows.append(dict(scan=scan,c=c,i=i,**reference_check(x,y),**{k:stats(v) for k,v in p.items()},
                             recovered=bool(high>cut and lag==3072)))
(root/'private.json').write_text(json.dumps(rows))
summary=[]
for s in [13,15,None]:
    group=[r for r in rows if not s or r['scan']==s]
    summary.append(dict(scan=s,n=len(group),suspect=sum(r['control_status']=='suspect' for r in group),
        recovered=sum(r['recovered'] for r in group),
        **{k:sum(r[k][0]>(cut if k.endswith('filtered') else 4.878868579556805) for r in group) for k in p}))
print(json.dumps(summary,indent=2))
