"""Reconcile strip eight and the independent line-spacing controls."""
import csv, json
from pathlib import Path
from statistics import median
d=Path(__file__).parent
prior=d.parent/'2026-12-21'
load=lambda p: json.loads(p.read_bytes())
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
a,b=[load(p/'coverage.json') for p in (prior,d)]
assert not set(a['blocks'])&set(b['blocks']) and sorted(a['blocks']+b['blocks'])==list(range(64))
assert a['fine_offsets']==b['fine_offsets'] and not any(b['incomplete'].values())
events=rows(prior/'events.csv')+rows(d/'events.csv')
assert len(events)==len({(r['window_id'],r['scan']) for r in events})==12288
s=dict(blocks=64,windows=2048,measurements=len(events),new_slices=a['incomplete'],reused=load(prior/'inventory.json')['next_search']['unscored_cache'])
for role in ('ON','OFF'):
    g=[x for x in events if x['role']==role]
    s[role]=dict(fits=len(g),crossings=sum(x['exceeds']=='True' for x in g))
c=rows(d/'comb-control.csv')
assert len(c)==len({(x['site'],x['scan'],x['window'],x['role']) for x in c})==72
assert sorted((x['scan'],x['window'],x['rank']) for x in c if x['site']=='GBT')==sorted((x['scan'],x['window'],x['rank']) for x in rows(d/'prediction.csv'))
result=dict(strip_eight=s,spacing=load(d/'spacing.json'),prediction={})
for site in ('GBT','ATA'):
    result['prediction'][site]={}
    for role in ('target','reference'):
        g=[x for x in c if x['site']==site and x['role']==role]
        assert len(g)==(12 if site=='GBT' else 24)
        result['prediction'][site][role]=dict(tests=len(g),rank_one=sum(x['rank']=='1' for x in g),top_two=sum(int(x['rank'])<=2 for x in g),median_contrast_db=median(float(x['contrast_db']) for x in g))
(d/'reconciliation.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['prediction'])
