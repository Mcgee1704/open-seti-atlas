"""Accelerate byte conversion while keeping the time and FFT paths comparable."""
import ctypes as C
import numpy as np
from delay import Search

class Native(Search):
    def features(self,raw):
        if raw.ndim!=2 or raw.shape[1]!=4 or raw.dtype!=np.int8 or not 8<=len(raw)<2**29:
            raise ValueError('Invalid dual-feed frame')
        a=np.ascontiguousarray(raw)
        out=np.empty((2,len(raw)))
        op=self.lib.project
        op.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_void_p,C.c_int]
        op.restype=None
        op(a.ctypes.data,len(raw),out[0].ctypes.data,out[1].ctypes.data,self.threads)
        return out
    def measure(self,raw,direct=False):
        return np.stack([self.scores(v,direct) for v in self.features(raw)])
