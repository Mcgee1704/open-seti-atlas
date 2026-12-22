"""Exploratory extension around one selected midpoint. No primary scores are replaced."""
import csv
import numpy as np
import observe
from observe import OUT,read,write,table,load_scan
from recurrence import series
from search import MID
lead=read(OUT/'selection.json')
observe.manifest=read(OUT/'samples.json')
with (OUT/'events.csv').open() as fp:
    event=next(r for r in csv.DictReader(fp) if r['window_id']==lead['window_id'] and r['scan']==lead['scan'])
n=int(event['duration_rows'])
start=int(event['start_row'])
samples=load_scan('C26',lead['window_id'],None,None)
rows=[]
details={}
for scan,(x,f,h) in sorted(samples.items()):
    z=series(x)
    df=h['foff']*1e6
    anchor=MID+(lead['anchor_mhz']-f)*1e6/df
    phase=(np.arange(9)+.5)/9-.5
    times=np.arange(n)-(n-1)/2
    for j in range(-80,81):
        step=j/20*h['tsamp']/df
        pos=anchor+np.arange(-2,3)[:,None]+step*times
        ix=np.rint(pos).astype(int)[:,:,None]+np.arange(-7,8)
        assert ix.min()>=0 and ix.max()<z.shape[1]
        kernel=np.mean(np.sinc((ix-pos[:,:,None])[:,:,:,None]-step*phase)**2,axis=-1)
        kernel/=np.linalg.norm(kernel,axis=-1,keepdims=True)
        a=np.arange(len(z)-n+1)[:,None,None,None]+np.arange(n)[None,None,:,None]
        score=(z[a,ix]*kernel).sum(axis=(2,3))/np.sqrt(n)
        t,b=np.unravel_index(score.argmax(),score.shape)
        rows.append(dict(scan=scan,rate_hz_s=j/20,peak=float(score[t,b]),start=int(t),adjust=int(b)-2,
            selected_time=float(score[start].max())))
    segment=[r for r in rows if r['scan']==scan]
    details[scan]={name:max(sub,key=lambda r:r[field]) for name,sub,field in [
        ('whole_scan',segment,'peak'),('same_time',segment,'selected_time'),
        ('same_time_inner',[r for r in segment if abs(r['rate_hz_s'])<=2],'selected_time')]}
table(OUT/'boundary.csv',rows)
write(OUT/'boundary.json',details)
print([(s,r['whole_scan']['rate_hz_s'],round(r['whole_scan']['peak'],4)) for s,r in details.items()])
print(details[lead['scan']])
