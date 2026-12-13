"""Show pilot and holdout ranks without pooling the two experiments."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from figures import plt,save
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--dir',type=Path,required=True);o=a.parse_args();d=o.dir
    fig,axes=plt.subplots(1,2,figsize=(10,3.8),sharey=True,layout='constrained')
    for ax,(source,title) in zip(axes,[('survey-ata-events.csv','First 6 pointings'),('ata-holdout-events.csv','35 reserved pointings')]):
        with (d/source).open() as fp:rows=[r for r in csv.DictReader(fp) if r['target_beam']=='0']
        x=np.arange(-480,481,12);y=np.array([max(float(r['margin']) for r in rows if int(r['anchor_offset_bins'])==n) for n in x]);center=y[len(y)//2];rank=int(sum(y>=center))
        ax.scatter(x*1.9073486328125,y,s=17,color='#347a85');ax.scatter([0],[center],marker='D',s=75,color='#ca681e');ax.axhline(center,color='#ca681e',ls=':',lw=.8);ax.set_title(f'{title} · rank {rank}/81');ax.set_xlabel('Offset from GBT frequency (Hz)');ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Best target-minus-reference score');fig.suptitle('Independent ATA test at 7354.906588 MHz',size=15)
    save(fig,d/'pilot-holdout.png')
