"""Generate the diagnostic panels from published tables only."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
here=Path(__file__).parent
def read(name):
    return json.loads((here/name).read_text())
def rows(name):
    with (here/name).open() as fp:
        return list(csv.DictReader(fp))
blue,orange,ink='#086E88','#BD4919','#172F43'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titleweight':'bold',
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':'#A1B3C1','axes.axisbelow':True,'font.size':10})
def save(fig,name):
    fig.savefig(here/name,dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)
def profile(path):
    lead=read(path+'selection.json')
    pixels=rows(path+'pixels.csv')
    data=rows(path+'profile.csv')
    fig,axes=plt.subplots(2,3,figsize=(11,6),layout='constrained',sharey=True,sharex=True)
    for scan,ax in zip(['0045','0046','0047','0048','0049','0050'],axes.flat):
        z=np.array([[float(r[f'bin{i}']) for i in range(101)] for r in pixels if r['scan']==scan])
        pp=[r for r in data if r['scan']==scan]
        left,dx=float(pp[0]['first_hz']),float(pp[0]['step_hz'])
        dt=float(pp[0]['sec'])*2
        im=ax.imshow(z,origin='lower',extent=(left-dx/2,left+100.5*dx,0,len(pp)*dt),aspect='auto',cmap='cividis',vmin=-2,vmax=3)
        p=[r for r in pp if r['in_event']=='True']
        if scan==lead['scan']:
            for delta in [-11,11]:
                ax.plot([float(r['relative_hz'])+delta for r in p],[float(r['sec']) for r in p],color='#ff8060',lw=1.5)
        ax.set_title(scan+('   Ziel' if int(scan)%2 else '   Referenz'),color=blue if int(scan)%2 else orange)
    fig.supxlabel('Frequenzabstand zur Spurmitte (Hz)')
    fig.supylabel('Zeit seit Scanbeginn (s)')
    fig.colorbar(im,ax=axes,label='Normierte logarithmische Leistung',shrink=.8)
    fig.suptitle(f"{lead['anchor_mhz']:.6f} MHz   ·   {lead['rate_hz_s']:+.2f} Hz/s   ·   {lead['duration_s']:.2f} s".replace('.',','),weight='bold')
    save(fig,path+'waterfall.png')
def ata(folder,frequency):
    data=rows(folder+'/ata-scans.csv')
    fig,ax=plt.subplots(figsize=(10.5,3.8),layout='constrained')
    for beam,color,label in [('0',blue,'Zielstrahl'),('1',orange,'Strahltausch')]:
        v=[int(r['rank_of_81']) for r in data if r['target_beam']==beam]
        pos=np.arange(1,len(v)+1)
        ax.plot(pos,v,color=color,marker='o',ms=4,lw=.9,label=label)
    if folder=='previous':
        ax.axvspan(39.5,41.5,color='#E7EAF0',label='nachgeholt')
    ax.axhline(41,ls='--',color=ink,alpha=.4)
    ax.set(xlim=(.5,len(v)+.5),ylim=(83,0),yticks=[1,21,41,61,81],
           ylabel='Rang unter 81 Frequenzen',xlabel='Messpaar in zeitlicher Reihenfolge',
           title=frequency+' MHz  ·  ATA am 8. Juli 2025  ·  Rang 1 = stärkster Kontrast')
    ax.legend(loc='lower center',bbox_to_anchor=(.5,-.4),ncol=3,frameon=False)
    save(fig,folder+'/ranks.png')
ata('previous','7.167,250602')
if (here/'holdout/ata-scans.csv').exists():
    ata('holdout','7.290,216431')
if not (here/'comparison.json').exists():
    raise SystemExit
profile('')
if (here/'fifth/profile.csv').exists(): profile('fifth/')
fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained',sharey=True)
x=read('comparison.json')
limit=max(15,max(100*n/v['windows'] for v in x.values() for n in v['counts'].values())+3)
for ax,(name,label) in zip(axes,[('original','Bisherige Fenster'),('followup','Neue Fenster')]):
    v=x[name]
    colors=[blue,orange]*3
    rates=[n*100/v['windows'] for n in v['counts'].values()]
    ax.bar(list(v['counts']),rates,color=colors,width=.72)
    for i,rate in enumerate(rates):
        ax.text(i,rate+.3,f'{rate:.1f}'.replace('.',','),ha='center')
    ax.set(title=f"{label}  ·  {v['windows']} pro Scan",xlabel='Scan',ylim=(0,limit))
    ax.grid(axis='y',color='#DDE6EB')
axes[0].set_ylabel('Überschreitungen (%)')
fig.suptitle('blc26  ·  vierter Abschnitt  ·  Ziel (blau) und Referenz (orange)',weight='bold',fontsize=14)
save(fig,'comparison.png')
if not (here/'benchmark.json').exists():
    raise SystemExit
stats=read('benchmark.json')
fig,axes=plt.subplots(1,3,figsize=(10,3.3),layout='constrained')
fig.suptitle('Einzelimpulse  ·  6,08 Sekunden  ·  identische Testfenster',weight='bold',fontsize=14)
for ax,k,title,limit in zip(axes,['8','16','0'],['Schwach  ·  8 σ','Stark  ·  16 σ','Kontrolle ohne Zusatz'],[32,110,15]):
    for i,(alg,color) in enumerate([('short',blue),('pulse',orange)]):
        a=stats[alg]
        count,n=(a['crossings'],a['controls']) if k=='0' else (a['recovered'][k],a['trials_per_level'])
        ax.bar(i,100*count/n,width=.6,color=color)
        ax.text(i,100*count/n+limit*.02,f'{count}/{n}',ha='center')
    ax.set_xticks([0,1],['Kurzfilter','Einzelfilter'])
    ax.set(title=title,ylabel=('Überschreitungen (%)' if k=='0' else 'Wiedergefunden (%)'),ylim=(0,limit))
    ax.grid(axis='y',color='#DAE4EA')
save(fig,'benchmark.png')

# Compare the leading drift with two stationary peaks in the same cadence.
m=rows('median-lines.csv')
trials=rows('recurrence.csv')
fig,axes=plt.subplots(1,3,figsize=(11,4.2),layout='constrained',sharey=True)
for ax,(scan,k) in zip(axes,[('0045','C26-b51-f112640'),('0047','C26-b20-f132096'),('0045','C26-b20-f132096')]):
    cand='GBT-61027-blc26-'+scan+'-'+k
    rank={r['scan']:r['rank'] for r in m if r['candidate_id']==cand}
    fit=sorted([r for r in trials if r['window_id']==k and r['source_scan']==scan and
        r['hypothesis']=='fixed_event_midpoint'],key=lambda x:x['test_scan'])
    assert len(fit)==6 and len(rank)==6
    loc=[r['test_scan'] for r in fit]
    score=[float(r['score']) for r in fit]
    ax.bar(loc,score,color=[blue,orange]*3)
    ax.axhline(float(fit[0]['threshold']),color='#952851',ls='--',lw=1.5)
    for j,s in enumerate(loc):
        ax.text(j,score[j]+.23,rank[s],ha='center',fontsize=9)
    ax.set(title=(f"{float(fit[0]['anchor_mhz']):.6f} MHz\n{float(fit[0]['rate_hz_s']):+.2f} Hz/s").replace('.',','),ylim=(0,15.5))
    ax.grid(axis='y',color='#DAE4EA')
axes[0].set_ylabel('Suchwert bei fester Mittenfrequenz')
fig.suptitle('Ziel (blau) und Referenz (orange)  ·  gestrichelt = Suchschwelle',weight='bold')
fig.supxlabel('Scan  ·  Zahl über dem Balken = Rang der Medianlinie unter 81 Frequenzen',fontsize=10)
save(fig,'lines.png')
