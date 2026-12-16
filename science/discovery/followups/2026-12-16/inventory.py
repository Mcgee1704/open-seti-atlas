"""Verify the six-way coverage and export the next unexamined strip."""
import csv, json, hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from observe import HERE, ROOT, read, write, file_digest, LIMIT

def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))

previous=HERE.parent/'2026-12-15'
plan=read(previous/'inventory.json')['next_search']
seen=set()
for prior in [HERE.parent/'2026-12-14',previous]:
    for sub in read(prior/'inventory.json')['coverage']:
        seen.update(r['window_id'] for r in rows(prior/sub/'events.csv'))
assert len(seen)==6560
result=dict(date='2026-12-16',target='3I/ATLAS',observation_date='2025-12-18',
            instrument='GBT blc26',input_revision='d0db8b0da9a01bf54f914eed29b56627cdcbf853',
            scans=plan['scans'],threshold=LIMIT,drift_hz_s=plan['drift_hz_s'],
            duration_rows=[2,3,4,6,8,12,16],coverage={},previous_windows=len(seen),
            sources='sources.json',benchmark=read(HERE/'benchmark.json'),ata_completion=read(HERE/'previous/comparison.json'),
            historical_seti_at_home=dict(url='https://setiathome.berkeley.edu/nebula/',status='Nebula is offline',ingested=0))
for name,start,first in [('.',100352,13),('fifth',133120,0),('sixth',165888,0)]:
    folder=HERE/name
    offsets=list(range(start,start+32768,1024))
    blocks=list(range(first,64))
    if (folder/'selection.json').exists():
        m=read(folder/'samples.json')
        assert sorted(m)==plan['scans']
        events=rows(folder/'events.csv')
        keys=set(r['window_id'] for r in events)
        actual=sorted({int(k.split('-b')[1].split('-')[0]) for k in keys})
        assert set(actual)<=set(blocks) and not seen.intersection(keys)
        assert keys=={f'C26-b{b}-f{c}' for b in actual for c in offsets}
        assert len(events)==len({(r['window_id'],r['scan']) for r in events})==6*len(keys)
        assert Counter(r['scan'] for r in events)==Counter({s:len(keys) for s in m})
        assert all((float(r['score'])>LIMIT)==(r['exceeds']=='True') for r in events)
        seen.update(keys)
        for scan,rec in m.items():
            assert set(rec['windows'])==keys
            for b in actual:
                data=np.load(ROOT/name/'c26'/f'{scan}-{b}.npy',allow_pickle=False,mmap_mode='r')
                assert len(data)==32
                for c,z in zip(offsets,data):
                    assert file_digest(z)==rec['windows'][f'C26-b{b}-f{c}']['sha256']
        heads=rows(folder/'leads.csv')
        pairs=read(folder/'pairs.json')
        labels=read(folder/'labels.json')
        centers=[float(r['center_mhz']) for r in events]
        counts=Counter(r['role'] for r in events if r['exceeds']=='True')
        assert counts['ON']==len(heads)
        summary=dict(blocks=actual,offsets=offsets,windows=len(keys),rows=len(events),
                 center_mhz_range=[min(centers),max(centers)],crossings=counts,
                 origin_bandwidth_hz=len(keys)*1024*abs(float(events[0]['df_hz'])),
                 fixed_repeats=[r['candidate_id'] for r in heads if int(r['fixed_ON_above'])],
                 drift_repeats=[r['candidate_id'] for r in heads if int(r['drift_ON_above'])],
                 drift_incomplete=sum(int(r['drift_ON_covered'])<2 for r in heads),
                 reference_lines=sum(int(r['reference_lines'])>=2 for r in heads),
                 pairs=pairs['hits'],pair_tests=pairs['comparisons'],
                 label_rank=labels['rank_of_20'],paired_rank=labels['rank_of_8_paired'],
                 lead=read(folder/'selection.json'))
        summary['adjacent_tests']=read(folder/'adjacent.json')
        summary['edge_tests']=rows(folder/'boundary.csv') if (folder/'boundary.csv').exists() else []
        summary['instrument_check']=read(folder/'instrument.json')
        summary['original_window_gaps_only']=True
        if (folder/'ata-summary.json').exists():
            summary['ata']=read(folder/'ata-summary.json')
        result['coverage'][name]=summary
        blocks=[b for b in blocks if b not in actual]
    if blocks:
        result['next_search']=dict(blocks=blocks,fine_offsets=offsets,scans=plan['scans'],
                 drift_hz_s=plan['drift_hz_s'],source='sources.json',strip=name)
        break
result['total_windows']=len(seen)
sub=result['next_search']['strip']
path=HERE/sub/'coverage.json'
if path.exists():
    result['next_search']['missing_per_scan']=read(path)['incomplete']
    result['next_search']['cache']=str(Path(sub)/'c26')
else:
    result['next_search']['missing_per_scan']={s:blocks for s in plan['scans']}
result['pulse_search']=read(HERE/'pulses.json')
result['comparison']=read(HERE/'comparison.json')
result['pair_test']=read(HERE/'global-pairs.json')
assert result['pair_test']['windows']==len(seen)
if (HERE/'holdout/ata-summary.json').exists():
    result['ata_holdout']=read(HERE/'holdout/ata-summary.json')
write(HERE/'inventory.json',result)
