"""Revisit incomplete continuous-drift tests using an adjacent strip, without changing primary results."""
from pathlib import Path
import sys,csv,json
import numpy as np
from observe import OUT,read,write,file_digest,table,LIMIT
from recurrence import forced,series
from search import MID
def rows(p):
    with p.open() as fp:return list(csv.DictReader(fp))
# Each argument after the workspace maps an archive section to its local c26 directory.
paths=dict(x.split('=',1) for x in sys.argv[2:])
manifests={k:read(OUT.parent/k/'samples.json') for k in paths}
def cube(section,scan,key):
    block,offset=map(int,key.split('-b')[1].split('-f'))
    m=manifests[section][scan]
    offsets=sorted(int(k.split('-f')[1]) for k in m['windows'] if k.startswith(f'C26-b{block}-'))
    z=np.load(Path(paths[section])/f'{scan}-{block}.npy',allow_pickle=False,mmap_mode='r')[offsets.index(offset)]
    assert file_digest(z)==m['windows'][key]['sha256']
    return z
results=[]
for name,source in manifests.items():
    folder=OUT.parent/name
    if not (folder/'adjacent.csv').exists():continue
    incomplete=[x for x in rows(folder/'adjacent.csv') if int(x['trials'])<int(x['possible'])]
    if not incomplete:continue
    fits={(r['source_scan'],r['window_id'],r['test_scan']):r for r in rows(folder/'recurrence.csv') if r['hypothesis']=='continuous_drift'}
    for r in incomplete:
        ident=r['candidate_id']
        s=r['test_scan']
        src=ident.split('-')[3]
        key=ident.split(src+'-')[1]
        fit=fits[src,key,s]
        rate=float(fit['rate_hz_s'])
        h=source[s]['header']
        f=float(r['predicted_mhz'])
        old=r['nearest_window']
        block,offset=map(int,old.split('-b')[1].split('-f'))
        shift=1024 if f<source[s]['windows'][old]['frequency_mhz'] else -1024
        new=f'C26-b{block}-f{offset+shift}'
        rec=dict(section=name,candidate_id=ident,test_scan=s,role=r['role'],predicted_mhz=f,drift_hz_s=rate,
            prior_trials=int(r['trials']),possible=int(r['possible']),prior_score=r['score'],next_window=new,
            new_section=None,valid_trials=0,score=None,above=None)
        for k,m in manifests.items():
            if s not in m or new not in m[s]['windows']:continue
            assert all(m[s]['header'][j]==h[j] for j in ('url','tstart','tsamp','foff','fch1','etag'))
            z=cube(k,s,new)
            prior=cube(name,s,old)
            left,right=(prior,z) if shift>0 else (z,prior)
            assert np.array_equal(left[:,1024:],right[:,:777])
            origin=MID+(f-m[s]['windows'][new]['frequency_mhz'])/h['foff']
            test=forced(series(z),origin,rate,int(fit['duration_rows']),h['tsamp'],h['foff']*1e6,True,True)
            if test:
                rec.update(new_section=k,valid_trials=test['valid_trials'],score=test['score'],above=bool(test['score']>LIMIT))
            break
        results.append(rec)
table(OUT/'bridge.csv',results)
summary=dict(previously_incomplete=len(results),complete=sum(x['valid_trials']==x['possible'] for x in results),
    crossings=sum(x['above'] is True for x in results),peak=max((x['score'] for x in results if x['score'] is not None),default=None))
write(OUT/'bridge.json',summary)
print(summary)
