"""Measure line prominence and check the same received frequencies at a second telescope."""
from observe import OUT,ROOT,read,write,file_digest,table,ProcessPoolExecutor
from ata_low import capture
from search import MID
import numpy as np
import csv
cache=ROOT/'comb'
if __name__=='__main__':
    cache.mkdir(exist_ok=True)
    fixed=read(OUT/'prediction-inputs.json')
    visits=sorted(next(iter(read(OUT/'ata-samples.json').values())))
    assert len(visits)==6
    frequencies={k:m['frequency_mhz'] for k,m in fixed['0045']['windows'].items()}
    assert len(frequencies)==4
    tasks=[('2025-07-08-04:52:40',s,i,k,f,'LoB.C0736',cache) for k,f in frequencies.items() for s in visits for i in [0,1]]
    data={}
    with ProcessPoolExecutor(4) as pool:
        for k,s,i,h in pool.map(capture,tasks):
            data.setdefault(k,{}).setdefault(s,{})[str(i)]=h
    rows=[]
    def record(z,h,site,s,role,key,center):
        assert file_digest(z)==h['sha256'] and np.isfinite(z).all() and (z>=0).all()
        spectrum=np.median(np.log(np.maximum(z,1e-30)),axis=0)
        v=spectrum[MID+18*np.arange(-20,21)[:,None]+np.arange(-8,9)]
        peaks=v.max(axis=1)
        rows.append(dict(site=site,scan=s,role=role,window=key,frequency_mhz=frequencies[key],
            rank=int((peaks>=peaks[20]).sum()),contrast_db=float((peaks[20]-np.median(np.delete(peaks,20)))*10/np.log(10)),center_error_hz=(center-frequencies[key])*1e6))
    for s,h in sorted(fixed.items()):
        z=np.load(ROOT/'prediction'/f'{s}-14.npy',allow_pickle=False)
        for key,x in zip(sorted(frequencies),z,strict=True):
            record(x,h['windows'][key],'GBT',s,'target' if int(s)%2 else 'reference',key,frequencies[key])
    for key,scans in data.items():
        assert sorted(scans)==visits
        for s,b in scans.items():
            assert b['0']['tstart']==b['1']['tstart'] and b['0']['src_dej']!=b['1']['src_dej']
            for i,h in b.items():
                assert abs(h['center_mhz']-frequencies[key])<=abs(h['foff'])/2
                z=np.load(cache/f'{s}-{i}-{key}.npy',allow_pickle=False)
                record(z,h,'ATA',s,'target' if i=='0' else 'reference',key,h['center_mhz'])
    assert len(rows)==72
    table(OUT/'comb-control.csv',rows)
    write(OUT/'comb-inputs.json',data)
    for site in ('GBT','ATA'):
        for role in ('target','reference'):
            a=[r for r in rows if r['site']==site and r['role']==role]
            print(site,role,len(a),sum(r['rank']<=2 for r in a),np.median([r['contrast_db'] for r in a]))
