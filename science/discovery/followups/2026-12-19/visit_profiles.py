"""Resolve the free maximum into individual visits, keeping both beams and native samples."""
from observe import OUT,ROOT,read,write,file_digest,table
from recurrence import series
from search import MID
import numpy as np
import math
folder=OUT/'previous'
lead=read(folder/'selection.json')
scans=read(folder/'ata-samples.json')[lead['candidate_id']]
rows=[]
for scan,m in sorted(scans.items()):
    x=[]
    for i,h in sorted(m.items()):
        z=np.load(ROOT/'ata'/f"{scan}-{i}-{lead['candidate_id']}.npy",allow_pickle=False)
        assert file_digest(z)==h['sha256']
        x.append(series(z))
    z=np.stack(x)
    dt,df=h['tsamp'],h['foff']*1e6
    origin=MID+(lead['anchor_mhz']-h['center_mhz'])/h['foff']
    n=math.floor(lead['duration_s']/dt)
    best=[None,None]
    for dur in [n,n+1]:
        rel=np.arange(dur)
        slopes=np.arange(-40,41)/20
        step=slopes*dt/df
        pos=origin+np.arange(-2,3)[None,:,None]+step[:,None,None]*(rel-(dur-1)/2)
        ix=np.rint(pos).astype(int)[:,:,:,None]+np.arange(-7,8)
        phase=(np.arange(9)+.5)/9-.5
        kernel=np.mean(np.sinc((ix-pos[:,:,:,None])[:,:,:,:,None]-step[:,None,None,None,None]*phase)**2,axis=-1)
        kernel/=np.linalg.norm(kernel,axis=-1,keepdims=True)
        for t in range(z.shape[1]-dur+1):
            values=(z[:,t+rel[None,None,:,None],ix]*kernel).sum(axis=-1)/np.sqrt(dur)
            scores=values.sum(axis=-1)
            for beam in [0,1]:
                margin=scores[beam]-np.maximum(0,scores[1-beam])
                j,k=np.unravel_index(margin.argmax(),margin.shape)
                if best[beam] is None or margin[j,k]>best[beam]['margin']:
                    v=values[beam,j,k]
                    best[beam]=dict(scan=scan,beam=beam,margin=float(margin[j,k]),score=float(scores[beam,j,k]),
                        control=float(scores[1-beam,j,k]),slope_hz_s=float(slopes[j]),adjustment_bins=int(k)-2,
                        start_row=t,rows=dur,positive=int((v>0).sum()),largest_positive_share=float(v.max()/np.maximum(v,0).sum()))
    rows.extend(best)
for beam,field in enumerate(['free','free_reverse']):
    value=max(r['margin'] for r in rows if r['beam']==beam)
    assert abs(value-read(folder/'robustness.json')[field]['maximum'])<1e-6
table(folder/'visit-profiles.csv',sorted(rows,key=lambda r:(r['beam'],-r['margin'])))
