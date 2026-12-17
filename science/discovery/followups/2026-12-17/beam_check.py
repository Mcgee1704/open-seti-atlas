"""Exploratory paired beam-label sensitivity, evaluated after seeing the counts."""
from pathlib import Path
from itertools import product
import numpy as np
import csv,json
base=Path(__file__).parent
def check(folder,group_size):
    with (folder/'ata-events.csv').open() as fp:
        rows=list(csv.DictReader(fp))
    scans=sorted({r['scan'] for r in rows})
    a=np.full((2,len(scans),81),-np.inf)
    for r in rows:
        k=int(r['target_beam']),scans.index(r['scan']),40+int(r['anchor_offset_bins'])//12
        a[k]=max(a[k],float(r['margin']))
    assert np.isfinite(a).all()
    top=(a>=np.sort(a,axis=2)[:,:,-4,None]).astype(int)
    assert np.all(top.sum(axis=2)==4)
    d=top[0]-top[1]
    obs=int(d[:,40].sum())
    chunk=d.reshape(-1,group_size,81).sum(axis=1)
    swaps=np.array(list(product([-1,1],repeat=len(chunk))))@chunk
    summary=json.loads((folder/'ata-summary.json').read_text())
    assert all(int(top[i,:,40].sum())==summary[str(i)]['scans_top4'] for i in [0,1])
    return dict(pairs=len(scans),group_size=group_size,block_differences=chunk[:,40].tolist(),
        top_counts=top[:,:,40].sum(axis=1).tolist(),difference=obs,
        median_margin_difference=float(np.median(a[0,:,40]-a[1,:,40])),
        target_stronger=int((a[0,:,40]>a[1,:,40]).sum()),other_offsets_at_least=int((np.delete(d.sum(axis=0),40)>=obs).sum()),
        assignments=len(swaps),at_least_at_anchor=int((swaps[:,40]>=obs).sum()),
        at_least_any_position=int((swaps.max(axis=1)>=obs).sum()),
        signed_counts=d.sum(axis=0).tolist())
result=dict(held_out=check(base/'holdout',5),pilot=check(base.parent/'2026-12-16',1),
    interpretation='Exploratory whole-group beam swaps. Beam symmetry is unverified. These counts are not calibrated probabilities of origin.')
(base/'beam-check.json').write_text(json.dumps(result,indent=2)+'\n')
print({k:v for k,v in result['held_out'].items() if k!='signed_counts'})
