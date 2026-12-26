"""Reconcile both disjoint sets of frequency windows from the same observation."""
import csv,json
from pathlib import Path
from itertools import combinations
import numpy as np
p=Path(__file__).parent
read=lambda f:json.loads(f.read_text())
scans=['0045','0046','0047','0048','0049','0050']
counts=np.zeros((64,6),int)
seen=set()
blocks=set()
groups={}
frequencies=[]
for folder in [p.parent/'2026-12-23',p]:
    manifest=read(folder/'samples.json')
    cov=read(folder/'coverage.json')
    assert set(manifest)==set(scans)
    assert not blocks.intersection(cov['blocks'])
    blocks.update(cov['blocks'])
    assert cov['fine_offsets']==list(range(264192,296960,1024))
    with (folder/'events.csv').open() as fp:
        for e in csv.DictReader(fp):
            s,key=e['scan'],e['window_id']
            b,f=map(int,key.split('-b')[1].split('-f'))
            assert b in cov['blocks'] and f in cov['fine_offsets']
            assert manifest[s]['windows'][key]['frequency_mhz']==float(e['center_mhz'])
            assert (s,key) not in seen and e['role']==('ON' if int(s)%2 else 'OFF')
            seen.add((s,key))
            assert float(e['threshold'])==5.359151704977687
            assert (float(e['score'])>float(e['threshold']))==(e['exceeds']=='True')
            counts[b,scans.index(s)]+=int(e['exceeds']=='True')
            frequencies.append(float(e['center_mhz']))
    groups[folder.name]=cov['blocks']
assert len(seen)==12288 and blocks==set(range(64))
groups['strip_9']=sorted(blocks)
result={}
for key,ids in groups.items():
    c=counts[ids]
    total=c.sum(axis=0)
    on,off=map(int,[total[::2].sum(),total[1::2].sum()])
    trials=96*len(ids)
    delta=(c[:,::2]-c[:,1::2]).sum(axis=1)/96
    boot=np.random.default_rng(20261226).choice(delta,(20000,len(ids))).mean(axis=1)
    result[key]=dict(on=on,off=off,per_role=trials,delta_pp=100*(on-off)/trials,
        block_interval_pp=np.quantile(100*boot,[.025,.975]).tolist(),
        pairs=(total[::2]-total[1::2]).tolist(),
        at_least_of_20=sum(int(total[list(t)].sum()>=on) for t in combinations(range(6),3)),
        at_least_of_8=sum(int(sum((a if bit else b) for a,b,bit in zip(total[::2],total[1::2],bits))>=on) for bits in np.ndindex(2,2,2)))
result['center_range_mhz']=[min(frequencies),max(frequencies)]
result['inner_width_mhz']=2048*1024*abs(float(e['df_hz']))/1e6
with (p/'strip-counts.csv').open('w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow(['block','section',*scans])
    for i,c in enumerate(counts):w.writerow([i,next(k for k,g in groups.items() if i in g),*c])
(p/'strip.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
