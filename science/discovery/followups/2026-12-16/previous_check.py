"""Compare exactly the two missing simultaneous beam pairs with the prior 39."""
from observe import HERE, ROOT, read, write, file_digest
import numpy as np
import csv
prior=HERE.parent/'2026-12-15'
dest=HERE/'previous'
key=read(dest/'selection.json')['candidate_id']
old=read(prior/'ata-samples.json')[key]
new=read(dest/'ata-samples.json')[key]
missing=set(read(prior/'ata-coverage.json')['missing_beams'])
assert set(new)-set(old)==missing and len(new)==41 and len(old)==39
for s,m in new.items():
    if s in old:
        assert old[s]==m
    assert m['0']['tstart']==m['1']['tstart'] and m['0']['src_dej']!=m['1']['src_dej']
    for i,h in m.items():
        a=np.load(ROOT/'ata'/f'{s}-{i}-{key}.npy',allow_pickle=False)
        assert file_digest(a)==h['sha256']
def byscan(folder):
    with (folder/'ata-scans.csv').open() as fp:
        return {(r['scan'],r['target_beam']):r for r in csv.DictReader(fp)}
a,b=byscan(prior),byscan(dest)
assert len(b)==82 and all(b[k]==v for k,v in a.items())
write(dest/'comparison.json',dict(candidate_id=key,added=[b[s,i] for s in sorted(missing) for i in ['0','1']],
      before=read(prior/'ata-summary.json'),after=read(dest/'ata-summary.json'),unchanged_pairs=39))
