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
scans=['0045','0046','0047','0048','0049','0050']
s=read('strip.json')
c=rows('strip-counts.csv')
fig,(a,b)=plt.subplots(2,1,figsize=(10,6.1),layout='constrained',height_ratios=[1,1.3])
fig.suptitle('Strip 9   /   3I/ATLAS at Green Bank    •    18 December 2025',weight='bold',size=16)
a.axvline(0,color='#879CAB',lw=1)
for y,(key,title) in enumerate([('strip_9','All 64 blocks'),('2026-12-26','Final 13 blocks'),('2026-12-23','Earlier 51 blocks')]):
    v=s[key]
    lo,hi=v['block_interval_pp']
    color=ink if not y else [ink,blue,orange][y]
    a.plot([lo,hi],[y,y],lw=3,color=color,solid_capstyle='round')
    a.scatter([v['delta_pp']],[y],s=90,color=color,edgecolor='white',zorder=3)
    a.text(3.95,y,f"{v['on']}  /  {v['off']}",color=color,va='center',weight='bold')
a.set(yticks=[0,1,2],yticklabels=['All 64 blocks','Final 13 blocks','Earlier 51 blocks'],xlim=(-2.1,5.25),ylim=(-.5,2.5),xticks=range(-2,4),xlabel='Target minus reference crossing rate (percentage points)')
a.set_title('Points show observed differences. Lines show 95% block intervals.',loc='left',size=11)
a.set_title('Target / Ref.',loc='right',size=10)
x=np.arange(64)
diff=[sum(int(r[t])*(1 if int(t)%2 else -1) for t in scans) for r in c]
b.bar(x,diff,color=[blue if r['section']==base.name else orange for r in c],width=.83)
b.axhline(0,color=ink,lw=.7)
b.set(xlim=(-1,64),xticks=list(range(0,63,4))+[63],xlabel='Recorder block  •  32 windows per scan in each block',ylabel='Target minus reference count')
b.legend(handles=[Patch(color=orange,label='23 Dec analysis'),Patch(color=blue,label='26 Dec analysis')],frameon=False,ncol=2,loc='upper left')
b.set_ylim(min(diff)-1,max(diff)+4)
b.set_title('The final blocks show a local excess. The full strip is nearly balanced.',loc='left',size=11)
save(fig,'strip.png')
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

profiles=rows('stability.csv')
fig,axes=plt.subplots(1,3,figsize=(11,3.8),layout='constrained',sharey=True)
for ax,key,title in zip(axes,['whole','first','last'],['Whole interval','First part','Last part']):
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
fig.suptitle(f"{lead['anchor_mhz']:.6f} MHz  ·  selected interval in scan {lead['scan']}",weight='bold',fontsize=14)
save(fig,'stability.png')

fig,axes=plt.subplots(3,1,figsize=(10,8.0),layout='constrained',sharex=True)
for ax,path,title in zip(axes,['previous/positions.csv','positions.csv','second/positions.csv'],['7160.853442 MHz   /   35 reserved visits','7154.952928 MHz   /   6 pilot visits','7154.952928 MHz   /   35 reserved visits']):
    r=rows(path)
    x=[int(t['offset_bins']) for t in r]
    y=[int(t['contrast']) for t in r]
    ax.axhline(0,color='#879CAB',lw=.8)
    ax.vlines(x,0,y,color='#879CAB',lw=2)
    ax.scatter(x,y,color=blue,s=21)
    ax.scatter(0,y[40],color=orange,s=82,zorder=4)
    ax.set(title=title,ylabel='Count difference',xlim=(-500,500))
    ax.set_ylim(min(y)-.8,max(y)+2.1)
    ax.text(.02,.94,f"Anchor {y[40]:+d}    •    Rank {sum(t>=y[40] for t in y)} of 81 including ties",transform=ax.transAxes,color=orange,weight='bold',va='top')
axes[-1].set_xlabel('Frequency offset from the Green Bank anchor (ATA channels)')
fig.suptitle('Allen Telescope Array    /    Top-four visits in the target beam minus reversed beam',size=13,weight='bold')
save(fig,'beams.png')
