"""Exploratory audit of one-sided crossings in identical windows, separate from the primary catalogue."""
from observe import OUT,table,write,LIMIT
from collections import defaultdict,Counter
from itertools import combinations
import csv
groups=defaultdict(list)
for path in sorted(OUT.parent.rglob('events.csv')):
    day=path.relative_to(OUT.parent).parts[0]
    if day>OUT.name or day<'2026-12-14':continue
    with path.open() as fp:
        for e in csv.DictReader(fp):
            if not e.get('window_id','').startswith('C26-'):continue
            n=49
            t=int(e['start_row'])+int(e['duration_rows'])/2
            rate=float(e['rate_hz_s'])
            df=float(e['df_hz'])
            offset=float(e['offset_bin_at_scan_midpoint'])*df+rate*(t-n/2)*float(e['dt_s'])
            groups[e['window_id']].append(dict(scan=e['scan'],role=e['role'],center=float(e['center_mhz']),hz=offset,
                score=float(e['score']),slope=rate,rows=int(e['duration_rows']),start=int(e['start_row']),day=day))
assert len(groups)==12288
records=[]
denom=Counter()
for key,visits in sorted(groups.items()):
    assert len(visits)==len({v['scan'] for v in visits})==6
    for a,b in combinations(visits,2):
        a,b=sorted([a,b],key=lambda v:-v['score'])
        role=a['role']+'-'+b['role']
        if not (a['score']>LIMIT>=b['score']):continue
        denom[role]+=1
        separation=abs(a['hz']-b['hz'])
        if separation>2.7939677238464355 or abs(a['slope']-b['slope'])>.1000000001:continue
        assert a['center']==b['center']
        records.append(dict(window_id=key,section=a['day'],roles=role,scan_high=a['scan'],scan_low=b['scan'],
            high_mhz=a['center']+a['hz']/1e6,low_mhz=b['center']+b['hz']/1e6,separation_hz=separation,
            slope_high=a['slope'],slope_low=b['slope'],start_high=a['start'],start_low=b['start'],
            rows_high=a['rows'],rows_low=b['rows'],score_high=a['score'],score_low=b['score']))
records.sort(key=lambda r:-r['score_low'])
table(OUT/'near-repeats.csv',records)
stats=dict(windows=len(groups),pairs=15*len(groups),one_crossing_by_role=denom,within_tolerance=Counter(x['roles'] for x in records))
write(OUT/'near-repeats.json',stats)
print(stats)
