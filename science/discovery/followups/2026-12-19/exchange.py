"""Preserve scans, both frequency regions and neighbouring offsets in every beam swap."""
from pathlib import Path
from itertools import product
import numpy as np
import csv,json
base=Path(__file__).parent
folders=['previous','second']
def scores(folder):
    with (base/folder/'ata-events.csv').open() as fp:
        rows=list(csv.DictReader(fp))
    scans=sorted({r['scan'] for r in rows})
    assert len(scans)==(6 if folder=='.' else 41)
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
s,x=scores(folders[0])
t,y=scores(folders[1])
assert s==t
both=np.stack([x,y])
delta=both[:,0]-both[:,1]
groups=np.array_split(np.arange(41),8)
chunk=np.stack([delta[:,g].sum(axis=1) for g in groups])
signs=np.array(list(product([-1,1],repeat=8)))
sim=np.tensordot(signs,chunk,axes=1)
assert np.array_equal(sim[-1],delta.sum(axis=1))
result=dict(group_sizes=[len(g) for g in groups],assignments=len(signs),direction='target minus reversed, greater than or equal',checks={})
for j,folder in enumerate(folders):
    value=int(sim[-1,j,40])
    result['checks'][folder]=dict(top_counts=both[j,:,:,40].sum(axis=1).tolist(),difference=value,
        group_differences=chunk[:,j,40].tolist(),position_differences=sim[-1,j].tolist(),
        fixed=int((sim[:,j,40]>=value).sum()),any_of_81=int((sim[:,j].max(axis=1)>=value).sum()),
        any_of_162=int((sim.max(axis=(1,2))>=value).sum()))
(base/'exchange.json').write_text(json.dumps(result,indent=2)+'\n')

# Keep the six pilot visits separate from both complete frequency series.
pilot, flags=scores('.')
assert pilot==s[::8]
contrasts=flags[0]-flags[1]
permuted=np.array(list(product([-1,1],repeat=6))) @ contrasts
observed=int(permuted[-1,40])
control=dict(candidate_id=json.loads((base/'selection.json').read_text())['candidate_id'],
    observed_difference=observed,assignments=len(permuted),
    fixed_at_least=int((permuted[:,40]>=observed).sum()),
    any_position_at_least=int((permuted.max(axis=1)>=observed).sum()),
    positions_at_least=int((permuted[-1]>=observed).sum()),
    visit_differences=contrasts[:,40].tolist(),
    held_out_scans=[scan for scan in s if scan not in pilot])
assert len(control['held_out_scans'])==35
(base/'pilot-control.json').write_text(json.dumps(control,indent=2)+'\n')
