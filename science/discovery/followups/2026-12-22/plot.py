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
a.legend(handles=[Patch(color=c,label=t) for c,t in [(blue,'Completed today'),('#F3B855','Cached only'),('#E8EEF1','Already scored')]],
         ncol=3,loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False)
bars=b.bar(scans,[100*v['counts'][s]/v['windows'] for s in scans],color=[blue,orange]*3,width=.66)
b.bar_label(bars,labels=[str(v['counts'][s]) for s in scans],padding=4)
b.set(ylim=(0,1.28*max(r.get_height() for r in bars)),ylabel='Above threshold (%)',
    xlabel=f"Target (blue) and reference (orange)  ·  counts above bars out of {v['windows']} windows per scan")
b.grid(axis='y',color='#DDE6EB')
fig.suptitle('Green Bank  ·  eighth strip · final six blocks  ·  18 December 2025',fontsize=15,weight='bold')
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

# Compare the same set of allowed starts and channel adjustments before and after the shift.
bridge=rows('bridge.csv')
if bridge:
    size=len(bridge)
    fig,ax=plt.subplots(figsize=(10,2.1+.44*size),layout='constrained')
    prior=[100*int(r['prior_trials'])/int(r['possible']) for r in bridge]
    new=[100*int(r['valid_trials'])/int(r['possible']) for r in bridge]
    labels=[r['candidate_id'].split('blc26-')[1]+'   /   '+r['test_scan'] for r in bridge]
    pos=np.arange(size)
    ax.barh(pos,new,height=.73,color='#B4DCD7',label='Adjacent slice')
    ax.barh(pos,prior,height=.35,color=blue,label='Original slice')
    for i,r in enumerate(bridge):
        score='pending' if not r['score'] else f"score {float(r['score']):.2f}"
        ax.text(102,i,score,va='center',color=ink,fontsize=9)
    ax.set(yticks=pos,yticklabels=labels,xticks=[0,25,50,75,100],xlim=(0,120),xlabel='Available start and offset trials (%)',ylabel='Source window   /   test scan')
    ax.invert_yaxis()
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.005),frameon=False,ncol=2)
    fig.suptitle('Recovering drift checks at strip boundaries',fontsize=15,weight='bold')
    save(fig,'bridge.png')

stats=read('exchange.json')['checks']
fig,axes=plt.subplots(2,2,figsize=(11,6.8),layout='constrained',width_ratios=[1.25,1])
for i,name in enumerate(['previous','second']):
    ax,b=axes[i]
    freq=read(name+'/selection.json')['anchor_mhz']
    data=rows(name+'/ata-scans.csv')
    for beam,clr,label in [('0',blue,'Target'),('1',orange,'Reversed')]:
        ranks=[int(r['rank_of_81']) for r in data if r['target_beam']==beam]
        assert len(ranks)==35
        ax.scatter(np.arange(1,36)+(.10 if beam=='0' else -.10),ranks,c=clr,label=label,s=21,marker='o' if beam=='0' else 'x')
    ax.axhspan(.5,4.5,color='#badccc',alpha=.6)
    ax.set(title=f'{freq:.6f} MHz',ylabel='Rank (1 is strongest)',ylim=(83,0),yticks=[1,21,41,61,81],xticks=[1,9,18,27,35])
    if not i:ax.legend(ncol=2,loc='upper center',bbox_to_anchor=(.5,1.35),frameon=False)
    v=stats[name]
    b.bar(np.arange(-40,41),v['position_differences'],color=[orange if j==40 else blue for j in range(81)])
    b.axhline(0,color=ink,lw=.8)
    b.scatter([0],[v['difference']],s=45,color=orange,zorder=3)
    b.set(title=f"Anchor top-four counts  ·  {v['top_counts'][0]} target vs {v['top_counts'][1]} reversed",ylabel='Count difference')
axes[1,0].set_xlabel('Reserved pair in time order')
axes[1,1].set_xlabel('Offset from anchor (12-channel steps)')
fig.suptitle('Allen Telescope Array  ·  8 July 2025  ·  35 reserved visits per frequency',weight='bold',fontsize=15)
save(fig,'ata.png')

fig,ax=plt.subplots(2,1,figsize=(10,5.6),layout='constrained')
for pane,file,title in zip(ax,['spacing.csv','refined.csv'],['Initial spacing · 54,250 Hz','Refined spacing · 54,253.27 Hz']):
    r=rows(file)
    steps=sorted({int(x['step']) for x in r})
    z=np.array([[float(x['rank'] or 'nan') for x in r if x['scan']==s] for s in scans])
    pane.imshow(z,aspect='auto',cmap='Blues_r',vmin=1,vmax=41)
    for (i,j),val in np.ndenumerate(z):
        pane.text(j,i,str(int(val)) if np.isfinite(val) else 'gap',ha='center',va='center',color='white' if val<20 else ink)
    pane.set(xticks=range(len(steps)),xticklabels=steps,yticks=range(6),yticklabels=[s+(' target' if int(s)%2 else ' reference') for s in scans],title=title)
fig.suptitle('Ranks among 41 positions  ·  1 is strongest',fontsize=15,weight='bold')
fig.supxlabel('Spacing steps above the anchor near 7272.2981 MHz')
save(fig,'spacing.png')

controls=rows('comb-control.csv')
fig,axes=plt.subplots(1,2,figsize=(11,4.4),layout='constrained',sharey=True)
for pane,site in zip(axes,['GBT','ATA']):
    frequencies=sorted({float(r['frequency_mhz']) for r in controls})
    for role,clr,shift in [('target',blue,-.14),('reference',orange,.14)]:
        for i,f in enumerate(frequencies):
            g=[float(r['contrast_db']) for r in controls if r['site']==site and r['role']==role and float(r['frequency_mhz'])==f]
            pane.scatter(i+shift+np.linspace(-.06,.06,len(g)),g,color=clr,s=26,label=role.title() if not i else None)
    pane.axhline(0,color=ink,alpha=.4,lw=.8)
    pane.grid(axis='y',color='#DDE6EB')
    pane.set(xticks=range(4),xticklabels=[f'{f:.5f}' for f in frequencies],title='Green Bank · December 18, 2025' if site=='GBT' else 'Allen Telescope Array · July 8, 2025')
    pane.tick_params(axis='x',labelsize=9)
    pane.legend(frameon=False)
axes[0].set_ylabel('Peak above median of 40 control peaks (dB)')
fig.supxlabel('Predicted received frequency (MHz)')
fig.suptitle('Four predictions · one point per scan and direction',fontsize=15,weight='bold')
save(fig,'prediction.png')
