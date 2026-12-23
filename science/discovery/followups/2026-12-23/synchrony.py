"""Exploratory time dependence of the four lines in the December 22 archive slices."""
import csv
from itertools import combinations
from pathlib import Path
import numpy as np
from observe import OUT, read, write, file_digest, table
from search import MID
import sys

prior = Path(sys.argv[2])
inputs = read(OUT.parent / '2026-12-22/prediction-inputs.json')
original = set(inputs)
inputs.update(read(OUT / 'retune-inputs.json'))
assert len(inputs) == 24
rows, measures = [], []
with (OUT / 'pulses.csv').open() as fp:
    pulses = {(r['scan'], r['window_id']): r for r in csv.DictReader(fp)}
for scan, meta in sorted(inputs.items()):
    folder = prior / 'prediction' if scan in original else Path(sys.argv[1]) / 'retune'
    x = np.load(folder / f'{scan}-14.npy', allow_pickle=False)
    assert x.shape == (4, 49, 1801)
    for z, k in zip(x, sorted(meta['windows']), strict=True):
        assert file_digest(z) == meta['windows'][k]['sha256']
    # Summed power within two bins of each prediction. Remove a per-row local floor.
    bins = MID + 18*np.arange(-20,21)[:,None] + np.arange(-2,3)
    power = 10*np.log10(x.astype(float)[:,:,bins].mean(axis=-1))
    assert np.isfinite(power).all()
    excess = power - np.median(power, axis=2, keepdims=True)
    for i, t in enumerate(excess[:,:,20].T):
        rows.append(dict(scan=scan, row=i, seconds=(i+.5)*meta['header']['tsamp'],
                         **{f'line{j+1}_db':v for j,v in enumerate(t)}))
    rho = np.array([np.corrcoef(excess[:,:,j])[np.triu_indices(4,1)] for j in range(41)])
    assert np.isfinite(rho).all()
    scores = np.median(rho, axis=1)
    peaks = [int(pulses[scan, f'C26-b14-f{f}']['row']) for f in (272384,290816)] if scan in original else []
    band = 'LSCX'[(int(scan)-13)//16]
    role = 'OFF' if '_OFF_' in meta['header']['url'] else 'ON'
    trimmed = []
    for j in range(41):
        values = excess[:,:,j]
        keep = np.argsort(values.mean(axis=0))[:-3]
        trimmed.append(float(np.median(np.corrcoef(values[:,keep])[np.triu_indices(4,1)])))
    measures.append(dict(scan=scan,band=band,role=role,peak_rows=peaks,
                         trimmed=trimmed[20],trimmed_rank=int((np.array(trimmed)>=trimmed[20]).sum()),
                         pair_correlations=rho[20].tolist(), median=float(scores[20]),
                         rank=int((scores>=scores[20]).sum()), controls=np.delete(scores,20).tolist()))
table(OUT/'synchrony.csv', rows)
controls = [m for m in measures if m['scan'] not in original]
write(OUT/'synchrony-controls.json', dict(scans=controls))
measures = [m for m in measures if m['scan'] in original]
write(OUT/'synchrony.json',dict(pair_order=list(combinations(range(1,5),2)), scans=measures))
for m in controls:
    print(m['scan'], m['peak_rows'], round(m['median'],3), m['rank'], round(m['trimmed'],3),m['trimmed_rank'])
