"""Second, frozen synthetic test. Compare raw and filtered joint scores."""
import json,sys
import numpy as np
from paired import Native,pair,ORDER
N,L=8192,2048
engine=Native(sys.argv[1],1)
def example(rng,kind,depth=0.):
    lag=int(rng.integers(L,N//2+1))
    start=int(rng.integers(0,N-lag-L+1))+ORDER+1
    gain=np.ones((N+ORDER+1,4))
    if kind=='periodic':
        gain*=np.sqrt(1+.9*np.sin(np.arange(len(gain))[:,None]*2*np.pi/97))
    elif depth:
        q=depth*rng.choice([-1.,1.],size=(L,1))
        for t in (start,start+lag):
            gain[t:t+L,:2]=np.sqrt(1+q)
            gain[t:t+L,2:]=np.sqrt(1-q if kind=='differential' else 1+q)
    def draw(off):
        x=rng.normal(0,16,gain.shape)
        if not off or kind in ('common','periodic'):x*=gain
        c=0 if kind=='white' or (kind=='mismatch' and off) else .55
        return np.clip(np.rint((x[1:]+c*x[:-1])/np.sqrt(1+c*c)),-128,127).astype(np.int8)
    p=pair(engine,draw(False),draw(True))
    scores=np.array([[abs(p[key+'_'+variant]).max(0) for variant in ('raw','filtered')]
                     for key in ('on','off')])
    return scores,lag

rng=np.random.default_rng(74003)
cuts=np.sort([example(rng,'white')[0][0].max(1) for _ in range(1024)],axis=0)[-11]
rng=np.random.default_rng(74004)
rows=[]
for kind in ('white','matched','mismatch','periodic','differential','common'):
    for depth in ([.35,.55,.8] if kind in ('differential','common') else [0.]):
        n=1024 if kind in ('white','matched','mismatch') else 128
        counts=np.zeros((4,2),dtype=int)
        for _ in range(n):
            (on,off),lag=example(rng,kind,depth)
            idx=on.argmax(1)
            alert=on.max(1)>cuts
            flag=alert & (off[np.arange(2),idx]>cuts)
            hit=alert & (idx+1==lag) & bool(depth)
            counts+=np.stack([alert,flag,hit,hit & flag])
        rows.append(dict(kind=kind,depth=depth,n=n,**dict(zip(
            ['alerts','reference_flags','exact','exact_flagged'],counts.tolist()))))
        print(rows[-1],file=sys.stderr,flush=True)
print(json.dumps(dict(methods=['raw','filtered'],cuts=cuts.tolist(),rows=rows),indent=2))
