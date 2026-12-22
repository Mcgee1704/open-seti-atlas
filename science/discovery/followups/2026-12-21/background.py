import sys
"""Common-mode check on native ATA powers for the reserved simultaneous scans."""
import numpy as np
from observe import ROOT, HERE, read, write, table, file_digest
from search import MID, normalize
base=HERE/sys.argv[2]
lead=read(base/'selection.json')
k=lead['candidate_id']
scans=read(base/'ata-samples.json')[k]
records=[]
pairs=[]
for s,m in sorted(scans.items()):
    a=[]
    for i in '01':
        z=np.load(ROOT/'ata'/f'{s}-{i}-{k}.npy',allow_pickle=False)
        assert file_digest(z)==m[i]['sha256']
        h=m[i]
        j=round(MID+(lead['anchor_mhz']-h['center_mhz'])/h['foff'])
        a.append(normalize(z)[:,j+np.arange(-480,481,12)[:,None]+np.arange(-2,3)])
    # Same frequency and time samples. No shift or selection of a track.
    x,y=a
    x0=x-x.mean(axis=(0,2),keepdims=True)
    y0=y-y.mean(axis=(0,2),keepdims=True)
    corr=(x0*y0).sum(axis=(0,2))/np.sqrt((x0*x0).sum(axis=(0,2))*(y0*y0).sum(axis=(0,2)))
    vals=np.stack([np.median(x,axis=(0,2)),np.median(y,axis=(0,2)),corr,
        np.minimum(x,y).max(axis=(0,2)),x.max(axis=(0,2)),y.max(axis=(0,2))])
    pairs.append(vals)
    fields=['median_beam0','median_beam1','correlation','max_simultaneous_min','peak0','peak1']
    for j in range(81):
        records.append(dict(scan=s,offset_hz=(j-40)*12*h['foff']*1e6,**dict(zip(fields,vals[:,j].tolist()))))
data=np.array(pairs)
summary={}
for i,field in enumerate(fields):
    med=np.median(data[:,i],axis=0)
    summary[field]=dict(median=float(med[40]),rank=int((med>=med[40]).sum()),control_median=float(np.median(np.delete(med,40))))
table(base/'background.csv',records)
write(base/'background.json',summary)
print(summary)
