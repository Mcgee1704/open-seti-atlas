"""Exploratory count contrasts after inspecting the fourth strip, preserving scans."""
import csv
from collections import Counter
from itertools import combinations
from observe import HERE,write
parts=[]
for sub in ['.','fourth']:
    with (HERE/sub/'events.csv').open() as fp:
        parts.append([r for r in csv.DictReader(fp) if r['exceeds']=='True'])
for name,rows in zip(['third','fourth','combined'],parts+[parts[0]+parts[1]]):
    count=Counter(r['scan'] for r in rows)
    real=['0045','0047','0049']
    scans=sorted(count)
    obs=sum(count[s] for s in real)
    allsets=list(combinations(scans,3))
    paired=[t for t in allsets if all(len(set(t)&set(scans[i:i+2]))==1 for i in [0,2,4])]
    rank=lambda sets:sum(sum(count[s] for s in t)>=obs for t in sets)
    stat=dict(per_scan=count,on=obs,off=len(rows)-obs,at_least_as_high_of_20=rank(allsets),
              at_least_as_high_of_8=rank(paired),target_by_duration=Counter(r['duration_rows'] for r in rows if r['role']=='ON'),
              reference_by_duration=Counter(r['duration_rows'] for r in rows if r['role']=='OFF'))
    print(name,stat)
    write(HERE/(name+'-counts.json'),stat)
