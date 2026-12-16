"""Recompute every crossing from the underlying spectra at the published fit."""
import csv
import numpy as np
from observe import OUT, CACHE, read, write, file_digest, survey, LIMIT, table
from recurrence import series
from search import MID

m=read(OUT/'samples.json')
rows=[]
with (OUT/'events.csv').open() as fp:
    for e in csv.DictReader(fp):
        if float(e['score'])<=LIMIT:
            continue
        key,s=e['window_id'],e['scan']
        b,c=map(int,key.split('-b')[1].split('-f'))
        raw=np.load(CACHE/f'{s}-{b}.npy',mmap_mode='r')[survey.CENTERS.index(c)]
        assert file_digest(raw)==m[s]['windows'][key]['sha256']
        z=series(raw)
        start,n=int(e['start_row']),int(e['duration_rows'])
        slope=float(e['rate_hz_s'])*float(e['dt_s'])/float(e['df_hz'])
        t=np.arange(start,start+n)
        p=MID+float(e['offset_bin_at_scan_midpoint'])+slope*(t-(len(z)-1)/2)
        base=MID+int(np.floor(float(e['offset_bin_at_scan_midpoint'])))
        bins=base+np.rint(p-base).astype(int)[:,None]+np.arange(-7,8)
        phase=(np.arange(9)+.5)/9-.5
        w=np.mean(np.sinc((bins-p[:,None])[:,:,None]-slope*phase)**2,axis=2)
        v=np.sum(z[t[:,None],bins]*w,axis=1)/np.linalg.norm(w,axis=1)
        err=abs(v.sum()/np.sqrt(n)-float(e['score']))
        assert err<1e-4,(key,s,err)
        rows.append(dict(candidate_id=f'GBT-61027-blc26-{s}-{key}',role=e['role'],duration_rows=n,
            score=float(e['score']),error=float(err),positive=int((v>0).sum()),
            strongest_positive_share=float(v.max()/np.maximum(v,0).sum()),
            without_peak=float((v.sum()-v.max())/np.sqrt(n-1))))
table(OUT/'contributions.csv',rows)
summary={}
for role in ['ON','OFF']:
    r=[a for a in rows if a['role']==role]
    summary[role]=dict(n=len(r),all_positive=sum(a['positive']==a['duration_rows'] for a in r),
        above_without_peak=[a['candidate_id'] for a in r if a['without_peak']>LIMIT],
        largest_error=max(a['error'] for a in r))
write(OUT/'contributions.json',summary)
print(summary)
