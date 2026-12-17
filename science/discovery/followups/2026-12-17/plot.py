"""Render all panels from the checked public tables. No local raw data are needed."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

base=Path(__file__).parent
read=lambda n:json.loads((base/n).read_text())
def rows(n):
    with (base/n).open() as fp:return list(csv.DictReader(fp))

blue,orange,ink='#006881','#B54512','#173545'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titleweight':'bold',
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':'#A1B3C1','axes.axisbelow':True,'font.size':10})
def save(fig,name):
    fig.savefig(base/name,dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)
q=read('coverage.json')
v=read('comparison.json')['followup']
fig,(a,b)=plt.subplots(2,1,figsize=(10,6),layout='constrained',height_ratios=[1,1.35])
scans=sorted(v['counts'])
z=np.array([[2 if k in q['blocks'] else int(k in q['downloaded_per_scan'][s]) for k in range(64)] for s in scans])
a.imshow(z,aspect='auto',interpolation='nearest',vmin=0,vmax=2,cmap=ListedColormap(['#E8EEF1','#F3B855',blue]))
a.set(yticks=range(6),yticklabels=scans,xticks=[0,7,15,23,31,39,47,55,63],xlabel='Recorder block',ylabel='Scan')
a.legend(handles=[Patch(color=c,label=t) for c,t in [(blue,'All six analysed'),('#F3B855','Cached only'),('#E8EEF1','Missing')]],
         ncol=3,loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False)
bars=b.bar(scans,[100*v['counts'][s]/v['windows'] for s in scans],color=[blue,orange]*3,width=.66)
b.bar_label(bars,labels=[str(v['counts'][s]) for s in scans],padding=4)
b.set(ylim=(0,1.28*max(r.get_height() for r in bars)),ylabel='Above threshold (%)',
    xlabel=f"Target (blue) and reference (orange)  ·  counts above bars out of {v['windows']} windows per scan")
b.grid(axis='y',color='#DDE6EB')
fig.suptitle('Green Bank  ·  fifth frequency strip  ·  18 December 2025',fontsize=15,weight='bold')
save(fig,'coverage.png')

lead=read('selection.json')
pixels=rows('pixels.csv')
data=rows('profile.csv')
fig,axes=plt.subplots(2,3,figsize=(11,6),layout='constrained',sharey=True,sharex=True)
for scan,ax in zip(scans,axes.flat):
    z=np.array([[float(r[f'bin{i}']) for i in range(101)] for r in pixels if r['scan']==scan])
    pp=[r for r in data if r['scan']==scan]
    left,dx=float(pp[0]['first_hz']),float(pp[0]['step_hz'])
    dt=float(pp[0]['sec'])*2
    im=ax.imshow(z,origin='lower',extent=(left-dx/2,left+100.5*dx,0,len(pp)*dt),aspect='auto',cmap='cividis',vmin=-2,vmax=3)
    p=[r for r in pp if r['in_event']=='True']
    if scan==lead['scan']:
        for delta in [-11,11]:
            ax.plot([float(r['relative_hz'])+delta for r in p],[float(r['sec']) for r in p],color='#ff8060',lw=1.6)
    ax.set_title(scan+('   Target' if int(scan)%2 else '   Reference'),color=blue if int(scan)%2 else orange)
fig.supxlabel('Frequency relative to event midpoint (Hz)')
fig.supylabel('Time since scan start (s)')
fig.colorbar(im,ax=axes,label='Standardized log power',shrink=.8)
fig.suptitle(f"{lead['anchor_mhz']:.6f} MHz   ·   {lead['rate_hz_s']:+.2f} Hz/s   ·   {lead['duration_s']:.2f} s",weight='bold')
save(fig,'waterfall.png')

data=rows('holdout/ata-scans.csv')
fig,ax=plt.subplots(figsize=(10.5,3.8),layout='constrained')
for beam,color,label in [('0',blue,'Target beam'),('1',orange,'Reversed beams')]:
    ranks=[int(r['rank_of_81']) for r in data if r['target_beam']==beam]
    assert len(ranks)==35
    ax.plot(np.arange(1,36),ranks,color=color,marker='o',ms=4,lw=.9,label=label)
ax.axhline(41,ls='--',color=ink,alpha=.4)
ax.set(xlim=(.5,35.5),ylim=(83,0),yticks=[1,21,41,61,81],ylabel='Rank among 81 positions',
       xlabel='Held-out pair in time order',title='7164.236009 MHz  ·  Allen Telescope Array  ·  8 July 2025  ·  rank 1 is strongest')
ax.legend(loc='lower center',bbox_to_anchor=(.5,-.4),ncol=2,frameon=False)
save(fig,'ata.png')

stats=read('beam-check.json')['held_out']
fig,(a,b)=plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
v=stats['signed_counts']
x=np.arange(-40,41)*12
a.bar(x,v,width=9,color=[orange if i==0 else blue for i in x])
a.axhline(0,color=ink,lw=.6)
a.set(xlabel='Offset from the tested frequency (ATA bins)',ylabel='Top-four count difference',title='Target minus reversed beams')
n=[stats['at_least_at_anchor'],stats['at_least_any_position']]
bars=b.bar(['At 7164.236009 MHz','Anywhere in grid'],n,color=[orange,blue],width=.55)
b.set(ylim=(0,145),title='Label assignments reaching +4',ylabel='Count out of 128')
b.bar_label(bars,padding=2)
fig.suptitle('Exploratory beam exchange  ·  35 pairs in seven time groups',weight='bold',fontsize=13)
save(fig,'beam-check.png')

profiles=rows('stability.csv')
fig,axes=plt.subplots(1,3,figsize=(11,3.8),layout='constrained',sharey=True)
for ax,key,title in zip(axes,['whole','first','last'],['All six rows','First three rows','Last three rows']):
    x=sorted({float(r['rate_hz_s']) for r in profiles})
    y=[max(float(r['score']) for r in profiles if r['part']==key and float(r['rate_hz_s'])==j) for j in x]
    k=int(np.argmax(y))
    ax.plot(x,y,color=blue,lw=2)
    ax.axvline(0,color=ink,alpha=.5,ls=':')
    ax.scatter([x[k]],[y[k]],color=orange,zorder=3)
    ax.set(title=f"{title}  ·  {x[k]:+.2f} Hz/s",xticks=[-2,-1,0,1,2])
    ax.grid(axis='y',color='#DDE6EB')
axes[0].set_ylabel('Maximum score at each slope')
fig.supxlabel('Fitted drift rate (Hz/s)')
fig.suptitle('7301.823746 MHz  ·  selected interval in scan 0049',weight='bold',fontsize=14)
save(fig,'stability.png')
