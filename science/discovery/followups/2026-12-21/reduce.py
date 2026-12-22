"""Consume verified batches only. Preserve every event before any ranking."""
import hashlib
import sys
import observe
from observe import OUT,ROOT,read,write,table,recurrence,LIMIT
if '--repeat' in sys.argv:
    observe.manifest=read(OUT/'samples.json')
    recurrence.load=observe.load_scan
    rows=list(recurrence.screen(recurrence.csv_events(OUT/'events.csv'),ROOT,None))
    table(OUT/'recurrence.csv',rows)
else:
    m=read(OUT/'samples.json')
    blocks=read(OUT/'coverage.json')['blocks']
    events=[]
    for b in blocks:
        p=ROOT/f'C26-{b}.json'
        check=read(ROOT/f'batch-{b}.json')
        assert check['block']==b and check['spectra']==192 and check['reference_checks']>=6
        assert hashlib.sha256(p.read_bytes()).hexdigest()==check['sha256']
        records=read(p)
        assert len(records)==192
        for r in records:
            assert r['threshold']==LIMIT and r['exceeds']==(r['score']>LIMIT)
            assert r['center_mhz']==m[r['scan']]['windows'][r['window_id']]['frequency_mhz']
        events.extend(records)
    assert len(events)==len({(r['scan'],r['window_id']) for r in events})==len(blocks)*192
    table(OUT/'events.csv',events)
