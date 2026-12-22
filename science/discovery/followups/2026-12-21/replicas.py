"""Look for spectral replicas at the same recorder offset, in all available blocks."""
import numpy as np
from observe import OUT, CACHE, read, table, write, survey, file_digest, LIMIT
from recurrence import series, forced
from search import MID
man=read(OUT/'samples.json')
import csv
with (OUT/'leads.csv').open() as fp:
    candidates={r['candidate_id']:r for r in csv.DictReader(fp)}
summaries=[]
for ident in read(OUT/'contributions.json')['ON']['above_without_peak']:
    lead=candidates[ident]
    for field in ('duration_s','rate_hz_s','anchor_mhz','score'):
        lead[field]=float(lead[field])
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
    summary_error=next(r['score'] for r in rows if r['original'] and r['scan']==src)-lead['score']
    with (OUT/'contributions.csv').open() as fp:
        trace=next(r for r in csv.DictReader(fp) if r['candidate_id']==ident)
    assert float(trace['error'])<1e-4 and float(trace['score'])==lead['score']
    assert lead['score']+summary_error>LIMIT
    other=[r for r in rows if not r['original']]
    summary=dict(candidate_id=lead['candidate_id'],other_tests=len(other),above=sum(r['above'] for r in other),
                 peak=max(other,key=lambda r:r['score']))
    summary['fixed_refit_minus_grid_score']=summary_error
    summary['grid_reconstruction_error']=float(trace['error'])
    summary['relative_bin']=c+ch
    summary['anchor_mhz']=lead['anchor_mhz']
    summary['reference_lines']=int(lead['reference_lines'])
    summaries.append(summary)
write(OUT/'replicas.json',summaries)
