"""Check both previously selected frequencies in the first listed target scan per date."""
import re, json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
root='https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/'
out=Path(__file__).parent
def get(u):
    with urlopen(u,timeout=22) as fp:
        return fp.read()
def check(u):
    for attempt in range(3):
        try:
            blob=get(u)
            x=json.loads(blob)
            assert x['SRC_NAME']=='JPLH_ATLAS'
            f,b=float(x['OBSFREQ']),abs(float(x['OBSBW']))
            return dict(url=u,center_mhz=f,width_mhz=b,sha256=hashlib.sha256(blob).hexdigest(),
                inside=[v for v in [7164.2360095,7255.237403] if abs(v-f)<b/2])
        except OSError:
            if attempt==2:return dict(url=u,status='unavailable')
rows=[]
with ThreadPoolExecutor(4) as pool:
    for t in ['03-05:10:38','05-04:50:14','09-05:20:16','10-05:16:28']:
        base=root+'2025-07-'+t+'/'
        scan=sorted(re.findall(r'href="(fil_[^/]+JPLH_ATLAS_0001/)"',get(base).decode()))[0]
        names=sorted(set(re.findall(r'href="(Lo[A-D]\.C\d+/)"',get(base+scan).decode())))
        assert names
        result=list(pool.map(check,[base+scan+n+'status_dump.json' for n in names]))
        rows.extend(result)
        print(t,len(result),[r['url'] for r in result if r.get('inside')],flush=True)
        (out/'tuning.json').write_text(json.dumps(rows,indent=2)+'\n')
