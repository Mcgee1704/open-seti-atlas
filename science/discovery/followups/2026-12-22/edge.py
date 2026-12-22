"""Supply one missing adjacent comparison without extending the surveyed area."""
from observe import OUT,ROOT,read,write,file_digest,survey,ResilientArchive
import numpy as np
from pathlib import Path
import sys
cache=ROOT/'edge'
cache.mkdir(exist_ok=True)
survey.BLOCKS=(47,)
survey.CENTERS=(264192,)
survey.fetch.ArchiveFile=ResilientArchive
s,m=survey.get((read(OUT/'sources.json')[0],cache,'C26'))
assert s=='0045' and m['header']==read(ROOT/'headers.json')[s]
x=np.load(cache/'0045-47.npy',allow_pickle=False)
assert file_digest(x[0])==m['windows']['C26-b47-f264192']['sha256']
base=OUT/'edge'
base.mkdir(exist_ok=True)
write(base/'samples.json',{s:m})
