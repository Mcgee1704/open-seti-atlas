"""Replot the selected ATA anchor and its frequency controls."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).parent
def read(n):
    with (p/'previous'/n).open() as fp:return list(csv.DictReader(fp))
visits=read('visit-profiles.csv')
controls=read('slope-controls.csv')
fig,axes=plt.subplots(1,2,figsize=(11,4.7),layout='constrained')
for beam,clr,label in [('0','#006881','Target'),('1','#B54512','Reversed')]:
    rows=[r for r in visits if r['beam']==beam]
    marker='o' if beam=='0' else 'x'
    axes[0].scatter([float(r['slope_hz_s']) for r in rows],[float(r['margin']) for r in rows],marker=marker,s=28,color=clr,alpha=.85,label=label)
    q=[r for r in controls if r['beam']==beam and r['mode']=='near']
    axes[1].scatter([int(r['offset_bins'])//12 for r in q],[float(r['maximum']) for r in q],s=22,marker=marker,color=clr,alpha=.85)
axes[0].axvline(-1.95,ls=':',color='#333333')
axes[0].set(xlabel='Best drift rate per visit (Hz/s)',ylabel='Best contrast',title='41 visits at the anchor')
axes[0].legend(frameon=False,loc='lower center',ncol=2)
axes[1].axvline(0,ls=':',color='#333333')
axes[1].set(xlabel='Offset from anchor (12-channel steps)',ylabel='Largest contrast across visits',title='Four slopes from −2.00 to −1.85 Hz/s')
for a in axes:
    a.grid(alpha=.14)
    a.set_ylim(bottom=0)
    for s in a.spines.values():s.set_visible(False)
fig.suptitle('7181.737666 MHz   ·   exploratory ATA comparison',weight='bold',color='#173545')
fig.savefig(p/'visits.png',dpi=150,bbox_inches='tight')
