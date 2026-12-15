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
x=np.array([float(r['contrast']) for r in rows('contrast.csv')]).reshape(41,2,81).mean(1)
fig,(a,b)=plt.subplots(1,2,figsize=(11,3.8),layout='constrained')
fig.suptitle('7 255,237403 MHz  ·  Allen Telescope Array  ·  8. Juli 2025',fontsize=15,weight='bold')
for ax in [a,b]:
    ax.grid(axis='y',color='#DAE4EA')
    ax.axhline(0,color=ink,lw=.8)
a.bar(np.arange(1,42),x[:,40],color=np.where(x[:,40]>0,blue,orange))
a.set(title='Zielstrahl minus Vergleichsstrahl',xlabel='Messpaar in zeitlicher Folge',ylabel='Differenz der Suchwerte')
m=np.median(x,axis=0)
b.scatter(np.arange(-40,41)*12*1.9073486328125,m,color=blue,s=16)
b.scatter(0,m[40],color=orange,s=60,zorder=3,label='Kandidat  ·  Rang 47/81')
b.legend(frameon=False,loc='lower right')
b.set(title='Median über 41 Messpaare',xlabel='Abstand zur Prüffrequenz (Hz)',ylabel='Median der Differenz')
save(fig,'contrast.png')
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
profile('pilot/')
if (here/'profile.csv').exists():
    profile('')
if (here/'fourth/profile.csv').exists():
    profile('fourth/')
stats=read('benchmark.json')
fig,axes=plt.subplots(1,3,figsize=(10,3.3),layout='constrained')
fig.suptitle('Einzelimpulse  ·  6,08 Sekunden  ·  identische Testfenster',weight='bold',fontsize=14)
for ax,k,title,limit in zip(axes,['8','16','0'],['Schwach  ·  8 σ','Stark  ·  16 σ','Kontrolle ohne Zusatz'],[20,110,9]):
    for i,(alg,color) in enumerate([('short',blue),('pulse',orange)]):
        a=stats[alg]
        count,n=(a['crossings'],a['controls']) if k=='0' else (a['recovered'][k],a['trials_per_level'])
        ax.bar(i,100*count/n,width=.6,color=color)
        ax.text(i,100*count/n+limit*.02,f'{count}/{n}',ha='center')
    ax.set_xticks([0,1],['Kurzfilter','Einzelfilter'])
    ax.set(title=title,ylabel=('Überschreitungen (%)' if k=='0' else 'Wiedergefunden (%)'),ylim=(0,limit))
    ax.grid(axis='y',color='#DAE4EA')
save(fig,'benchmark.png')
fig,(a,b)=plt.subplots(2,1,figsize=(11,4.4),layout='constrained',sharex=True)
fig.suptitle('Green Bank  ·  blc26  ·  gleiche Filter für Ziel und Referenz',weight='bold',fontsize=14)
for ax,sub,title in [(a,'','Abschnitt 3, Fortsetzung'),(b,'fourth/','Abschnitt 4')]:
    records=rows(sub+'events.csv')
    blocks=read(sub+'coverage.json')['blocks']
    for role,colour,label in [('ON',blue,'Ziel'),('OFF',orange,'Referenz')]:
        x=[sum(r['exceeds']=='True' for r in records if r['role']==role and r['window_id'].startswith(f'C26-b{k}-')) for k in blocks]
        ax.plot(blocks,x,color=colour,label=label,lw=1.5,marker='o',ms=4)
    for k in range(64):
        if k not in blocks:
            ax.axvspan(k-.5,k+.5,color='#E6ECF0',lw=0)
    ax.set(title=title,ylabel='Treffer je 96 Tests',xlim=(-.5,63.5),ylim=(0,22))
    ax.set_xticks(np.arange(0,64,4))
    ax.grid(axis='y',color='#DAE4EA')
    ax.legend(loc='upper right',ncol=2,frameon=False)
b.set_xlabel('Blocknummer  ·  grau = in diesem Lauf nicht gewertet')
save(fig,'blocks.png')
