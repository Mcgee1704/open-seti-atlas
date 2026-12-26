"""Paired, quantized noise and gain injection experiment. No telescope inputs."""
import json,sys,math
from pathlib import Path
import numpy as np
from delay import Search
N=8192
L=2048
search=Search(sys.argv[1],1)
def noise(rng):
    return rng.standard_normal((N,4))*16
def measure(a):
    q=np.clip(np.rint(a),-128,127).astype(np.int8)
    return abs(search.measure(q))
def maxima(a):
    return [float(a[0].max()),float(a.max())]
def interval(k,n):
    p=k/n
    z=1.96
    d=1+z*z/n
    mid=(p+z*z/(2*n))/d
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,mid-half),min(1,mid+half)]
cal=np.random.default_rng(128462)
scores=np.array([maxima(measure(noise(cal))) for _ in range(1024)])
cuts=np.sort(scores,axis=0)[-11]
rng=np.random.default_rng(95437)
report=dict(samples=N,methods=['log_power','joint'],cutoffs=cuts.tolist(),calibration=len(scores),noise={},injections=[])
for colored in [False,True]:
    tally=np.zeros(2,dtype=int)
    for _ in range(1024):
        x=noise(rng)
        if colored:x[1:]=(x[1:]+.55*x[:-1])/math.sqrt(1+.55**2)
        tally+=np.array(maxima(measure(x)))>cuts
    report['noise']['correlated' if colored else 'white']=dict(trials=1024,alerts=tally.tolist(),wilson95=[interval(int(k),1024) for k in tally])
for kind in ['power','polarization','reversed','common']:
    for depth in [.35,.55,.8]:
        hits=np.zeros(2,dtype=int)
        wrong=hits.copy()
        control=hits.copy()
        for _ in range(128):
            lag=int(rng.integers(L,N//2+1))
            start=int(rng.integers(0,N-lag-L+1))
            pattern=rng.choice([-1.,1.],size=L)*depth
            gain=np.ones((N,4))
            for offset,sign in [(start,1),(start+lag,-1 if kind=='reversed' else 1)]:
                q=pattern*sign
                gain[offset:offset+L,:2]=np.sqrt(1+q[:,None])
                gain[offset:offset+L,2:]=np.sqrt(1+(-q if kind=='polarization' else q)[:,None])
            on=measure(noise(rng)*gain)
            off=measure(noise(rng)*(gain if kind=='common' else 1))
            for i,cut in enumerate(cuts):
                results=on[:i+1].max(axis=0)
                index=int(results.argmax())
                if results[index]<=cut:continue
                if index+1!=lag:
                    wrong[i]+=1
                    continue
                hits[i]+=1
                control[i]+=int(off[:i+1,index].max()>cut)
        report['injections'].append(dict(kind=kind,depth=depth,trials=128,recovered=hits.tolist(),
            wrong_lag=wrong.tolist(),also_in_reference=control.tolist(),
            wilson95=[interval(int(k),128) for k in hits]))
print(json.dumps(report,indent=2))
