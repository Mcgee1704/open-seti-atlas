"""Descriptive decomposition only. Keep the original three temporal pairs intact."""
import csv
from collections import Counter
from observe import OUT, read, write, table, LIMIT

scans=['0045','0046','0047','0048','0049','0050']
old=OUT.parent/'2026-12-15'/'fourth'
counts=read(OUT/'comparison.json')
rows=[]
summary={}
for group,path in [('original',old),('followup',OUT)]:
    s=counts[group]
    with (path/'events.csv').open() as fp:
        hits=[r for r in csv.DictReader(fp) if float(r['score'])>LIMIT]
    for axis,values,fun in [
        ('duration_rows',[2,3,4,6,8,12,16],lambda r:int(r['duration_rows'])),
        ('slope',['negative','zero','positive'],lambda r:'zero' if not float(r['rate_hz_s']) else
         ('positive' if float(r['rate_hz_s'])>0 else 'negative'))]:
        check=Counter()
        for value in values:
            v=Counter(e['scan'] for e in hits if fun(e)==value)
            check.update(v)
            on=sum(v[t] for t in scans[::2])
            off=sum(v[t] for t in scans[1::2])
            rows.append(dict(group=group,axis=axis,value=value,**{k:v[k] for k in scans},
                             on=on,off=off,excess=on-off,n_per_role=s['n_per_role']))
        assert check==Counter(s['counts'])
    d=s['pair_differences']
    summary[group]=[dict(excluded=scans[2*i:2*i+2],delta=(sum(d)-v)/(2*s['windows'])) for i,v in enumerate(d)]
table(OUT/'strata.csv',rows)
write(OUT/'leave-pair-out.json',summary)
