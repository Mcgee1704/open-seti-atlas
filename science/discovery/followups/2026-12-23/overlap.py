"""Flag and verify earlier narrow checks without discarding any survey window."""
from observe import OUT,CACHE,read,write,file_digest
from pathlib import Path
import numpy as np
import sys
prior=Path(sys.argv[2])
manifest=read(OUT/'samples.json')
hits=[]
for group,folder,block,offsets in [('prediction-inputs.json','prediction',14,[271878,291296,310714,330132]),('edge/samples.json','edge',47,[264192])]:
    old=read(OUT.parent/'2026-12-22'/group)
    for scan,m in old.items():
        current=manifest[scan]
        assert m['header']==current['header']
        keys=sorted((k for k in current['windows'] if k.startswith(f'C26-b{block}-')),key=lambda k:int(k.split('-f')[1]))
        if not keys:continue
        v=np.load(CACHE/f'{scan}-{block}.npy',allow_pickle=False,mmap_mode='r')
        u=np.load(prior/folder/f'{scan}-{block}.npy',allow_pickle=False,mmap_mode='r')
        for j,c in enumerate(offsets):
            assert file_digest(u[j])==m['windows'][f'C26-b{block}-f{c}']['sha256']
            for i,key in enumerate(keys):
                f=int(key.split('-f')[1])
                n=1801-abs(c-f)
                if n<=0:continue
                assert file_digest(v[i])==current['windows'][key]['sha256']
                assert np.array_equal(v[i,:,max(c-f,0):max(c-f,0)+n],u[j,:,max(f-c,0):max(f-c,0)+n])
                hits.append(dict(scan=scan,window=key,previous_offset=c,shared_channels=n))
write(OUT/'overlap.json',dict(matches=hits,unique_windows=len(set(x['window'] for x in hits)),excluded=0))
