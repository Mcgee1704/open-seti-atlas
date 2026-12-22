"""Preserve scans, the reserved frequency region and neighbouring offsets in every beam swap."""
from pathlib import Path
from itertools import product
import numpy as np
import csv,json
base=Path(__file__).parent
folders=["previous","second"]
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
    return scans,top,a
prior=base.parent/'2026-12-21'
plan=json.loads((prior/'pilot-control.json').read_text())
signs=np.array(list(product([-1,1],repeat=7)))
checks={}
counts=[]
medians=[]
for folder,prior in zip(folders,[prior,base],strict=True):
    source="."
    plan=json.loads((prior/"pilot-control.json").read_text())
    lead=plan["pilots"][0]
    scans,flags,a=scores(folder)
    assert scans==plan['held_out_scans']
    assert json.loads((base/folder/'selection.json').read_text())==json.loads((prior/source/'selection.json').read_text())
    pilot=json.loads((prior/source/'ata-samples.json').read_text())[lead['candidate_id']]
    assert not set(scans)&set(pilot) and len(pilot)==6
    delta=flags[0]-flags[1]
    groups=np.arange(35)//5
    chunk=np.stack([delta[groups==j].sum(axis=0) for j in range(7)])
    sim=signs@chunk
    observed=sim[-1]
    assert np.array_equal(observed,delta.sum(axis=0))
    value=int(observed[40])
    draws=[]
    for sign in signs:
        x,y=np.median(np.where((sign[groups]<0)[None,:,None],a[::-1],a),axis=1)
        draws.append(x-y)
    draws=np.stack(draws)
    med=draws[-1,40]
    wins=int((a[0,:,40]>a[1,:,40]).sum())
    checks[folder]=dict(candidate_id=lead['candidate_id'],top_counts=flags[:,:,40].sum(axis=1).tolist(),
        difference=value,group_differences=chunk[:,40].tolist(),position_differences=observed.tolist(),
        rank_of_81=int((observed>=value).sum()),ties=int((observed==value).sum()),
        fixed=int((sim[:,40]>=value).sum()),any_of_81=int((sim.max(axis=1)>=value).sum()),
        target_wins=wins,beam_medians=np.median(a[:,:,40],axis=1).tolist(),median_difference=float(med),
        median_rank=int((draws[-1]>=med).sum()),median_fixed=int((draws[:,40]>=med).sum()),
        median_any=int((draws.max(axis=1)>=med).sum()))
    counts.append(sim)
    medians.append(draws)
for c in checks.values():
    c['any_of_162']=int((np.stack(counts).max(axis=(0,2))>=c['difference']).sum())
    c['median_any_of_162']=int((np.stack(medians).max(axis=(0,2))>=c['median_difference']).sum())
result=dict(group_sizes=[5]*7,assignments=len(signs),direction='target minus reversed, greater than or equal',checks=checks)
(base/'exchange.json').write_text(json.dumps(result,indent=2)+'\n')
