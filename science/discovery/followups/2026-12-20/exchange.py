"""Preserve scans, the reserved frequency region and neighbouring offsets in every beam swap."""
from pathlib import Path
from itertools import product
import numpy as np
import csv,json
base=Path(__file__).parent
folders=['previous']
def scores(folder):
    with (base/folder/'ata-events.csv').open() as fp:
        rows=list(csv.DictReader(fp))
    scans=sorted({r['scan'] for r in rows})
    assert len(scans)==(6 if folder=='.' else 35)
    a=np.full((2,len(scans),81),-np.inf)
    for r in rows:
        k=int(r['target_beam']),scans.index(r['scan']),40+int(r['anchor_offset_bins'])//12
        a[k]=max(a[k],float(r['margin']))
    assert np.isfinite(a).all()
    top=(a>=np.sort(a,axis=2)[:,:,-4,None]).astype(int)
    assert np.all(top.sum(axis=2)==4)
    summary=json.loads((base/folder/'ata-summary.json').read_text())
    assert all(int(top[i,:,40].sum())==summary[str(i)]['scans_top4'] for i in [0,1])
    return scans,top
scans,flags=scores('previous')
plan=json.loads((base.parent/'2026-12-19/pilot-control.json').read_text())
assert scans==plan['held_out_scans']
assert not set(scans)&set(json.loads((base.parent/'2026-12-19/ata-samples.json').read_text())[plan['candidate_id']])
delta=flags[0]-flags[1]
groups=np.array_split(np.arange(len(scans)),7)
chunk=np.stack([delta[g].sum(axis=0) for g in groups])
signs=np.array(list(product([-1,1],repeat=len(groups))))
sim=signs@chunk
observed=sim[-1]
assert np.array_equal(observed,delta.sum(axis=0))
value=int(observed[40])
check=dict(top_counts=flags[:,:,40].sum(axis=1).tolist(),difference=value,
    group_differences=chunk[:,40].tolist(),position_differences=observed.tolist(),
    rank_of_81=int((observed>=value).sum()),ties=int((observed==value).sum()),
    fixed=int((sim[:,40]>=value).sum()),any_of_81=int((sim.max(axis=1)>=value).sum()))
result=dict(group_sizes=[len(g) for g in groups],assignments=len(signs),
    direction='target minus reversed, greater than or equal',checks={'previous':check})
(base/'exchange.json').write_text(json.dumps(result,indent=2)+'\n')
