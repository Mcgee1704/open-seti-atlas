"""Read only public tuning metadata for the first 30 July target scan."""
from pathlib import Path
from urllib.request import urlopen
import json, hashlib, re
base="https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-30-05:06:40/uvh5_60886_20397_17444396_JPLH_ATLAS_0001/"
def get(url):
    with urlopen(url, timeout=20) as fp:
        return fp.read()
rows=[]
for name in sorted(set(re.findall(r'href="(Lo[A-D]\.C\d+)/"',get(base).decode()))):
    url=base+name+'/status_dump.json'
    blob=get(url)
    r=json.loads(blob)
    assert r['SRC_NAME']=='JPLH_ATLAS'
    rows.append(dict(url=url,sha256=hashlib.sha256(blob).hexdigest(),center_mhz=r['OBSFREQ'],width_mhz=r['OBSBW']))
    Path(__file__).with_name('tuning.json').write_text(json.dumps(rows,indent=2)+'\n')
