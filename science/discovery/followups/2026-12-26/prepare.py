"""Verify the frozen observation headers and build complete six-scan groups."""
import sys
import h5py
import numpy as np
from observe import OUT,ROOT,CACHE,read,write,file_digest,survey,ResilientArchive

meta=read(OUT.parent/'2026-12-23/samples.json')
if '--headers' in sys.argv:
    for s,m in meta.items():
        h=m['header']
        with ResilientArchive(h['url']) as arc,h5py.File(arc) as fp:
            x=fp['data']
            assert list(x.shape)==h['shape'] and list(x.chunks)==h['chunk']
            assert all(h[k]==v for k,v in arc.source.items())
            assert all(float(x.attrs[k])==h[k] for k in ('tsamp','tstart','foff','fch1'))
        print(s,'verified',flush=True)
    write(ROOT/'headers.json',{s:m['header'] for s,m in meta.items()})
else:
    assert read(ROOT/'headers.json')=={s:m['header'] for s,m in meta.items()}
    offsets=survey.CENTERS
    available={s:[b for b in survey.BLOCKS if (CACHE/f'{s}-{b}.npy').is_file()] for s in meta}
    blocks=[b for b in survey.BLOCKS if all(b in v for v in available.values())]
    if '--replay' in sys.argv:
        blocks=read(OUT/'coverage.json')['blocks']
    assert blocks
    for s,m in meta.items():
        h=m['header']
        m['windows']={}
        for b in blocks:
            x=np.load(CACHE/f'{s}-{b}.npy',mmap_mode='r')
            assert x.shape==(len(offsets),49,1801) and x.dtype==np.dtype('<f4')
            assert np.isfinite(x).all() and np.array_equal(x[:-1,:,1024:],x[1:,:,:777])
            for c,z in zip(offsets,x,strict=True):
                m['windows'][f'C26-b{b}-f{c}']=dict(sha256=file_digest(z),
                    frequency_mhz=h['fch1']+(b*h['chunk'][-1]+c)*h['foff'])
    if '--replay' in sys.argv:
        assert meta==read(OUT/'samples.json')
    else:
        write(OUT/'samples.json',meta)
        write(OUT/'coverage.json',dict(blocks=blocks,fine_offsets=offsets,downloaded_per_scan=available,
            incomplete={s:[b for b in survey.BLOCKS if b not in v] for s,v in available.items()}))
    print('complete',blocks)
