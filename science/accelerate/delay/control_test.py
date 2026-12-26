import json
import numpy as np
from paired import reference_check,ORDER
rng=np.random.default_rng(42271)
def frame(c,depth):
    x=rng.normal(0,16,(8192+ORDER+1,4))
    if depth:
        q=rng.choice([-.55,.55],size=(2048,1))
        for i in [ORDER+1,ORDER+3073]:
            x[i:i+2048,:2]*=np.sqrt(1+q)
            x[i:i+2048,2:]*=np.sqrt(1-q)
    return np.clip(np.rint((x[1:]+c*x[:-1])/np.sqrt(1+c*c)),-128,127).astype(np.int8)
rows=[]
for c,d in [(.55,False),(.55,True),(0,False),(.45,False)]:
    flags=sum(reference_check(frame(.55,d),frame(c,False))['control_status']=='suspect' for _ in range(512))
    rows.append(dict(on=.55,off=c,injected=d,n=512,flags=flags))
print(json.dumps(rows,indent=2))
