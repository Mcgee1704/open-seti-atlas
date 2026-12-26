from pathlib import Path
import urllib.request,hashlib,sys,json
from concurrent.futures import ThreadPoolExecutor

scans={13:(17226,'69438761'),14:(17543,'6943889e'),15:(17861,'694389dc'),16:(18179,'69438b1a')}
H=7168
B=134217728+H
C=2097152
def fetch(item,block=1,guard=None):
    s,c=item
    sec,tag=scans[s]
    url=f'https://bldata.berkeley.edu/ATLAS/GB_ATLAS_raw/blc23_guppi_61027_{sec}_DIAG_3I_ATLAS_{s:04}.0000.raw'
    etag='"'+tag+'-4000e0000"'
    start,n=(B*block,H) if not c else (B*block+H+c*C,C)
    end=start+n-1
    req=urllib.request.Request(url,headers={'Range':f'bytes={start}-{end}','If-Match':etag,'Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=25) as r:
        if (r.status!=206 or r.geturl()!=url or r.headers['ETag']!=etag or
            r.headers['Content-Range']!=f'bytes {start}-{end}/17180786688'):raise ValueError('version mismatch')
        if guard:
            import time
            buf=bytearray()
            while len(buf)<n:
                guard()
                chunk=r.read(min(n-len(buf),65536))
                if not chunk:raise ValueError("short read")
                buf.extend(chunk)
                time.sleep(.25)
            data=bytes(buf)
        else:
            data=r.read(n+1)
    if len(data)!=n:raise ValueError('short read')
    if not c:
        cards={}
        for i in range(0,H,80):
            line=data[i:i+80].decode('ascii')
            if line.strip()=='END':break
            key,_,val=line.partition('=')
            cards[key.strip()]=val.strip().strip("'").strip()
        for k,v in dict(SCAN=s,STT_SMJD=sec,STT_IMJD=61027,PKTIDX=16384*block,NPKT=16384,NDROP=0,DROPBLK=0,
                        OBSNCHAN=64,NPOL=4,NBITS=8,BLOCSIZE=B-H,OVERLAP=0,OBSFREQ=1595.21484375,CHAN_BW=-2.9296875).items():
            if float(cards[k])!=v:raise ValueError((s,k,cards[k]))
        if cards['FD_POLN']!='LIN' or cards['TELESCOP']!='GBT' or abs(1/float(cards['TBIN'])-2929687.5)>1e-5:raise ValueError('format')
        print(s,cards['RA'],cards['DEC'])
    if guard:return data
    name=f'{s}-{c}.dat'
    (root/name).write_bytes(data)
    return name,hashlib.sha256(data).hexdigest()
if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        records=dict(pool.map(fetch,[(s,c) for s in scans for c in range(3)]))
    (root/'hashes.json').write_text(json.dumps(records,indent=2))
