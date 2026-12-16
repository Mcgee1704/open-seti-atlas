"""Verify beam pairing, hashes, held-out scans and direction-swapped ranks."""
from observe import HERE, ROOT, read, write, file_digest
import numpy as np
from ata_holdout import aggregate
from ata_low import analyze
summary={}
old=HERE.parent/'2026-12-15'
for name in ['previous','holdout','.','fifth']:
    d=HERE/name
    if not (d/'ata-summary.json').exists():
        continue
    cache=ROOT/'fifth/ata' if name=='fifth' else ROOT/'ata'
    lead=read(d/'selection.json')
    k=lead['candidate_id']
    samples=read(d/'ata-samples.json')
    scans=samples[k]
    if name=='holdout':
        pilot=read(old/'fourth/ata-samples.json')[k]
        assert len(pilot)==6 and not set(scans).intersection(pilot)
    for scan,m in scans.items():
        assert m['0']['tstart']==m['1']['tstart'] and m['0']['src_dej']!=m['1']['src_dej']
        for i,h in m.items():
            assert int(i)==h['ibeam'] and h['source_name']=='JPLH_ATLAS'
            z=np.load(cache/f'{scan}-{i}-{k}.npy',allow_pickle=False)
            assert file_digest(z)==h['sha256']
    rows=analyze(samples,{k:(lead['anchor_mhz'],lead['rate_hz_s'],lead['duration_s'])},cache)
    stats,by=aggregate(rows)
    assert {str(i):v for i,v in stats.items()}==read(d/'ata-summary.json')
    summary[name]=dict(candidate_id=k,paired_scans=len(scans),rank=stats[0]['rank_of_81'],
                       reverse=stats[1]['rank_of_81'],top4=stats[0]['scans_top4'])
    print(name,summary[name],flush=True)
write(HERE/'ata-checks.json',summary)
