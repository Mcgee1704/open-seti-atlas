"""Retrospective fixed-spacing control in the same recorder block."""
import sys
import numpy as np
from observe import OUT,read,write,file_digest,table
from search import MID
from pathlib import Path
paths=dict(x.split('=',1) for x in sys.argv[2:])
data=[]
for name,cache in paths.items():
    m=read(OUT.parent/name/'samples.json')
    keys=sorted((k for k in m['0045']['windows'] if k.startswith('C26-b14-')),key=lambda k:int(k.split('-f')[1]))
    for j,key in enumerate(keys):
        data.append((m['0045']['windows'][key]['frequency_mhz'],key,m,name,Path(cache),j))
def measure(steps,anchor,spacing):
    result=[]
    for n in steps:
        f=anchor+n*spacing
        center,key,m,name,cache,j=min(data,key=lambda a:abs(f-a[0]))
        for scan,h in sorted(m.items()):
            df=h['header']['foff']*1e6
            i=MID+round((f-center)*1e6/df)
            row=dict(step=n,predicted_mhz=f,section=name,window=key,scan=scan,role='ON' if int(scan)%2 else 'OFF',rank=None,peak_offset_hz=None)
            if i>=368 and i+368<1801:
                z=np.load(cache/f'{scan}-14.npy',mmap_mode='r',allow_pickle=False)[j]
                assert file_digest(z)==h['windows'][key]['sha256'] and h['windows'][key]['frequency_mhz']==center
                p=np.median(np.log(np.maximum(z,1e-30)),axis=0)
                a=p[i+18*np.arange(-20,21)[:,None]+np.arange(-8,9)]
                row.update(rank=int((a.max(axis=1)>=a[20].max()).sum()),peak_offset_hz=float((i+a[20].argmax()-8-MID)*df+(center-f)*1e6))
            result.append(row)
    return result
result=measure(range(2,12),7272.298100,.054250)
table(OUT/'spacing.csv',result)
flags=[n for n in range(2,12) if sum(r['role']=='OFF' and (r['rank'] or 42)<=2 for r in result if r['step']==n)>=2]
summary=dict(anchor_mhz=7272.298100,spacing_hz=54250,covered=sum(r['rank'] is not None for r in result),flagged_steps=flags,interpretation='Exploratory reference check. Shared epoch and selected spacing. No transmitter identification.')
write(OUT/'spacing.json',summary)
print(summary)
steps=np.arange(2,6)
y=[np.median([r['peak_offset_hz'] for r in result if r['step']==n and r['role']=='OFF']) for n in steps]
slope,offset=np.polyfit(steps,y,1)
anchor=7272.298100+float(offset)/1e6
spacing=54250+float(slope)
new=measure(range(6,11),anchor,spacing/1e6)
table(OUT/'refined.csv',new)
flags=[n for n in range(6,11) if sum(r['role']=='OFF' and (r['rank'] or 42)<=2 for r in new if r['step']==n)>=2]
summary.update(refined_anchor_mhz=anchor,refined_spacing_hz=spacing,refined_steps=flags,refined_covered=sum(r['rank'] is not None for r in new))
write(OUT/'spacing.json',summary)
print(summary)
