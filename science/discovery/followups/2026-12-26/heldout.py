"""Evaluate the frozen July split and all 80 frequency controls."""
import csv,json
from pathlib import Path
import numpy as np
base=Path(__file__).parent
read=lambda f:json.loads(f.read_text())
plan=read(base.parent/'2026-12-23/pilot-control.json')
result={}
for label,d,n in [('previous',base/'previous',35),('pilot',base,6),('second',base/'second',35)]:
    lead=read(d/'selection.json')
    with (d/'ata-events.csv').open() as fp: rows=list(csv.DictReader(fp))
    visits=sorted({r['scan'] for r in rows})
    assert len(visits)==n and (visits==plan['held_out_scans'] if n==35 else set(visits).isdisjoint(plan['held_out_scans']))
    if n==35:
        frozen=plan if label=='previous' else read(base/'pilot-control.json')
        assert visits==frozen['held_out_scans'] and lead['candidate_id']==frozen['pilots'][0]['candidate_id']
    v=np.full((2,n,81),-np.inf)
    for r in rows:
        assert r['candidate_id']==lead['candidate_id']
        t,i,j=int(r['target_beam']),visits.index(r['scan']),40+int(r['anchor_offset_bins'])//12
        v[t,i,j]=max(v[t,i,j],float(r['margin']))
    assert np.isfinite(v).all()
    top=(v>=np.sort(v,axis=2)[:,:,-4,None]).sum(axis=1)
    diff=v[0]-v[1]
    ix=v[0,:,40].argmax()
    control=dict(target=top[0],reversed=top[1],contrast=top[0]-top[1],median_difference=np.median(diff,axis=0),
        target_wins=(diff>0).sum(axis=0),peak=v[0].max(axis=0),trimmed_peak=np.delete(v[0],ix,axis=0).max(axis=0))
    with (d/'positions.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['offset_bins',*control])
        for i in range(81):writer.writerow([(i-40)*12,*[x[i] for x in control.values()]])
    result[label]=dict(candidate=lead['candidate_id'],visits=n,removed=visits[ix],
        anchor={k:x[40].item() for k,x in control.items()},
        ranks_including_ties={k:int((x>=x[40]).sum()) for k,x in control.items()})
(base/'beam-test.json').write_text(json.dumps(result,indent=2)+'\n')
