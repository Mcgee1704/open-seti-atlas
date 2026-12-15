"""One-row maxima on blocks excluded from the paired calibration experiment."""
from itertools import combinations
from collections import Counter
import numpy as np
from observe import OUT,read,write,table,load_scan
import observe
from benchmark import pulse

observe.manifest=read(OUT/'samples.json')
gate=read(OUT/'benchmark.json')['pulse']['threshold']
events=[]
hits=[]
for key in sorted(observe.manifest['0045']['windows']):
    if int(key.split('-b')[1].split('-')[0])<28:
        continue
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
