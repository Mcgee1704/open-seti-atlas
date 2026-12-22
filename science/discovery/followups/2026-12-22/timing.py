"""Post-selection diagnostic for shared start rows at the strongest ATA positions."""
import csv,json
from collections import Counter
from pathlib import Path
d=Path(__file__).parent
results={}
for f in ['previous','second']:
    with (d/f/'ata-events.csv').open() as fp: rows=list(csv.DictReader(fp))
    for beam in ('0','1'):
        best={}
        for r in rows:
            if r['target_beam']!=beam:continue
            k=r['scan'],int(r['anchor_offset_bins'])
            if k not in best or float(r['margin'])>float(best[k]['margin']):best[k]=r
        scans=sorted({s for s,_ in best})
        assert len(best)==35*81
        top=Counter()
        for s in scans:
            peaks=sorted((r for (q,_),r in best.items() if q==s),key=lambda r:-float(r['margin']))
            assert float(peaks[3]['margin'])>float(peaks[4]['margin'])
            for r in peaks[:4]:top[int(r['anchor_offset_bins']),int(r['start_row']),int(r['duration_rows'])]+=1
        shared={k for (k,i,j),n in top.items() if n>=2}
        repeat={k for k in range(-480,481,12) if sum(n for (x,i,j),n in top.items() if x==k)>=2}
        results[f+'_'+beam]=dict(positions=81,positions_with_two_or_more=len(repeat),shared_start_and_length=len(shared),anchor_repeats=[dict(start_row=i,length=j,count=n) for (k,i,j),n in top.items() if k==0 and n>=2])
(d/'timing.json').write_text(json.dumps(results,indent=2)+'\n')
print(results)
