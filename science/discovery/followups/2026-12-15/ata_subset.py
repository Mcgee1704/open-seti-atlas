"""Use only fully retrieved beam pairs and record every missing beam."""
from observe import OUT,ROOT,read,write,table,HERE
from ata_low import capture,analyze
from ata_holdout import aggregate
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import sys
if __name__=='__main__':
    lead=read(OUT/'selection.json')
    key=lead['candidate_id']
    f=lead['anchor_mhz']
    band=928+192*int((f-7335.75)//96)
    day='2025-07-08-04:52:40'
    cache=ROOT/'ata'
    cache.mkdir(exist_ok=True)
    scans=sorted(next(iter(read(HERE.parent/'2026-12-14/next/pair/ata-samples.json').values())))
    if '--replay' in sys.argv:
        chosen=read(OUT/'ata-coverage.json')['used']
    else:
        missing={s:[i for i in [0,1] if not all((cache/f'{s}-{i}-{key}.{ext}').exists() for ext in ['npy','json'])] for s in scans}
        chosen=[s for s in scans if not missing[s]]
        write(OUT/'ata-coverage.json',dict(used=chosen,missing_beams={s:v for s,v in missing.items() if v},
               origin='https://bldata.berkeley.edu/ATLAS/ATA_ATLAS/'+day+'/',subband=f'LoB.C{band:04d}'))
    assert chosen
    jobs=[(day,s,i,key,f,f'LoB.C{band:04d}',cache) for s in chosen for i in [0,1]]
    data={}
    with ProcessPoolExecutor(4,mp_context=get_context('spawn')) as pool:
        for k,s,i,h in pool.map(capture,jobs):
            data.setdefault(s,{})[str(i)]=h
    spectra={key:data}
    if '--replay' in sys.argv:
        assert spectra==read(OUT/'ata-samples.json')
    write(OUT/'ata-samples.json',spectra)
    rows=analyze(spectra,{key:(f,lead['rate_hz_s'],lead['duration_s'])},cache)
    summary,byscan=aggregate(rows)
    table(OUT/'ata-events.csv',rows)
    table(OUT/'ata-scans.csv',byscan)
    write(OUT/'ata-summary.json',summary)
