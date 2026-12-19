"""Measure fixed-channel persistence and transfer both selected profiles across visits."""
from observe import OUT,read,write,table,load_scan
import observe,csv,numpy as np
from search import MID
from recurrence import series,forced
observe.manifest=read(OUT/'samples.json')
key='C26-b14-f194560'
with (OUT/'near-repeats.csv').open() as fp:
    pair=next(r for r in csv.DictReader(fp) if r['window_id']==key)
checks=[]
for s,(z,f,h) in sorted(load_scan('C26',key,None,None).items()):
    df=h['foff']*1e6
    origin=MID+(float(pair['high_mhz'])-f)*1e6/df
    loc=round(origin)+np.arange(-480,481,12)[:,None]+np.arange(-2,3)
    assert loc.min()>=0 and loc.max()<z.shape[1]
    strength=np.median(z,axis=0)[loc].max(axis=1)
    power=z[:,loc[40]].max(axis=1)
    ref=z[:,loc].max(axis=2)
    rank=(ref>=power[:,None]).sum(axis=1)
    t=series(z)
    stats=dict(scan=s,role='ON' if int(s)%2 else 'OFF',median_line_rank=int((strength>=strength[40]).sum()),
        top4_rows=int((rank<=4).sum()),first36_top4=int((rank[:36]<=4).sum()),last13_top4=int((rank[36:]<=4).sum()))
    for side in ('high','low'):
        pos=MID+(float(pair[side+'_mhz'])-f)*1e6/df
        result=forced(t,pos,float(pair['slope_'+side]),12,h['tsamp'],df,True,False)
        stats[side+'_score']=result['score']
        stats[side+'_start']=result['start_row']
    checks.append(stats)
table(OUT/'visit-pair.csv',checks)
