"""Complete truncated drift tests by shifting the analysis window, without changing the predicted frequency."""
import csv
import numpy as np
import observe
from observe import OUT,CACHE,read,write,table,file_digest,survey,LIMIT
from recurrence import series,forced
from search import MID

man=read(OUT/'samples.json')
def rows(name):
    with (OUT/name).open() as fp:
        return list(csv.DictReader(fp))
events={(e['window_id'],e['scan']):e for e in rows('events.csv')}
out=[]
for r in rows('recurrence.csv'):
    if r['hypothesis']!='continuous_drift' or r['source_scan']==r['test_scan']:
        continue
    key,src,dst=r['window_id'],r['source_scan'],r['test_scan']
    b,c=map(int,key.split('-b')[1].split('-f'))
    event=events[key,src]
    h=man[dst]['header']
    dt=h['tsamp']
    length=int(r['duration_rows'])
    total=(h['shape'][0]-length+1)*5
    if int(r['valid_trials'])==total:
        continue
    hs=man[src]['header']
    epoch=hs['tstart']*86400+(int(event['start_row'])+length/2)*hs['tsamp']
    dest=(h['tstart']+h['shape'][0]*dt/2/86400)*86400
    rate=float(r['rate_hz_s'])
    f=float(r['anchor_mhz'])+rate*(dest-epoch)/1e6
    meta=man[dst]['windows']
    closest=min(survey.CENTERS,key=lambda j:abs(meta[f'C26-b{b}-f{j}']['frequency_mhz']-f))
    new=f'C26-b{b}-f{closest}'
    m=meta[new]
    z=np.load(CACHE/f'{dst}-{b}.npy',mmap_mode='r')[survey.CENTERS.index(closest)]
    assert file_digest(z)==m['sha256']
    origin=MID+(f-m['frequency_mhz'])/h['foff']
    fit=forced(series(z),origin,rate,length,dt,h['foff']*1e6,True,True)
    score=fit['score'] if fit else None
    valid=fit['valid_trials'] if fit else 0
    out.append(dict(candidate_id=f'GBT-61027-blc26-{src}-{key}',test_scan=dst,role=r['role'],
               predicted_mhz=f,nearest_window=new,original_trials=r['valid_trials'],original_score=r['score'],
               trials=valid,possible=total,score=score,above=bool(score is not None and score>LIMIT)))
table(OUT/'adjacent.csv',out)
result={}
for role in ('ON','OFF'):
    group=[r for r in out if r['role']==role]
    result[role]=dict(truncated=len(group),original_missing=sum(int(r['original_trials'])==0 for r in group),
        now_complete=sum(r['trials']==r['possible'] for r in group),
        still_missing=sum(r['trials']==0 for r in group),
        peak=max((r['score'] for r in group if r['score'] is not None),default=None),
        crossings=[r for r in group if r['above']])
write(OUT/'adjacent.json',result)
print(result)
