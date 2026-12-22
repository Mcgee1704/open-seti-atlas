"""Audit July 30 ATA tuning metadata without interpreting UVH5 as filterbanks."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import json,re,hashlib
base=Path(__file__).parent
url='https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/2025-07-30-05:06:40/'
def get(link):
    with urlopen(link,timeout=25) as fp:return fp.read()
def subdirs(link,pattern):
    return sorted(set(re.findall('href="('+pattern+')"',get(link).decode())))
scans=subdirs(url,r'uvh5_[0-9_]+JPLH_ATLAS_0001/')
assert len(scans)==9
def scan(name):
    bands=subdirs(url+name,r'Lo[A-D]\.C[0-9]+/')
    assert len(bands)==28
    link=url+name+'LoB.C0544/status_dump.json'
    buf=get(link)
    meta=json.loads(buf)
    assert meta['SOURCE']=='JPLH_ATLAS'
    return dict(scan=name,url=link,sha256=hashlib.sha256(buf).hexdigest(),
                tunings_mhz=meta['LO_FREQS'],bands=bands)
with ThreadPoolExecutor(2) as pool:
    records=list(pool.map(scan,scans))
assert all(r['bands']==records[0]['bands'] and r['tunings_mhz']==records[0]['tunings_mhz'] for r in records)
def band(name):
    link=url+scans[0]+name+'status_dump.json'
    buf=get(link)
    h=json.loads(buf)
    assert h['SOURCE']=='JPLH_ATLAS' and h['LO_FREQS']==records[0]['tunings_mhz']
    return dict(band=name,url=link,sha256=hashlib.sha256(buf).hexdigest(),
        center_mhz=float(h['OBSFREQ']),bandwidth_mhz=float(h['OBSBW']))
with ThreadPoolExecutor(2) as pool:
    bands=list(pool.map(band,records[0]['bands']))
report=dict(session=url,visits=records,first_visit_bands=bands)
(base/'session-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(records[0]['tunings_mhz'],[(b['band'],b['center_mhz']) for b in bands])
