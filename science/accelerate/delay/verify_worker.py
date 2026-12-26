"""Check the first independent scheduled-worker replay against local peaks."""
import json,sys
from pathlib import Path
w=json.loads(Path(sys.argv[1]).read_text())
ref=json.loads(Path(sys.argv[2]).read_text())
if (w['scan'],w['channel'],w['block'])!=(13,1,1):raise ValueError('wrong block')
pins=json.loads(Path(__file__).with_name('pins.json').read_text())
if w['hashes']!={k.removesuffix('.dat'):pins[k] for k in ('13-0.dat','13-1.dat','14-0.dat','14-1.dat')}:raise ValueError('input')
if len(w['rows'])!=60:raise ValueError('frame count')
errors=[]
for i,row in enumerate(w['rows']):
    r=ref[i]
    if (r['scan'],r['c'],r['i'],row['frame'])!=(13,1,i,i) or r['control_status']!=row['control_status']:
        raise ValueError('metadata')
    for key in ('on_raw','off_raw','on_filtered','off_filtered'):
        v,k,_=row[key]
        a,j=r[key]
        err=abs(abs(v)-a)
        if k!=j or not err<1e-8:raise ValueError('peak mismatch')
        errors.append(err)
print(json.dumps(dict(peaks=len(errors),max_error=max(errors))))
