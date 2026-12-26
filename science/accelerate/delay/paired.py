"""OFF-trained linear prediction on signed byte frames with 16 context rows."""
import numpy as np
from native import Native

ORDER=16

def validate(a):
    if a.ndim!=2 or a.shape[1]!=4 or a.dtype!=np.int8 or len(a)<ORDER+8:
        raise ValueError('Expected int8 [N+16,4] with N >= 8')
    return a.astype(float)

def correlation(off):
    x=validate(off)
    x-=x.mean(axis=0)
    ac=np.array([np.sum(x[k:]*x[:len(x)-k]) for k in range(ORDER+1)])
    if not ac[0]:raise ValueError('Constant input')
    return ac/ac[0]

def predictor(off):
    ac=correlation(off)
    idx=np.arange(ORDER)
    return np.linalg.solve(ac[abs(idx[:,None]-idx)]+1e-5*np.eye(ORDER),ac[1:])

def residual(a,b):
    x=validate(a)
    out=x[ORDER:].copy()
    for k,c in enumerate(b,1):
        out-=c*x[ORDER-k:-k]
    return np.clip(np.rint(out),-128,127).astype(np.int8)

def measure(engine,frame):
    data=engine.features(frame)
    valid=np.ptp(data,axis=1)>0
    if not valid.any():raise ValueError('No variable observable')
    return np.stack([engine.scores(row) if ok else np.zeros(len(row)//2)
                     for row,ok in zip(data,valid)])

def reference_check(on,off):
    if on.shape!=off.shape:raise ValueError('Unmatched frame lengths')
    gap=float(np.max(abs(correlation(on)[1:]-correlation(off)[1:])))
    status='unvalidated_length' if len(on)!=8192+ORDER else ('suspect' if gap>.10 else 'within_test_range')
    return dict(control_gap=gap,control_status=status)

def pair(engine,on,off):
    if on.shape!=off.shape:raise ValueError('Unmatched frame lengths')
    b=predictor(off)
    return dict(coefficients=b, **{name:measure(engine,frame)
        for tag,a in [('on',on),('off',off)]
        for name,frame in [(tag+'_raw',a[ORDER:]),(tag+'_filtered',residual(a,b))]})

if __name__=='__main__':
    import sys
    lib,on,off,path=sys.argv[1:]
    on,off=np.load(on,allow_pickle=False),np.load(off,allow_pickle=False)
    result=pair(Native(lib),on,off)
    result.update(reference_check(on,off))
    with open(path,'xb') as f:np.savez(f,**result)
