"""One-row maxima on previously unsearched spectra, with frozen threshold."""
from itertools import combinations
from collections import Counter
import numpy as np
from observe import OUT,read,write,table,load_scan
import observe
from search import MID

# A pulse in one integration carries no information on the sign of its drift.
def pulse(a):
    y = a.astype(float)
    mu = np.median(y,axis=1,keepdims=True)
    y = (y-mu) / (1.4826*np.median(abs(y-mu),axis=1,keepdims=True))
    y -= np.median(y,axis=0)
    z = np.cumsum(np.pad(y,((0,0),(1,0))),axis=1)
    best = -np.inf
    for width in range(1,6):
        lo = MID-512-width//2
        scores = (z[:,lo+width:lo+width+1024]-z[:,lo:lo+1024])/np.sqrt(width)
        t,k = np.unravel_index(scores.argmax(),scores.shape)
        if scores[t,k]>best:
            best = scores[t,k]
            result = dict(score=float(best),start_row=int(t),duration_rows=1,
                          offset_bin_at_scan_midpoint=float(k+lo+(width-1)/2-MID),rate_hz_s=0.)
    return result


observe.manifest=read(OUT/'samples.json')
gate=read(OUT.parent/'2026-12-16/benchmark.json')['pulse']['threshold']
events=[]
hits=[]
for key in sorted(observe.manifest['0045']['windows']):
    peaks=[]
    for scan,(a,f,h) in sorted(load_scan('C26',key,None,None).items()):
        v=pulse(a)
        row=dict(candidate_id=f'GBT-61027-blc26-{scan}-{key}-pulse',window_id=key,scan=scan,
             role='ON' if int(scan)%2 else 'OFF',score=v['score'],threshold=gate,
             above=v['score']>gate,frequency_mhz=f+h['foff']*v['offset_bin_at_scan_midpoint'],
             row=v['start_row'],duration_s=h['tsamp'],offset_bins=v['offset_bin_at_scan_midpoint'])
        events.append(row)
        if row['above']:
            peaks.append(row)
    for a,b in combinations(peaks,2):
        if abs(a['offset_bins']-b['offset_bins'])<=2:
            hits.append([a['candidate_id'],b['candidate_id']])
table(OUT/'pulses.csv',events)
write(OUT/'pulses.json',dict(windows=len(events)//6,threshold=gate,above=Counter(
      e['role'] for e in events if e['above']),within_two_bins=hits,
      strongest={role:max((e for e in events if e['role']==role),key=lambda e:e['score']) for role in ['ON','OFF']}))
