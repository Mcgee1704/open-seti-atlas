"""Independent large-run validation with NumPy, plus sampled direct lag sums."""
import json,sys,hashlib
import numpy as np
from native import Native
from delay import features
n=2**21
a=np.random.default_rng(12607).integers(-64,65,size=(n,4),dtype=np.int8)
q=Native(sys.argv[1],4).measure(a)
checks=[]
for v,score in zip(features(a),q):
    v-=v.mean()
    z=np.fft.rfft(v,n=2*n)
    scale=np.mean(v*v)*np.sqrt(n-np.arange(1,n//2+1))
    other=np.fft.irfft(z*z.conj(),n=2*n)[1:n//2+1]/scale
    k=int(abs(other).argmax())+1
    idx=np.unique(np.r_[1,2,k,n//2,np.random.default_rng(3061).integers(1,n//2+1,128)])
    direct=np.array([np.dot(v[i:],v[:-i])/scale[i-1] for i in idx])
    err=float(max(abs(other-score)))
    err2=float(max(abs(direct-score[idx-1])))
    assert err<1e-8 and err2<1e-8 and k==abs(score).argmax()+1
    checks.append(dict(top_lag=k,max_error_numpy=err,direct_points=len(idx),max_error_direct=err2))
print(json.dumps(dict(samples=n,input_sha256=hashlib.sha256(a).hexdigest(),checks=checks),indent=2))
