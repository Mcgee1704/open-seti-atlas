"""Read one representative header per archived six-visit tuning."""
from observe import OUT,ResilientArchive,write
from concurrent.futures import ThreadPoolExecutor
import h5py,re
from urllib.request import urlopen
index='https://bldata.berkeley.edu/ATLAS/GB_ATLAS/'
def header(url):
    with ResilientArchive(url) as arc,h5py.File(arc) as fp:
        d=fp['data']
        start=float(d.attrs['fch1'])
        step=float(d.attrs['foff'])
        return dict(url=url,first_mhz=start,last_mhz=start+step*(d.shape[-1]-1),step_mhz=step,shape=list(d.shape),tstart=float(d.attrs['tstart']),**arc.source)
if __name__=='__main__':
    with urlopen(index,timeout=25) as fp:names=sorted(set(re.findall(r'href="(blc26_guppi_61027_\d+_DIAG_3I_ATLAS_(?:OFF_)?\d+.rawspec\.0000\.h5)"',fp.read().decode())))
    assert len(names)==24
    with ThreadPoolExecutor(4) as pool:
        a=list(pool.map(header,[index+n for n in names[::6]]))
    write(OUT/'tunings.json',dict(index=index,files=[index+n for n in names],representatives=a))
    print([(h['first_mhz'],h['last_mhz']) for h in a])
