"""One-integration pulse localization on paired, held-out backgrounds."""
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from observe import HERE,OUT, ROOT, CACHE, read, write, table, file_digest, survey
from search import MID, inject, match
from matched import detect_shape

# A pulse in one integration carries no information on the sign of its drift.
def pulse(a):
    y = a.astype(float)
    mu = np.median(y,axis=1,keepdims=True)
    y = (y-mu) / (1.4826*np.median(abs(y-mu),axis=1,keepdims=True))
    y -= np.median(y,axis=0)
    z = np.cumsum(np.pad(y,((0,0),(1,0))),axis=1)
    best = -np.inf
    for width in range(1,6):
        lo = MID-512-width//2
        scores = (z[:,lo+width:lo+width+1024]-z[:,lo:lo+1024])/np.sqrt(width)
        t,k = np.unravel_index(scores.argmax(),scores.shape)
        if scores[t,k]>best:
            best = scores[t,k]
            result = dict(score=float(best),start_row=int(t),duration_rows=1,
                          offset_bin_at_scan_midpoint=float(k+lo+(width-1)/2-MID),rate_hz_s=0.)
    return result

def job(b):
    rows = []
    for s in ('0046','0048','0050'):
        cube = np.load(CACHE/f'{s}-{b}.npy',mmap_mode='r')
        h = man[s]['header']
        dt,df = h['tsamp'],h['foff']*1e6
        for i,c in enumerate(survey.CENTERS):
            k = f'C26-b{b}-f{c}'
            a = cube[i]
            assert file_digest(a)==man[s]['windows'][k]['sha256']
            seed = 261216000+b*32+i
            for amp in ([0,8,16] if s=='0050' else [0]):
                x,truth = inject(a,df,dt,seed,1,amp) if amp else (a,None)
                for method,fit in [('short',detect_shape(x,df,dt,ROOT/'short.so')),('pulse',pulse(x))]:
                    rows.append(dict(scan=s,window=k,seed=seed,amplitude=amp,method=method,
                        score=fit['score'],start_row=fit['start_row'],length=fit['duration_rows'],
                        localized=match(fit,truth,len(a),dt,df)['localizes'] if amp else None))
    return rows

man = read(OUT/"samples.json")
if __name__=='__main__':
    blocks=read(OUT/"coverage.json")["blocks"]
    chosen=[b for b in blocks if b%4==1]
    assert chosen
    with ProcessPoolExecutor(4, mp_context=get_context("spawn")) as pool:
        rows = [r for batch in pool.map(job,chosen) for r in batch]
    stats = {}
    for method in ('short','pulse'):
        subset = [r for r in rows if r['method']==method]
        gate = read(HERE.parent/'2026-12-15/benchmark.json')[method]['threshold']
        for r in subset:
            r['above']=bool(r['score']>gate)
        stats[method]=dict(threshold=float(gate),calibration_today=0,blocks=chosen,controls=len(chosen)*96,
            crossings=sum(r['above'] for r in subset if not r['amplitude']),
            trials_per_level=len(chosen)*32,recovered={str(a):sum(r['above'] and r['localized'] for r in subset if r['amplitude']==a) for a in (8,16)})
    write(OUT/'benchmark.json',stats)
    table(OUT/'benchmark.csv',rows)
    print(stats)
