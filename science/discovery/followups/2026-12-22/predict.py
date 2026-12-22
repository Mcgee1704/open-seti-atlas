"""Test lower-frequency predictions on four independent frequency slices in each scan."""
import numpy as np
from observe import OUT,ROOT,read,write,file_digest,table,survey,ResilientArchive,ProcessPoolExecutor
from search import MID
cache=ROOT/'prediction'
def acquire(url):
    survey.BLOCKS=(14,)
    survey.CENTERS=(271878,291296,310714,330132)
    survey.fetch.ArchiveFile=ResilientArchive
    return survey.get((url,cache,'C26'))
if __name__=='__main__':
    cache.mkdir(exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        m=dict(pool.map(acquire,read(OUT/'sources.json')))
    q=read(OUT/'spacing.json')
    result=[]
    assert sorted(m)==sorted(read(ROOT/'headers.json'))
    for scan,h in sorted(m.items()):
        assert h['header']==read(ROOT/'headers.json')[scan]
        cube=np.load(cache/f'{scan}-14.npy',allow_pickle=False)
        for z,n,c in zip(cube,range(-2,-6,-1),(271878,291296,310714,330132),strict=True):
            f=q['refined_anchor_mhz']+n*q['refined_spacing_hz']/1e6
            key=f'C26-b14-f{c}'
            meta=h['windows'][key]
            assert file_digest(z)==meta['sha256'] and abs(meta['frequency_mhz']-f)<1e-8
            p=np.median(np.log(np.maximum(z,1e-30)),axis=0)
            a=p[MID+18*np.arange(-20,21)[:,None]+np.arange(-8,9)]
            result.append(dict(step=n,predicted_mhz=f,window=key,scan=scan,role='ON' if int(scan)%2 else 'OFF',rank=int((a.max(axis=1)>=a[20].max()).sum()),peak_offset_hz=float((a[20].argmax()-8)*h['header']['foff']*1e6)))
    write(OUT/'prediction-inputs.json',m)
    table(OUT/'prediction.csv',result)
    print([sum(r['role']=='OFF' and r['rank']<=2 for r in result if r['step']==n) for n in range(-2,-6,-1)])
