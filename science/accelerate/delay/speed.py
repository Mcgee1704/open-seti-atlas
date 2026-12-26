"""Single direct pass and median of five fast passes, including all preprocessing."""
import time,sys,json,platform,hashlib
import numpy as np
from delay import Search
if "--native" in sys.argv:from native import Native as Search
n=2**int(sys.argv[2])
rng=np.random.default_rng(12607)
a=rng.integers(-64,65,size=(n,4),dtype=np.int8)
search=Search(sys.argv[1],4)
def run(direct):
    t=time.perf_counter()
    score=search.measure(a,direct)
    return score,time.perf_counter()-t
quick=[]
for _ in range(5): fast,sec=run(False);quick.append(sec)
print('fast',n,quick,file=sys.stderr,flush=True)
slow,elapsed=run(True)
diff=np.max(abs(fast-slow))
assert diff<1e-8 and np.array_equal(abs(fast).argmax(1),abs(slow).argmax(1))
print(json.dumps(dict(samples=n,input_sha256=hashlib.sha256(a).hexdigest(),threads=4,methods=2,
    lags_per_method=n//2,fast_s=quick,direct_s=elapsed,speedup=elapsed/np.median(quick),
    max_abs_error=diff,top_lags=(abs(fast).argmax(1)+1).tolist(),python=platform.python_version(),numpy=np.__version__),indent=2))
