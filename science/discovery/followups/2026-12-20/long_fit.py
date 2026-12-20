"""Exploratory long-track selection, separate from the primary ranking."""
from pathlib import Path
import csv,json
p=Path(__file__).parent
rows={r['candidate_id']:r for r in csv.DictReader((p/'leads.csv').open())}
pool=[]
for z in json.loads((p/'secondary-stability.json').read_text()):
    row=rows[z['candidate_id']]
    if z['duration_rows']!=16 or row['eligible']!='True':continue
    if not all(z[s]['free']['rate_hz_s']==float(row['rate_hz_s']) for s in ['whole','first','last']): continue
    pool.append(row)
best=max(pool,key=lambda r:float(r['score']))
for k,v in best.items():
    if k in ['candidate_id','window_id','scan']:continue
    best[k]=v=='True' if k=='eligible' else float(v)
(p/'second').mkdir(exist_ok=True)
(p/'second/selection.json').write_text(json.dumps(best,indent=2)+'\n')
print(len(pool),best['candidate_id'],best['anchor_mhz'])
