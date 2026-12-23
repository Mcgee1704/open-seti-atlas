"""Repeat the four-position receiver test with three other frequency settings."""
from observe import OUT,ROOT,read,write,file_digest,table,survey,ResilientArchive,ProcessPoolExecutor
from search import MID
import numpy as np
import sys
from pathlib import Path
C=(271878,291296,310714,330132)
cache=ROOT/'retune'
def get(url):
    survey.BLOCKS=(14,)
    survey.CENTERS=C
    survey.fetch.ArchiveFile=ResilientArchive
    return survey.get((url,cache,'C26'))
if __name__=='__main__':
    cache.mkdir(exist_ok=True)
    t=read(OUT/'tunings.json')
    old=read(OUT.parent/'2026-12-22/prediction-inputs.json')
    files=t['files']
    assert files[12:18]==read(OUT/'sources.json')
    with ProcessPoolExecutor(4) as pool:
        m=dict(pool.map(get,files[:12]+files[18:]))
    assert len(m)==18
    write(OUT/'retune-inputs.json',m)
    result=[]
    summary={}
    for ix,band in enumerate(['L','S','C','X']):
        for url in files[6*ix:6*ix+6]:
            s=url.split('.rawspec')[0][-4:]
            h=(old if band=='C' else m)[s]
            meta=h['header']
            assert meta['url']==url
            for k in ['shape','chunk','tsamp','foff']:
                assert meta[k]==old['0045']['header'][k]
            assert meta['fch1']==t['representatives'][ix]['first_mhz']
            base=Path(sys.argv[2]) if band=='C' else cache
            cube=np.load(base/f'{s}-14.npy',allow_pickle=False)
            for z,c in zip(cube,C,strict=True):
                key=f'C26-b14-f{c}'
                info=h['windows'][key]
                assert file_digest(z)==info['sha256'] and np.isfinite(z).all() and (z>=0).all()
                p=np.median(np.log(np.maximum(z,1e-30)),axis=0)
                peaks=p[MID+18*np.arange(-20,21)[:,None]+np.arange(-8,9)].max(axis=1)
                result.append(dict(band=band,scan=s,role='OFF' if '_OFF_' in url else 'ON',offset=c,center_mhz=info['frequency_mhz'],rank=int((peaks>=peaks[20]).sum()),contrast_db=float((peaks[20]-np.median(np.delete(peaks,20)))*10/np.log(10))))
        g=[x for x in result if x['band']==band]
        counts={role:[sum(x['role']==role and x['offset']==c and x['rank']<=2 for x in g) for c in C] for role in ['ON','OFF']}
        assert len(g)==24 and sum(x['role']=='ON' for x in g)==12
        summary[band]=dict(top_two=counts,flags=sum(n>=2 for n in counts['OFF']),median_contrast_db=float(np.median([x['contrast_db'] for x in g])))
    assert all(x['rank']==1 for x in result if x['band']=='C')
    table(OUT/'retune.csv',result)
    write(OUT/'retune.json',dict(id='GBT-61027-blc26-COMB-7272',offsets=C,bands=summary))
    print(summary)
