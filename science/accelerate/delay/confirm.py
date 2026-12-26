import numpy as np,sys,json
from pathlib import Path
files=sorted(Path(sys.argv[1]).glob('*.raw'))
if len(files)!=16:raise ValueError('incomplete')
errors=[]
for f in files:
    x=np.load(f.with_suffix('.npy'),allow_pickle=False)
    y=np.fromfile(f.with_suffix('.bin'),dtype='<f8').reshape(2,2,4096)
    err=float(np.max(abs(x-y)))
    if not err<1e-8 or not (abs(x).argmax(1)==abs(y).argmax(2)).all():raise ValueError(f)
    errors.append(err)
print(json.dumps(dict(arrays=len(files)*4,score_comparisons=len(files)*4*4096,max_error=max(errors))))
