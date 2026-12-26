"""Exploratory slope sensitivity for selected full fits."""
from observe import OUT,read,write,table,load_scan
import observe
from recurrence import series
from search import MID
import numpy as np
import csv

observe.manifest=read(OUT/'samples.json')
def assess(lead,primary=False):
    with (OUT/'events.csv').open() as fp:
        e=next(x for x in csv.DictReader(fp) if x['window_id']==lead['window_id'] and x['scan']==lead['scan'])
    a,f,h=load_scan('C26',lead['window_id'],None,None)[lead['scan']]
    z=series(a)
    t0=int(e['start_row'])
    n=int(e['duration_rows'])
    assert n>=2
    t=np.arange(t0,t0+n)
    df=h['foff']*1e6
    center=MID+(lead['anchor_mhz']-f)*1e6/df
    phase=(np.arange(9)+.5)/9-.5
    rows=[]
    for j in range(-40,41):
        rate=j/20
        step=rate*h['tsamp']/df
        for adjust in range(-2,3):
            p=center+adjust+step*(t-t.mean())
            offset=float(e['offset_bin_at_scan_midpoint'])
            origin=MID+int(np.floor(offset))+adjust
            if rate==lead['rate_hz_s']:
                p=MID+offset+adjust+step*(t-(len(z)-1)/2)
            ix=origin+np.rint(p-origin).astype(int)[:,None]+np.arange(-7,8)
            w=np.mean(np.sinc((ix-p[:,None])[:,:,None]-step*phase)**2,axis=2)
            v=np.sum(z[t[:,None],ix]*w,axis=1)/np.linalg.norm(w,axis=1)
            for part,u in [('whole',v),('first',v[:n//2]),('last',v[n//2:])]:
                rows.append(dict(part=part,rate_hz_s=rate,adjustment_bins=adjust,score=float(u.sum()/np.sqrt(len(u)))))
    if primary: table(OUT/'stability.csv',rows)
    stats={}
    for part in ['whole','first','last']:
        r=[x for x in rows if x['part']==part]
        best=lambda candidates:max(candidates,key=lambda x:x['score'])
        stats[part]=dict(free=best(r),stationary=best(x for x in r if x['rate_hz_s']==0),
            original=best(x for x in r if x['rate_hz_s']==lead['rate_hz_s'] and x['adjustment_bins']==0))
    if primary:
        assert abs(stats['whole']['original']['score']-lead['score'])<1e-4
        write(OUT/'stability.json',stats)
    return dict(candidate_id=lead['candidate_id'],duration_rows=n,**stats)

assess(read(OUT/'selection.json'),True)
survivors=read(OUT/'contributions.json')['ON']['above_without_peak']
results=[]
with (OUT/'leads.csv').open() as fp:
    for lead in csv.DictReader(fp):
        if lead['candidate_id'] in survivors:
            for field in ('anchor_mhz','score','rate_hz_s'):
                lead[field]=float(lead[field])
            results.append(assess(lead))
assert len(results)==len(survivors)
write(OUT/'secondary-stability.json',results)
for r in results:
    print(r['candidate_id'],r['duration_rows'],[(r[k]['free']['rate_hz_s'],round(r[k]['original']['score'],3),round(r[k]['stationary']['score'],3)) for k in ('whole','first','last')])
