"""Look for spectral replicas at the same recorder offset, in all available blocks."""
import numpy as np
from observe import OUT, CACHE, read, table, write, survey, file_digest, LIMIT
from recurrence import series, forced
from search import MID
man=read(OUT/'samples.json')
for folder in [OUT,OUT/'pilot']:
    if not (folder/'selection.json').exists():
        continue
    lead=read(folder/'selection.json')
    src=lead['scan']
    b,c=map(int,lead['window_id'].split('-b')[1].split('-f'))
    ch=(lead['anchor_mhz']-man[src]['windows'][lead['window_id']]['frequency_mhz'])/man[src]['header']['foff']
    blocks=sorted({int(k.split('-b')[1].split('-f')[0]) for k in man[src]['windows']})
    rows=[]
    for scan,m in man.items():
        h=m['header']
        for block in blocks:
            key=f'C26-b{block}-f{c}'
            a=np.load(CACHE/f'{scan}-{block}.npy',mmap_mode='r')[survey.CENTERS.index(c)]
            assert file_digest(a)==m['windows'][key]['sha256']
            fit=forced(series(a),MID+ch,lead['rate_hz_s'],round(lead['duration_s']/h['tsamp']),
                       h['tsamp'],h['foff']*1e6,True,False)
            rows.append(dict(scan=scan,block=block,frequency_mhz=m['windows'][key]['frequency_mhz']+ch*h['foff'],
                original=block==b,role='ON' if int(scan)%2 else 'OFF',above=fit['score']>LIMIT,**fit))
    refit=next(r['score'] for r in rows if r['original'] and r['scan']==src)
    assert abs(refit-lead['score'])<0.005
    other=[r for r in rows if not r['original']]
    summary=dict(candidate_id=lead['candidate_id'],fixed_refit_minus_grid_score=refit-lead['score'],other_tests=len(other),above=sum(r['above'] for r in other),
                 peak=max(other,key=lambda r:r['score']))
    table(folder/'instrument.csv',rows)
    write(folder/'instrument.json',summary)
    print(summary)
