"""Cross-check each lead with the raw spectral series of every pointing."""
import sys
import numpy as np
import observe
from observe import OUT, read, table, load_scan
from recurrence import series
from search import MID
observe.manifest=read(OUT/'samples.json')
folder=OUT/'pilot' if '--first14' in sys.argv else OUT
lead=read(folder/'selection.json')
events=observe.recurrence.csv_events(OUT/'events.csv')
key=lead['window_id']
event=next(e for e in events if e['window_id']==key and e['scan']==lead['scan'])
dt=event['dt_s']
df=event['df_hz']
n=event['duration_rows']
r=lead['rate_hz_s']
rows=[]
image=[]
for scan,(a,f,h) in sorted(load_scan('C26',key,None,None).items()):
    z=series(a)
    center=MID+(lead['anchor_mhz']-f)*1e6/df
    for t,row in enumerate(z):
        k=round(center)
        # Ascending frequency, using true channel centers.
        b=np.arange(k+50,k-51,-1)
        image.append(dict(scan=scan,row=t,sec=(t+.5)*dt,**{f'bin{i}':float(v) for i,v in enumerate(row[b])}))
        tc=(t+.5-event['start_row']-n/2)*dt
        j=center+r*tc/df
        if scan==lead['scan']:
            offset=float(event['offset_bin_at_scan_midpoint'])
            j=MID+offset+r*dt/df*(t-(len(z)-1)/2)
            base=MID+int(np.floor(offset))
            bins=base+round(j-base)+np.arange(-7,8)
        else:
            bins=round(j)+np.arange(-7,8)
        phase=(np.arange(9)+.5)/9-.5
        kernel=np.mean(np.sinc(bins[:,None]-j-r*dt*phase/df)**2,axis=1)
        rows.append(dict(scan=scan,row=t,sec=(t+.5)*dt,relative_hz=r*tc,
            first_hz=(b[0]-center)*df,step_hz=-df,
            in_event=event['start_row']<=t<event['start_row']+n,
            contribution=float(row[bins]@kernel/np.linalg.norm(kernel)/np.sqrt(n))))
v=[x['contribution'] for x in rows if x['scan']==lead['scan'] and x['in_event']]
assert abs(sum(v)-lead['score'])<1e-4,(sum(v),lead)
print(lead['candidate_id'],len(v),sum(x>0 for x in v),sum(v),max(v),min(v))
table(folder/'profile.csv',rows)
table(folder/'pixels.csv',image)
