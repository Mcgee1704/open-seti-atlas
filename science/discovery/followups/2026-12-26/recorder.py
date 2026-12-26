"""Refit the two selected profiles at fixed recorder offsets across strip nine."""
import sys
from pathlib import Path
import numpy as np
from observe import OUT,CACHE,read,write,table,survey,file_digest,LIMIT
from recurrence import series,forced
from search import MID
old=OUT.parent/'2026-12-23'
old_cache=Path(sys.argv[2])/'c26'
inputs={}
for day,cache in [(old,old_cache),(OUT,CACHE)]:
    manifest=read(day/'samples.json')
    cov=read(day/'coverage.json')
    assert cov['fine_offsets']==list(survey.CENTERS)
    for scan,meta in manifest.items():
        for b in cov['blocks']:
            assert (b,scan) not in inputs
            inputs[b,scan]=(cache,meta)
assert len(inputs)==384
results=[]
summary=[]
for folder in [old,OUT]:
    lead=read(folder/'selection.json')
    source=lead['scan']
    block,offset=map(int,lead['window_id'].split('-b')[1].split('-f'))
    m=inputs[block,source][1]
    shift=(lead['anchor_mhz']-m['windows'][lead['window_id']]['frequency_mhz'])/m['header']['foff']
    rows=[]
    for (b,s),(cache,meta) in sorted(inputs.items()):
        h=meta['header']
        k=f'C26-b{b}-f{offset}'
        x=np.load(cache/f'{s}-{b}.npy',allow_pickle=False,mmap_mode='r')[survey.CENTERS.index(offset)]
        assert file_digest(x)==meta['windows'][k]['sha256']
        fit=forced(series(x),MID+shift,lead['rate_hz_s'],round(lead['duration_s']/h['tsamp']),
                   h['tsamp'],h['foff']*1e6,True,False)
        rows.append(dict(candidate_id=lead['candidate_id'],scan=s,role='ON' if int(s)%2 else 'OFF',
                         block=b,original=b==block,frequency_mhz=meta['windows'][k]['frequency_mhz']+shift*h['foff'],
                         above=fit['score']>LIMIT,**fit))
    p=next(r for r in rows if r['original'] and r['scan']==source)
    assert abs(p['score']-lead['score'])<.005
    others=[r for r in rows if not r['original']]
    assert len(others)==378
    summary.append(dict(candidate_id=lead['candidate_id'],source_score=p['score'],other_tests=len(others),
                        crossings=sum(r['above'] for r in others),highest_other=max(others,key=lambda x:x['score'])))
    results.extend(rows)
table(OUT/'recorder.csv',results)
write(OUT/'recorder.json',summary)
