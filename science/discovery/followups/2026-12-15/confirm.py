"""Reanalyse previously examined ATA spectra with two fixed duration/rate pairs."""
from pathlib import Path
import sys
import numpy as np
from observe import HERE, read, write, table, file_digest
from search import MID
from recurrence import series
from ata import score

cache = Path(sys.argv[1])
prior = HERE.parent / '2026-12-14/next/pair/ata-samples.json'
key, scans = next(iter(read(prior).items()))
f = 7255.237403
rows = []
contrast = []
assert len(scans) == 41
for s, beams in sorted(scans.items()):
    h = beams['0']
    spectra = []
    assert h['src_dej'] != beams['1']['src_dej']
    for i in '01':
        m = beams[i]
        assert all(m[k] == h[k] for k in ('tstart','center_mhz','tsamp','foff','shape'))
        a = np.load(cache / f'{s}-{i}-{key}.npy', allow_pickle=False)
        assert file_digest(a) == m['sha256']
        spectra.append(series(a))
    origin = MID + (f - h['center_mhz']) / h['foff']
    per_scan = []
    for slope, seconds in [(-0.75,36.51),(-0.70,48.68)]:
        n = round(seconds/h['tsamp'])
        values = [score(z,origin,h['tsamp'],h['foff']*1e6,n,slope) for z in spectra]
        # Independently maximize both beams, including the comparison beam.
        on,off = [x.max(axis=(1,2)) for x in values]
        per_scan.append(on-off)
        for j in range(81):
            rows.append(dict(scan=s,offset_bins=(j-40)*12,rate_hz_s=slope,
                 duration_s=n*h['tsamp'],beam0=on[j],beam1=off[j],contrast=on[j]-off[j]))
    contrast.append(np.mean(per_scan,axis=0))
x = np.array(contrast)
stats = {}
for name,y in [('all',x),('first20',x[:20]),('last21',x[20:]),('drop_peak',np.delete(x,x[:,40].argmax(),axis=0))]:
    v = np.median(y,axis=0)
    stats[name] = dict(n=len(y),positive=int((y[:,40]>0).sum()),median=float(v[40]),
        rank=int((v>=v[40]).sum()),reverse_rank=int((v<=v[40]).sum()))
table(HERE/'contrast.csv',rows)
write(HERE/'contrast.json',stats)
print(stats)
