"""Two forced comparisons only. No additional primary windows."""
import csv
import numpy as np
from observe import OUT,ROOT,CACHE,read,write,file_digest,table,survey,ResilientArchive,LIMIT
from recurrence import forced,series
from search import MID
folder=ROOT/'edge'
folder.mkdir(exist_ok=True)
survey.BLOCKS=(12,)
survey.CENTERS=(231424,)
survey.fetch.ArchiveFile=ResilientArchive
manifest=read(OUT/'samples.json')
with (OUT/'bridge.csv').open() as fp:
    gaps=[r for r in csv.DictReader(fp) if not r['new_section']]
assert [x['test_scan'] for x in gaps]==['0045','0046']
with (OUT/'recurrence.csv').open() as fp:
    fits={r['test_scan']:r for r in csv.DictReader(fp) if r['window_id']=='C26-b12-f230400' and r['source_scan']=='0049' and r['hypothesis']=='continuous_drift'}
data={}
for r in gaps:
    s=r['test_scan']
    src=read(OUT/'sources.json')[int(s)-45]
    scan,m=survey.get((src,folder,'C26'))
    assert s==scan and m['header']==manifest[s]['header']
    data[s]=m
    old=np.load(CACHE/f'{s}-12.npy',allow_pickle=False)[-1]
    z=np.load(folder/f'{s}-12.npy',allow_pickle=False)[0]
    h=m['header']
    new=m['windows'][r['next_window']]
    assert file_digest(z)==new['sha256'] and file_digest(old)==manifest[s]['windows']['C26-b12-f230400']['sha256']
    assert np.array_equal(old[:,1024:],z[:,:777])
    origin=MID+(float(r['predicted_mhz'])-new['frequency_mhz'])/h['foff']
    fit=forced(series(z),origin,float(r['drift_hz_s']),int(fits[s]['duration_rows']),h['tsamp'],h['foff']*1e6,True,True)
    assert fit['valid_trials']==int(r['possible'])
    r.update(new_section='forced edge',valid_trials=fit['valid_trials'],score=fit['score'],above=bool(fit['score']>LIMIT))
write(OUT/'edge-inputs.json',data)
table(OUT/'edge.csv',gaps)
