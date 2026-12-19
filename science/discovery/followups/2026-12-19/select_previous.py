"""Freeze the previous leading fit and strongest long survivor before reading the other telescope."""
from pathlib import Path
import csv,json
base=Path(__file__).parent
with (base.parent/'2026-12-18/leads.csv').open() as fp:
    leads={r['candidate_id']:r for r in csv.DictReader(fp)}
for folder,window in [('previous','C26-b45-f140288'),('second','C26-b63-f151552')]:
    target=base/folder
    target.mkdir(exist_ok=True)
    r=leads['GBT-61027-blc26-0049-'+window]
    assert r['eligible']=='True'
    for k in ('anchor_mhz','duration_s','rate_hz_s','score'):
        r[k]=float(r[k])
    r['eligible']=True
    (target/'selection.json').write_text(json.dumps(r,indent=2)+'\n')
