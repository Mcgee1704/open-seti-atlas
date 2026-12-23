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
a.legend(handles=[Patch(color=c,label=t) for c,t in [(blue,'All six scored'),('#F3B855','Cached only'),('#E8EEF1','Missing')]],
         ncol=3,loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False)
bars=b.bar(scans,[100*v['counts'][s]/v['windows'] for s in scans],color=[blue,orange]*3,width=.66)
b.bar_label(bars,labels=[str(v['counts'][s]) for s in scans],padding=4)
b.set(ylim=(0,1.28*max(r.get_height() for r in bars)),ylabel='Above threshold (%)',
    xlabel=f"Target (blue) and reference (orange)  ·  counts above bars out of {v['windows']} windows per scan")
b.grid(axis='y',color='#DDE6EB')
fig.suptitle('Green Bank  ·  ninth frequency strip  ·  18 December 2025',fontsize=15,weight='bold')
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

grid=rows('grid.csv')
fig,axes=plt.subplots(2,1,figsize=(10,6),layout='constrained')
for pane,limit in zip(axes,[1000,45]):
    for k,color,title in [('exact',orange,'Fixed channel'),('adjusted',blue,'Allow ±2 channels')]:
        x=np.array([float(i['relative_hz']) for i in grid])
        y=np.array([float(i[k]) for i in grid])
        pane.plot(x,y,lw=1 if limit>100 else 2,color=color,label=title)
        pane.scatter(0,y[480],s=36,color=color,zorder=4)
    pane.set(xlim=(-limit,limit),ylabel='Difference of medians')
    pane.axvline(0,color=ink,ls=':',lw=1)
    pane.axhline(0,color=ink,alpha=.4,lw=.8)
axes[0].legend(ncol=2,loc='lower center',bbox_to_anchor=(.5,1.01),frameon=False)
fig.supxlabel('Frequency relative to the 7181.664372 MHz anchor (Hz)')
fig.suptitle('ATA · 35 paired visits · same data at 961 overlapping positions',weight='bold')
save(fig,'grid.png')

t=rows('timing.csv')
fig,axes=plt.subplots(1,2,figsize=(10,4.1),layout='constrained')
for pane,field,label in zip(axes,['difference','rank'],['Target minus reversed top-four visits','Rank among 81 positions']):
    vals=[int(r[field]) for r in t[1:-1]]
    pane.bar(range(len(vals)),vals,color=[orange if i==9 else blue for i in range(len(vals))])
    pane.axhline(int(t[0][field]),color=ink,ls=':',label='Original value')
    pane.set(xticks=range(len(vals)),ylabel=label)
    pane.legend(frameon=False,loc='lower center',bbox_to_anchor=(.5,1.0))
fig.supxlabel('Omitted start row for five-integration fits · zero-based')
fig.suptitle('ATA · 7131.635557 MHz · influence of scan timing',weight='bold')
save(fig,'timing.png')

if (base/'retune.csv').exists():
    r=rows('retune.csv')
    fig,axes=plt.subplots(1,4,figsize=(12,4.7),layout='constrained')
    for ax,band in zip(axes,'LSCX'):
        a=[i for i in r if i['band']==band]
        z=np.array([int(i['rank']) for i in a]).reshape(6,4)
        ax.imshow(z,cmap='Blues_r',vmin=1,vmax=41,aspect='auto')
        ax.set(yticks=range(6),yticklabels=[i['scan']+' '+i['role'] for i in a[::4]],xticks=range(4),xticklabels=[i['offset'] for i in a[:4]],title=band+' band · '+format(float(a[0]['center_mhz']),'.1f')+' MHz')
        ax.tick_params(axis='x',labelrotation=50)
        for (i,j),v in np.ndenumerate(z):
            ax.text(j,i,str(v),color='white' if v<20 else ink,ha='center',va='center')
    fig.supxlabel('Channel offset in recorder block 14 · first position frequency in each title')
    fig.suptitle('Green Bank · four receiver settings · local rank out of 41 (1 is strongest)',weight='bold')
    save(fig,'retune.png')

# Compare identical time rows and frequencies without optimizing the comparison scans.
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.5), layout='constrained')
p = [r for r in data if r['scan'] == lead['scan'] and r['in_event'] == 'True']
t = np.array([float(r['sec']) for r in p])
lo, hi = t[0] - dt / 2, t[-1] + dt / 2
left, dx = float(p[0]['first_hz']), float(p[0]['step_hz'])
z = np.array([[float(r[f'bin{i}']) for i in range(101)] for r in pixels if r['scan'] == lead['scan']])
im = a.imshow(z, origin='lower', extent=(left-dx/2, left+100.5*dx, 0, len(z)*dt),
              aspect='auto', interpolation='nearest', cmap='cividis', vmin=-2, vmax=3)
for shift in (-8, 8):
    a.plot([float(r['relative_hz']) + shift for r in p], t, color='coral', lw=2)
a.set(xlim=(-46,46), ylim=(lo,hi), xlabel='Offset from midpoint frequency (Hz)',
      ylabel='Seconds since scan start', title='Scan 0045   ·   fitted track between lines')
fig.colorbar(im, ax=a, label='Standardized log power', shrink=.83)
for scan in scans:
    c = [float(r['contribution']) for r in data if r['scan']==scan and r['in_event']=='True']
    on = int(scan)%2
    b.plot(t,np.cumsum(c), color=blue if on else orange,
           alpha=1 if scan == lead['scan'] else .65, lw=3 if scan==lead['scan'] else 1.3,
           marker='o' if on else 'x', ms=4, label=scan+(' ON' if on else ' OFF'))
b.axhline(0,color=ink,lw=.6)
b.set(title='Same times and track in all scans', xlabel='Seconds since each scan started', ylabel='Cumulative score contribution')
b.legend(ncol=2,frameon=False,fontsize=8,loc='upper left')
fig.suptitle('7160.853442 MHz   ·   selected interval, no timing adjustment in controls',weight='bold')
save(fig,'detail.png')

sync = read('synchrony.json')['scans']
fig, ax = plt.subplots(figsize=(10.5,4.7),layout='constrained')
for j, r in enumerate(sync):
    ax.scatter(j+np.linspace(-.11,.11,40),sorted(r['controls']),s=13,color='#95acb7',
               label=None if j else '40 shifted groups')
    ax.scatter(j-.06,r['median'],s=74,color=blue,zorder=3,label=None if j else 'Four predicted lines')
    ax.scatter(j+.06,r['trimmed'],s=64,color=orange,marker='D',zorder=3,label=None if j else 'Three strongest rows removed')
ax.set(xticks=range(6),xticklabels=[f"{r['scan']}  {r['role']}" for r in sync],
       ylabel='Median of six Pearson correlations',xlabel='Green Bank scan   ·   49 time rows per scan before trimming')
ax.axhline(0,color=ink,lw=.6)
ax.legend(frameon=False,ncol=3,loc='lower center',bbox_to_anchor=(.5,1.01))
fig.suptitle('7272 MHz   ·   common power variations in both pointing directions',weight='bold')
save(fig,'synchrony.png')
