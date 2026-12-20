"""Reproduce the exploratory ATA contrast and order diagnostics."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
base=Path(__file__).parent
def rows(f):
    with (base/f).open() as fp:return list(csv.DictReader(fp))
blue,orange,ink='#006881','#B54512','#173545'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titleweight':'bold',
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':'#A1B3C1','axes.axisbelow':True,'font.size':10})
fig,axes=plt.subplots(2,2,figsize=(11,6.6),layout='constrained')
a,b=axes[0]
v=rows('previous/ata-scans.csv')
for i,c,label in [('0',blue,'Target'),('1',orange,'Reversed')]:
    y=[float(r['margin']) for r in v if r['target_beam']==i]
    a.scatter(np.arange(1,36),y,color=c,s=19,label=label)
    a.axhline(np.median(y),color=c,ls='--',lw=1.3)
a.set(ylabel='Maximum contrast (score)',xlabel='Held-out pair in time order',title='Visit scores and medians')
a.legend(ncol=2,frameon=False,loc='lower center',bbox_to_anchor=(.5,1.08))
r=rows('previous/drift.csv')
for i,c in [('0',blue),('1',orange)]:
    one=[x for x in r if x['beam']==i]
    b.plot([float(x['rate_hz_s']) for x in one],[int(x['median_rank']) for x in one],c=c,lw=1)
b.axvline(.5,ls='--',color=ink)
b.set(title='Rank across 81 frequency positions',ylabel='Median rank (1 is strongest)',ylim=(83,-1),xlabel='Trial drift rate (Hz/s)')
for ax,mode,title in zip(axes[1],['time','pairs'],['Shuffle single rows','Shuffle two-row blocks']):
    data=rows(mode+'-control.csv')
    v=float(data[0]['anchor_difference'])
    vals=[float(x['anchor_difference']) for x in data[1:]]
    ax.hist(vals,bins=np.linspace(-.45,.75,26),color=blue)
    ax.axvline(v,color=orange,lw=2,label=f'Original {v:.3f}')
    ax.legend(frameon=False,loc='upper left')
    ax.set(title=title,ylabel='Assignments (of 255)',xlabel='Target minus reversed median score')
fig.suptitle('Exploratory time-order check  ·  7181.664372 MHz  ·  35 visits',fontsize=15,weight='bold')
fig.savefig(base/'time-order.png',dpi=155,bbox_inches='tight')
