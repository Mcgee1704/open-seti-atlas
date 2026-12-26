"""Measure full paired feature processing on white synthetic bytes in memory."""
import sys,json,time
import numpy as np
from paired import pair,Native,ORDER
rng=np.random.default_rng(81)
engine=Native(sys.argv[1],4)
rows=[]
for n in [8192,2**21]:
    a,b=rng.integers(-64,65,(2,n+ORDER,4),dtype=np.int8)
    durations=[]
    for _ in range(5):
        t=time.perf_counter()
        p=pair(engine,a,b)
        peaks={k:int(abs(v).max(0).argmax()+1) for k,v in p.items() if k!='coefficients'}
        durations.append(time.perf_counter()-t)
        del p
    rows.append(dict(samples_per_frame=n,contexts=ORDER,seconds=durations,median=float(np.median(durations)),top=peaks))
print(json.dumps(rows,indent=2))
