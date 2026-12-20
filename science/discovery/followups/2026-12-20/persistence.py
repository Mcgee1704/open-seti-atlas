"""Measure fixed-channel persistence and transfer both selected profiles across visits."""
from observe import OUT,read,write,table,load_scan
import observe,csv,numpy as np
from search import MID
from recurrence import series,forced
observe.manifest=read(OUT/'samples.json')
matches=[x for x in read(OUT/'global-pairs.json')['matches'] if x['involves_new']]
windows={x[k]['window'] for x in matches for k in ('first','second')}
assert len(windows)==1
key=windows.pop()
pairs={(x['first']['scan'],x['second']['scan']) for x in matches}
anchor=matches[0]['first']['mhz']
write(OUT/'line-summary.json',dict(window=key,anchor_mhz=anchor,mode_matches=len(matches),unique_pairs=len(pairs),pairs=sorted(pairs)))
checks=[]
for s,(z,f,h) in sorted(load_scan('C26',key,None,None).items()):
    df=h['foff']*1e6
    origin=MID+(anchor-f)*1e6/df
    loc=round(origin)+np.arange(-480,481,12)[:,None]+np.arange(-2,3)
    assert loc.min()>=0 and loc.max()<z.shape[1]
    strength=np.median(z,axis=0)[loc].max(axis=1)
    power=z[:,loc[40]].max(axis=1)
    ref=z[:,loc].max(axis=2)
    rank=(ref>=power[:,None]).sum(axis=1)
    t=series(z)
    stats=dict(scan=s,role='ON' if int(s)%2 else 'OFF',median_line_rank=int((strength>=strength[40]).sum()),
        top4_rows=int((rank<=4).sum()),first36_top4=int((rank[:36]<=4).sum()),last13_top4=int((rank[36:]<=4).sum()))
    fit=forced(t,origin,0.,12,h['tsamp'],df,True,False)
    stats.update(score=fit['score'],start_row=fit['start_row'],above=fit['score']>observe.LIMIT)
    checks.append(stats)
table(OUT/'line-control.csv',checks)
