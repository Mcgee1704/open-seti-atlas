"""Exploratory repeat test in the presence of the four-line interference pattern."""
import csv
from observe import OUT, read, write
from exchange import allocations

scans = sorted(read(OUT / 'samples.json'))
anchors = []
with (OUT / 'anchor-scores.csv').open() as fp:
    for row in csv.DictReader(fp):
        for key in ['source_score', 'anchor_mhz', 'rate_hz_s']:
            row[key] = float(row[key])
        row['duration_rows'] = int(row['duration_rows'])
        row['test_scores'] = {s:float(row.pop(s)) for s in scans}
        anchors.append(row)
assert allocations(anchors) == read(OUT / 'labels.json')
tests = {}
for key, group in [
    ('outside_block14', [a for a in anchors if not a['window_id'].startswith('C26-b14-')]),
    ('absolute_drift_over_0.10', [a for a in anchors if abs(a['rate_hz_s']) > .1]),
]:
    q = allocations(group)
    tests[key] = dict(anchors=len(group), **q)
    print(key, len(group), q['rank_of_20'], q['rank_of_8_paired'], q['observed'])
write(OUT / 'contrast.json', tests)
