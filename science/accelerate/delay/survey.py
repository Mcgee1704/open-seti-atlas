"""One bounded pair per call. Private local diagnostics only."""
import os,time,json,sys,hashlib,shutil,subprocess
from pathlib import Path
import numpy as np
from paired import reference_check,predictor,residual
from archive import fetch
HERE=Path(__file__).resolve().parent
def score(x):
    out=subprocess.check_output([HERE/'edge','8192','fast'],input=x.tobytes(),stderr=subprocess.DEVNULL,timeout=8)
    a=np.frombuffer(out,dtype='<f8').reshape(2,4096)
    if not np.isfinite(a).all():raise ValueError('invalid score')
    return a
def analyze(A,B,guard):
    rows=[]
    for i in range(60):
        start=time.monotonic()
        idle=guard()
        sl=slice(8208*i,8208*(i+1))
        x,y=A[sl],B[sl]
        b=predictor(y)
        row=dict(frame=i,**reference_check(x,y))
        for tag,v in [('on',x),('off',y)]:
            for name,data in [('raw',v[16:]),('filtered',residual(v,b))]:
                a=score(data)
                j,k=np.unravel_index(abs(a).argmax(),a.shape)
                row[tag+'_'+name]=[float(a[j,k]),int(k+1),int(j)]
        rows.append(row)
        if not idle:time.sleep(2*(time.monotonic()-start))
    return rows
class Pause(Exception):pass
def check_resources():
    import probe
    info=probe.stats()
    if (info['available']<460 or info['temp']>=65 or info['load']>=1.7 or info['memory']>=2
        or info['io']>=8 or not any(p.read_text().strip()=='1' for p in Path('/sys/class/power_supply').glob('*/online'))
        or probe.health()>200):raise Pause('resource guard')
    return info['load']<.85 and info['cpu']<15 and info['available']>550 and info['io']<1
def guard():
    for _ in range(15):
        try:return check_resources()
        except Pause:time.sleep(5)
    raise Pause("resource guard")

def run(root):
    guard()
    if not os.path.ismount(root.parent) or shutil.disk_usage(root).free<3*1024**3:raise Pause('storage')
    for ch in range(1,64):
        for block in range(1,128):
            for scan in (13,15):
                dest=root/f'{scan}-{ch:02}-{block:03}.json'
                if dest.exists():continue
                frames=[]
                hashes={}
                for s in (scan,scan+1):
                    for c in (0,ch):
                        data=fetch((s,c),block,guard)
                        hashes[f'{s}-{c}']=hashlib.sha256(data).hexdigest()
                    frames.append(np.frombuffer(data,dtype=np.int8).reshape(-1,4))
                results=analyze(*frames,guard)
                obj=dict(schema=1,scan=scan,channel=ch,block=block,hashes=hashes,rows=results,
                         scope='exploratory',checked_at=int(time.time()))
                temp=dest.with_suffix('.tmp')
                temp.write_text(json.dumps(obj,allow_nan=False))
                temp.replace(dest)
                print(dest.name,len(results))
                return
    print('Coverage complete')
if __name__=='__main__':
    try:run(Path(sys.argv[1]))
    except Pause as e:print('Deferred',e)
