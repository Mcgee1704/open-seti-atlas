"""Exploratory time-order control. Keep simultaneous beam rows together."""
import sys
paired_rows="--pairs" in sys.argv
mode="pairs" if paired_rows else "time"
import csv
import numpy as np
from observe import OUT,ROOT,read,write,file_digest,table
from recurrence import series
from search import MID
base=OUT/'previous'
lead=read(base/'selection.json')
cid=lead['candidate_id']
scans=read(base/'ata-samples.json')[cid]
assert sorted(scans)==read(OUT.parent/'2026-12-19/pilot-control.json')['held_out_scans']
rng=np.random.default_rng(20261220)
n=255
# Project each row once at each relative time in the original ATA kernel.
def project(z,origin,dt,df,dur,rate):
    anchor=origin+np.arange(-480,481,12)[:,None,None]+np.arange(-2,3)[None,:,None]
    x=anchor+rate*(np.arange(dur)-(dur-1)/2)*dt/df
    bins=np.rint(x).astype(int)[...,None]+np.arange(-7,8)
    sub=(np.arange(9)+.5)/9-.5
    weights=np.mean(np.sinc((bins-x[...,None])[...,None]-rate*dt/df*sub)**2,axis=-1)
    weights/=np.linalg.norm(weights,axis=-1,keepdims=True)
    return (z[:, :, bins]*weights).sum(axis=-1)
def evaluate(name):
    beams=scans[name]
    h=beams['0']
    arrays=[]
    for i in '01':
        z=np.load(ROOT/'ata'/f'{name}-{i}-{cid}.npy',allow_pickle=False)
        assert file_digest(z)==beams[i]['sha256']
        arrays.append(series(z))
    z=np.stack(arrays)
    groups=[np.arange(j,min(j+2,z.shape[1])) for j in range(0,z.shape[1],2)]
    def shuffled():
        if paired_rows:return np.concatenate([groups[j] for j in rng.permutation(len(groups))])
        return rng.permutation(z.shape[1])
    order=np.stack([np.arange(z.shape[1])]+[shuffled() for _ in range(n)])
    best=np.full((2,n+1,81),-np.inf)
    for dur in [2,3]:
        a=project(z,MID+(lead['anchor_mhz']-h['center_mhz'])*1e6/(h['foff']*1e6),h['tsamp'],h['foff']*1e6,dur,lead['rate_hz_s'])
        for lo in range(0,n+1,16):
            indices=order[lo:lo+16]
            length=z.shape[1]-dur+1
            v=sum(a[...,j][:,indices[:,j:j+length]] for j in range(dur))/np.sqrt(dur)
            diff=(v-np.maximum(0,v[::-1])).max(axis=(2,4))
            best[:,lo:lo+16]=np.maximum(best[:,lo:lo+16],diff)
    return best
names=sorted(scans)
all_scores=np.stack([evaluate(s) for s in names],axis=2)
expected=np.full((2,len(names),81),-np.inf)
with (base/'ata-events.csv').open() as fp:
    for row in csv.DictReader(fp):
        idx=int(row['target_beam']),names.index(row['scan']),40+int(row['anchor_offset_bins'])//12
        expected[idx]=max(expected[idx],float(row['margin']))
error=float(np.max(abs(expected-all_scores[:,0])))
assert error<1e-8,error
x,y=np.median(all_scores,axis=2)
dif=x-y
obs=dif[0,40]
assert abs(obs-read(OUT/'median-check.json')['held_out']['difference'])<1e-8
table(OUT/f'{mode}-control.csv',[dict(order=i,anchor_difference=float(v[40]),maximum_difference=float(v.max()),rank=int((v>=v[40]).sum())) for i,v in enumerate(dif)])
record=dict(mode=mode,exploratory=True,permutations=n,seed=20261220,max_error=error,original=float(obs),
    shuffled_anchor_quantiles=np.quantile(dif[1:,40],[.025,.5,.975]).tolist(),
    fixed_at_least=int((dif[1:,40]>=obs).sum()),any_position_at_least=int((dif[1:].max(axis=1)>=obs).sum()))
write(OUT/f'{mode}-control.json',record)
print(record)
