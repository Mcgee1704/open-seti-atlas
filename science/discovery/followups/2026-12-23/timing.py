"""Refit all allowed ATA intervals while masking one scan-relative interval."""
from observe import OUT,read,write,file_digest,table
from recurrence import series
from search import MID
from ata import score
from itertools import product
from pathlib import Path
import numpy as np
import sys
prior=OUT.parent/'2026-12-22'
p=prior/'second'
lead=read(p/'selection.json')
ident=lead['candidate_id']
m=read(p/'ata-samples.json')[ident]
scans=sorted(m)
assert scans==read(prior/'pilot-control.json')['held_out_scans']
cache=Path(sys.argv[2])
cube=[]
for scan in scans:
    h=m[scan]['0']
    assert h['tstart']==m[scan]['1']['tstart'] and h['src_dej']!=m[scan]['1']['src_dej']
    df=h['foff']*1e6
    origin=MID+(lead['anchor_mhz']-h['center_mhz'])*1e6/df
    z=[]
    for i in '01':
        a=np.load(cache/f'{scan}-{i}-{ident}.npy',allow_pickle=False)
        assert file_digest(a)==m[scan][i]['sha256']
        z.append(series(a))
    by_duration=[]
    for duration in [4,5]:
        vals=np.stack([score(x,origin,h['tsamp'],df,duration,lead['rate_hz_s']) for x in z])
        contrast=vals-np.maximum(vals[::-1],0)
        by_duration.append(contrast.max(axis=2))
    cube.append(by_duration)
four,five=[np.stack([v[i] for v in cube]) for i in range(2)]
signs=np.array(list(product([-1,1],repeat=7)))
def compare(label,mask4,mask5):
    val=np.maximum(four[:,:,:,mask4].max(axis=3),five[:,:,:,mask5].max(axis=3))
    top=(val>=np.sort(val,axis=2)[:,:,-4,None]).astype(int)
    assert np.all(top.sum(axis=2)==4)
    diff=top[:,0]-top[:,1]
    draws=signs@diff.reshape(7,5,81).sum(axis=1)
    target,reverse=top[:,:,40].sum(axis=0)
    return dict(mask=label,target=int(target),reversed=int(reverse),difference=int(target-reverse),
                rank=int((draws[-1]>=target-reverse).sum()),swaps=int((draws[:,40]>=target-reverse).sum()),
                target_visits=','.join(np.array(scans)[top[:,0,40]>0]))
a,b=np.arange(four.shape[-1]),np.arange(five.shape[-1])
rows=[compare('baseline',a>=0,b>=0)]
old=read(prior/'exchange.json')['checks']['second']
assert [rows[0][k] for k in ['target','reversed','rank','swaps']]==[*old['top_counts'],old['rank_of_81'],old['fixed']]
rows.extend(compare('omit_start_'+str(j),a>=0,b!=j) for j in b)
rows.append(compare('omit_all_overlap_9_to_13',(a+4<=9)|(a>=14),(b+5<=9)|(b>=14)))
table(OUT/'timing.csv',rows)
v=dict(candidate_id=ident,baseline=rows[0],exact=rows[10],all_overlap=rows[-1],other_start_masks=len(b)-1,
       other_masks_with_no_larger_difference=sum(r['difference']<=rows[10]['difference'] for r in rows[1:-1] if r!=rows[10]),prospective=False)
write(OUT/'timing.json',v)
print(v)
