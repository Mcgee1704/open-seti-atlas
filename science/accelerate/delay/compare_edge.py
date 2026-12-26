"""Generate deterministic dual-feed data or verify both returned Acer arrays."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from native import Native
folder=Path(sys.argv[1])
n=int(sys.argv[2])
rng=np.random.default_rng(411)
x=rng.normal(0,16,(n,4))
q=rng.choice([-.7,.7],(n//4,1))
lag=3*n//8
for i in [0,lag]:
    x[i:i+len(q),:2]*=np.sqrt(1+q)
    x[i:i+len(q),2:]*=np.sqrt(1-q)
raw=np.clip(np.rint(x),-128,127).astype(np.int8)
if len(sys.argv)==3:
    raw.tofile(folder/f'{n}.raw')
    sys.exit(0)
a,b=np.fromfile(folder/f'{n}.bin',dtype='<f8').reshape(2,2,n//2)
c=Native(sys.argv[3],2).measure(raw)
peaks=[(np.abs(v).argmax(1)+1).tolist() for v in [a,b,c]]
errors=[float(np.max(abs(v-c))) for v in [a,b]]
if not (max(errors)<1e-8 and peaks[0]==peaks[1]==peaks[2] and peaks[0][1]==lag):raise ValueError((errors,peaks))
t=np.loadtxt(folder/f'{n}.times')
assert np.array_equal(t[:,0],np.arange(6))
print(json.dumps(dict(samples=n,input_sha256=hashlib.sha256(raw).hexdigest(),injected=lag,top_lags=peaks[0],
                      max_errors_vs_pc=errors,wall_s=t[:,1].tolist(),cpu_s=t[:,2].tolist(),
                      speedup_wall=t[0,1]/np.median(t[1:,1]),speedup_cpu=t[0,2]/np.median(t[1:,2])),indent=2))
