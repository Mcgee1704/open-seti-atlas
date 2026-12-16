"""Combine measurements with the dated human-readable assessment in README.md."""
from observe import HERE, read, write
import csv
def rows(p):
    with (HERE/p).open() as fp:
        return list(csv.DictReader(fp))

i=read(HERE/'inventory.json')
q=i['coverage']['.']
v=i['comparison']['followup']
a=read(HERE/'ata-checks.json')
s_file='../2026-12-14/s-check.csv'
s=[dict(candidate_id=r['candidate_id'],scan=r['test_scan'],role=r['role'],score=float(r['score']),
        threshold=float(r['threshold']),exceeds=r['exceeds']=='True',covered=r['in_coverage']=='True')
        for r in rows(s_file) if r['previously_missing']=='True']
assert len(s)==14 and all(r['covered'] and not r['exceeds'] for r in s)
assert v['on']==q['crossings']['ON'] and v['off']==q['crossings']['OFF']
h=read(HERE/'holdout/robustness.json')
parts=read(HERE/'contributions.json')
assert all(parts[t]['n']==q['crossings'][t] for t in parts)
m=i['pair_test']['matches']
lead=q['lead']
old=[r for r in rows('../2026-12-14/next/leads.csv') if r['window_id']=='C26-b20-f48128']
assert len(old)==2
next_checks=[
 dict(ids=[r['candidate_id'] for r in old],reason='two free fits in different pointings, no fixed-shape confirmation',
      next_test='simultaneous observations at two sites on a new date, including local interference logs',
      evidence='../2026-12-14/next/leads.csv'),
 dict(ids=[lead['candidate_id']],reason='highest ranked new target track after reference screening',
      next_test='compare with remaining ATA pairs separately and a different observing epoch',
      evidence='selection.json'),
 dict(ids=[a['holdout']['candidate_id']],reason='rank sensitive to one pair and choice of drift',
      next_test='test fixed profile in different epoch with both beams',evidence='holdout/robustness.json'),
 dict(ids=[a['previous']['candidate_id']],reason='rank 47 of 81 after all 41 pairs',
      next_test='low priority, revisit only with new coverage or better sensitivity',evidence='previous/comparison.json')]
adj=q['adjacent_tests']
gaps=sum(r['truncated']-r['now_complete'] for r in adj.values())-len(q['edge_tests'])
assert gaps>=0
result=dict(schema_version=1,date=i['date'],target=i['target'],origin='unresolved',
    extraterrestrial_origin_confirmed=False,modulation='not established',independent_confirmation=False,
    s_band=dict(completed_date='2026-12-14',completed=len(s),planned=14,source=s_file,measurements=s),
    blc26=dict(new_windows=q['windows'],cumulative_windows=i['total_windows'],crossings=v,
        direction_excess_repeated_in_sign=v['delta']>0,lead=lead,followup_gaps_continuous=gaps,
        new_global_matches=[r for r in m if r['involves_new']],fixed_repeats=q['fixed_repeats'],
        partial_drift_repeats=q['drift_repeats'],adjacent=adj,edge_tests=q['edge_tests'],
        contributions=parts,pulse=i['pulse_search'],coverage='coverage.json',events='events.csv',
        fixed_and_continuous='recurrence.csv',source_hashes='samples.json'),
    ata=dict(verification=a,holdout=h,simultaneous=read(HERE/'holdout/background.json')),
    sensitivity=dict(benchmark=i['benchmark'],paired=read(HERE/'paired.json')),
    priorities=next_checks,next_search=i['next_search'],limitations=[
        'empirical thresholds and correlated trials, no calibrated origin probability',
        'six pointings from one GBT epoch and two ATA beams from one earlier epoch',
        'same received frequency need not correspond to the same emitter',
        'missing coverage is unknown'],method='METHODS.md',assessment='README.md')

# Deduplicate the two hypotheses when a stationary line gives identical predictions.
pairs=read(HERE/'pairs.json')['hits']
assert len(pairs)==7 and all(p['slope_a']==p['slope_b']==0 and p['window_id']=='C26-b20-f132096' for p in pairs)
lines=[r for r in rows('leads.csv') if r['window_id']=='C26-b20-f132096']
assert len(lines)==3 and all(int(r['reference_lines'])==3 for r in lines)
assert len(result['blc26']['new_global_matches'])==14
assert not any(r['across_windows'] for r in result['blc26']['new_global_matches'])
result['blc26']['stationary_lines']=dict(
    ids=[r['candidate_id'] for r in lines],frequencies_mhz=sorted(set(float(r['anchor_mhz']) for r in lines)),
    reference_scans_with_line=3,unique_scan_pairs=7,interpretation='likely interference, emitter unidentified',
    evidence=['pairs.csv','median-lines.csv'],related_to_7255_237403='not established')
result['blc26']['lead_assessment']=dict(status='single unconfirmed event',ata_pilot=a['.'],
    matched_in_another_target=False,matched_in_reference=False,
    independent_observations_needed=True,untested_ata_pairs=41-a['.']['paired_scans'])
result['blc26']['nonzero_drift_crossings']={role:sum(r['role']==role and r['exceeds']=='True' and
    float(r['rate_hz_s'])!=0 for r in rows('events.csv')) for role in ['ON','OFF']}
result['blc26']['comparison_assessment']='previous positive excess did not recur'
result['sensitivity']['assessment']='higher weak-pulse recovery with fewer control crossings, most weak pulses missed'
write(HERE/'interpretation.json',result)
