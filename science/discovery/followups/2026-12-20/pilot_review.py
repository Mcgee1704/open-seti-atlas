"""Fix the next held-out visits and test influence of the largest pilot maximum."""
from pathlib import Path
import numpy as np
import csv,json
p=Path(__file__).parent
read=lambda f:json.loads(f.read_bytes())
hold=read(p.parent/'2026-12-19/pilot-control.json')['held_out_scans']
pilots=[]
for d in [p/'second',p]:
    with (d/'ata-events.csv').open() as fp: rows=list(csv.DictReader(fp))
    scans=sorted({x['scan'] for x in rows})
    assert len(scans)==6 and sorted(scans+hold)[::8]==scans
    a=np.full((2,6,81),-np.inf)
    for r in rows:
        k=int(r['target_beam']),scans.index(r['scan']),40+int(r['anchor_offset_bins'])//12
        a[k]=max(a[k],float(r['margin']))
    assert np.isfinite(a).all()
    top=(a>=np.sort(a,axis=2)[:,:,-4,None]).sum(axis=1)
    delta=top[0]-top[1]
    ix=a[0,:,40].argmax()
    trimmed=np.delete(a[0],ix,axis=0).max(axis=0)
    lead=read(d/'selection.json')
    pilots.append(dict(candidate_id=lead['candidate_id'],anchor_mhz=lead['anchor_mhz'],rate_hz_s=lead['rate_hz_s'],
        top_four=top[:,40].tolist(),count_difference_rank=int((delta>=delta[40]).sum()),removed=scans[ix],
        rank_without_strongest=int((trimmed>=trimmed[40]).sum())))
(p/'pilot-control.json').write_text(json.dumps(dict(pilots=pilots,held_out_scans=hold,
    primary='Rank the difference in top-four visit counts across 81 positions using the 35 reserved visits alone.',
    secondary='Separately report median difference, paired wins, peak rank and deletion of the highest target visit.'),indent=2)+'\n')
