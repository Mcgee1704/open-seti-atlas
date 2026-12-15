"""Complete the last truncated follow-ups at strip boundaries with separately verified slices."""
import csv
import numpy as np
from observe import OUT,ROOT,read,write,table,survey,ResilientArchive,file_digest,LIMIT
from recurrence import series,forced
from search import MID
manifest=read(OUT/'samples.json')
cache=ROOT/'boundary'
cache.mkdir(exist_ok=True)
survey.fetch.ArchiveFile=ResilientArchive
samples={}
results=[]
with (OUT/'leads.csv').open() as fp:
    leads={r['candidate_id']:r for r in csv.DictReader(fp)}
with (OUT/'adjacent.csv').open() as fp:
    for r in csv.DictReader(fp):
        if r['trials']==r['possible']:
            continue
        lead=leads[r['candidate_id']]
        scan=r['test_scan']
        h=manifest[scan]['header']
        b,c=map(int,r['nearest_window'].split('-b')[1].split('-f'))
        c+=1024 if c==survey.CENTERS[-1] else -1024
        key=f'C26-b{b}-f{c}'
        source=manifest[scan]['header']['url']
        survey.fetch.BLOCKS=(b,)
        survey.fetch.CENTERS=(c,)
        label=f'{scan}-{key}'
        folder=cache/label
        folder.mkdir(exist_ok=True)
        s,rec=survey.fetch.one((source,folder,'C26'))
        assert s==scan and rec['header']==h
        samples[label]=rec
        a=np.load(folder/f'{scan}-{b}.npy',allow_pickle=False)[0]
        m=rec['windows'][key]
        assert file_digest(a)==m['sha256']
        origin=MID+(float(r['predicted_mhz'])-m['frequency_mhz'])/h['foff']
        fit=forced(series(a),origin,float(lead['rate_hz_s']),round(float(lead['duration_s'])/h['tsamp']),
                   h['tsamp'],h['foff']*1e6,True,True)
        assert fit and fit['valid_trials']==int(r['possible'])
        results.append(dict(candidate_id=r['candidate_id'],scan=s,role=r['role'],window_id=key,
                       predicted_mhz=r['predicted_mhz'],above=fit['score']>LIMIT,**fit))
write(OUT/'boundary-samples.json',samples)
table(OUT/'boundary.csv',results)
