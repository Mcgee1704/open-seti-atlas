"""Show anchor ranks and all neighbouring controls before and after the time split."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv,json
p=Path(__file__).parent
ink='#173545'
fig,axes=plt.subplots(2,2,figsize=(10,6.6),layout='constrained',sharex=True,sharey=True)
for i,f in enumerate(['previous','second']):
    freq=json.loads((p/f/'selection.json').read_text())['anchor_mhz']
    with (p/f/'transfer.csv').open() as fp:records=list(csv.DictReader(fp))
    for j,key in enumerate(['GBT','early_peak']):
        a=axes[i,j]
        r=[x for x in records if x['method']==key and x['beam']=='0']
        x,y=[[int(v[t+'_peak_rank']) for v in r] for t in ['early','late']]
        a.scatter(x,y,s=19,c='#668F9C',alpha=.7)
        a.plot([1,81],[1,81],lw=1,ls=':',color=ink)
        a.scatter(x[40],y[40],s=90,c='#C5420E',edgecolor='white',zorder=4)
        a.set(xlim=(0,82),ylim=(82,0),xticks=[1,21,41,61,81],yticks=[1,21,41,61,81])
        a.set_title(f"{freq:.6f} MHz    ·    {x[40]} → {y[40]}",color=ink,fontsize=11)
        if i==0:a.text(.5,1.20,['Original GBT slope','Slope chosen in early visits'][j],transform=a.transAxes,ha='center',color=ink,weight='bold')
        for s in a.spines.values():s.set_visible(False)
        a.grid(alpha=.12)
fig.suptitle('ATA target contrast   ·   anchor in orange, 80 nearby positions in blue',weight='bold',color=ink)
fig.supxlabel('Rank in first 20 visits (1 is strongest)')
fig.supylabel('Rank in final 21 visits')
fig.savefig(p/'transfer.png',dpi=150,bbox_inches='tight')
