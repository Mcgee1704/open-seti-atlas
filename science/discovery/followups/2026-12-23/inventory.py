"""Reconcile calibrated GBT events, coverage, controls and resume positions."""
from collections import Counter
import csv
from observe import OUT as d, read, write, LIMIT, plan

def rows(name):
    with (d/name).open() as fp:
        return list(csv.DictReader(fp))

a=read(d/'coverage.json')
blocks=a['blocks']
offsets=a['fine_offsets']
manifest=read(d/'samples.json')
scans=plan['scans']
assert offsets==plan['fine_offsets'] and sorted(manifest)==scans
assert blocks==sorted(set.intersection(*(set(v) for v in a['downloaded_per_scan'].values())))
keys={f'C26-b{b}-f{c}' for b in blocks for c in offsets}
events=rows('events.csv')
assert len(events)==len(keys)*6
assert {(r['scan'],r['window_id']) for r in events}=={(s,k) for k in keys for s in scans}
for s in scans:
    assert set(manifest[s]['windows'])==keys
    assert set(a['incomplete'][s])==set(plan['blocks'])-set(a['downloaded_per_scan'][s])
assert all((float(r['score'])>LIMIT)==(r['exceeds']=='True') for r in events)
prior=read(d.parent/'2026-12-22/inventory.json')
global_pairs=read(d/'global-pairs.json')
assert global_pairs['windows']==prior['total_windows']+len(keys)
assert len(rows('pulses.csv'))==len(events)
assert len(rows('recurrence.csv'))==12*len(rows('leads.csv'))
counts=Counter(r['role'] for r in events if r['exceeds']=='True')
assert counts['ON']==len(rows('leads.csv'))
x=read(d/'comparison.json')['followup']
assert (counts['ON'],counts['OFF'])==(x['on'],x['off'])
lead=read(d/'selection.json')
adj=read(d/'adjacent.json')
freq=[float(r['center_mhz']) for r in events]
repeat=[r for r in rows('leads.csv') if int(r['fixed_ON_above']) or int(r['drift_ON_above'])]
blank=[r for r in events if 7300<=float(r['center_mhz'])<=7307]
result=dict(date=d.name,instrument='GBT blc26',target='3I/ATLAS',observation_date='2025-12-18',
    input_revision='812c741d88ad96f41850a8fcff9d27c55182c02a',threshold=LIMIT,scans=scans,
    drift_hz_s=plan['drift_hz_s'],duration_rows=prior['duration_rows'],sources='sources.json',
    previous_windows=prior['total_windows'],total_windows=global_pairs['windows'],
    coverage={'.':dict(blocks=blocks,offsets=offsets,windows=len(keys),rows=len(events),
        center_mhz_range=[min(freq),max(freq)],origin_bandwidth_hz=len(keys)*1024*abs(float(events[0]['df_hz'])),
        crossings=counts,lead=lead,repeat_ids=[r['candidate_id'] for r in repeat],adjacent_tests=adj,
        instrument_check=read(d/'instrument.json'),inputs='samples.json',missing='coverage.json',
        ata_mask_context=dict(source='https://arxiv.org/pdf/2512.18142',table=4,range_mhz=[7300,7307],
            window_centers=len(blank)//6,exceeding_rows=sum(r['exceeds']=='True' for r in blank),
            applied=False))},global_comparison='global-pairs.json',antenna_check='ata-checks.json',
    historical_seti_at_home=dict(url='https://setiathome.berkeley.edu/nebula/',status='Nebula is offline',ingested=0))
remain=sorted(set(plan['blocks'])-set(blocks))
result['next_search']=dict(blocks=remain or list(range(64)),fine_offsets=offsets if remain else list(range(296960,329728,1024)),
    scans=scans,drift_hz_s=plan['drift_hz_s'],source='sources.json',strip='ninth' if remain else "tenth",
    missing_per_scan=a['incomplete'] if remain else {s:list(range(64)) for s in scans},
    unscored_cache={s:sorted(set(a['downloaded_per_scan'][s])-set(blocks)) for s in scans})
write(d/'inventory.json',result)
result['next_search']['prior_diagnostics']={'block_14_offsets':[271878,291296,310714,330132],'block_47_offset':264192,'scan_for_block_47':'0045','status':'Targeted checks only. Flag overlapping future slices as previously inspected. No primary exclusions.'}
write(d/'inventory.json',result)
result['previous_inspection']='overlap.json'
result['recorder_controls']='retune.json'
result['archive_tunings']='tunings.json'
result['earlier_timing_test']='timing.json'
write(d/'inventory.json',result)
