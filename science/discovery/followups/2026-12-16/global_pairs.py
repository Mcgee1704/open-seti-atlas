"""Cross-window, cross-scan coincidences on actual event times, including older slices."""
import csv
from collections import Counter
from itertools import combinations
import numpy as np
from observe import HERE, write, read

dirs=[]
for day in ['2026-12-14','2026-12-15','2026-12-16']:
    d=HERE.parent/day
    names=read(d/'inventory.json')['coverage'] if d!=HERE else ['.','fifth']
    dirs.extend(d/name for name in names if (d/name/'events.csv').exists())
by_scan={}
seen=set()
for folder in dirs:
    meta=read(folder/'samples.json')
    with (folder/'events.csv').open() as fp:
        for r in csv.DictReader(fp):
            s=r['scan']
            k=r['window_id']
            assert (s,k) not in seen
            seen.add((s,k))
            if r['exceeds']!='True': continue
            h=meta[s]['header']
            dt=float(r['dt_s'])
            t=(int(r['start_row'])+int(r['duration_rows'])/2)*dt
            rate=float(r['rate_hz_s'])
            df=float(r['df_hz'])
            hz=(float(r['center_mhz'])-7100)*1e6+df*float(r['offset_bin_at_scan_midpoint'])+rate*(t-h['shape'][0]*dt/2)
            by_scan.setdefault(s,[]).append(dict(window=k,scan=s,role=r['role'],rate=rate,
                mhz=7100+hz/1e6,sec=(h['tstart']-61027)*86400+t,score=float(r['score']),
                file=str((folder/'events.csv').relative_to(HERE.parent)),today=HERE in (folder,*folder.parents)))
matches=[]
checks=Counter()
for i,j in combinations(sorted(by_scan),2):
    a=by_scan[i]
    b=by_scan[j]
    freq=np.array([p['mhz'] for p in b])
    sec=np.array([p['sec'] for p in b])
    rate=np.array([p['rate'] for p in b])
    new=np.array([p['today'] for p in b])
    for p in a:
        key=''.join(sorted([p['role'],b[0]['role']]))
        checks[key+'-new']+=int((new|p['today']).sum())
        checks[key+'-prior']+=int((~(new|p['today'])).sum())
        for mode,shift in [('midpoint',0),('linear',p['rate']*(sec-p['sec']))]:
            diff=(freq-p['mhz'])*1e6-shift
            for q in np.flatnonzero((abs(diff)<=abs(df))&(abs(rate-p['rate'])<=.1000001)):
                other=b[q]
                matches.append(dict(mode=mode,first=p,second=other,delta_hz=float(diff[q]),
                     across_windows=p['window']!=other['window'],involves_new=p['today'] or other['today']))
write(HERE/'global-pairs.json',dict(windows=len(seen)//6,threshold_hz=abs(df),
     max_rate_difference_hz_s=.10,comparisons_per_mode=checks,matches=matches))
print(len(seen)//6,len(matches),sum(m['involves_new'] for m in matches))
