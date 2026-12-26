"""Experimental repeat search on simultaneous complex X,Y samples, not power waterfalls."""
import ctypes as C
from pathlib import Path
import numpy as np

def features(raw):
    a=np.asarray(raw)
    if a.ndim!=2 or a.shape[1]!=4 or a.dtype!=np.int8:
        raise ValueError('Expected signed int8 [time, Xr Xi Yr Yi]')
    x,y=np.square(a,dtype=np.float64).reshape(-1,2,2).sum(axis=2).T
    power=x+y
    return np.log1p(power),np.divide(x-y,power,out=np.zeros_like(power),where=power>0)

class Search:
    def __init__(self, path, threads=4):
        if not 1<=threads<=128: raise ValueError('invalid thread count')
        self.threads=threads
        self.lib=C.CDLL(str(Path(path).resolve()))
        vector=np.ctypeslib.ndpointer(dtype=np.float64,ndim=1,flags='C_CONTIGUOUS')
        for op,ret in [(self.lib.direct,None),(self.lib.fast,C.c_int)]:
            op.argtypes=[vector,C.c_int,vector,C.c_int]
            op.restype=ret

    def scores(self, values, direct=False):
        a=np.asarray(values,dtype=np.float64)
        if a.ndim!=1 or not 8<=len(a)<2**29 or not np.isfinite(a).all():
            raise ValueError('expected finite series with at least eight samples')
        x=np.ascontiguousarray(a-a.mean())
        var=np.mean(x*x)
        if not np.isfinite(var) or var<=0 or np.ptp(a)==0: raise ValueError('no usable variance')
        n=len(x)
        out=np.empty(n//2)
        op=self.lib.direct if direct else self.lib.fast
        if op(x,n,out,self.threads): raise RuntimeError('FFTW error')
        out/=var*np.sqrt(n-np.arange(1,n//2+1))
        if not np.isfinite(out).all(): raise ArithmeticError('invalid scores')
        return out

    def measure(self,raw,direct=False):
        return np.stack([self.scores(v,direct) for v in features(raw)])
