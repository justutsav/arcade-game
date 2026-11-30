"""Read the HUD timer value and STAGE number for every frame stored by road_hudscan.py.
No glyph bitmaps are stored here: the templates are built at run time from the most frequent
binarised digit patterns in the scanned frames; the label order below was assigned by eye from
ASCII dumps of those patterns for THIS video (re-check the order if the video changes).
Writes CSV t,timer,stage to stdout.
usage: python3 -I road_hudread.py hud_0.npz [hud_1.npz ...] > hud.csv
"""
import sys, numpy as np
from collections import Counter
T=[];TM=[];ST=[]
for f in sys.argv[1:]:
    d=np.load(f); T+=list(d['t']); TM+=list(d['timer']); ST+=list(d['stage'])
T=np.array(T); TM=np.array(TM).astype(int); ST=np.array(ST).astype(int)
ym=(TM[...,0]>180)&(TM[...,1]>150)&(TM[...,2]<110)
wm=ST.min(3)>190
def templates(cells, labels):
    c=Counter(k.tobytes() for k in cells if k.sum()>3)
    top=[np.frombuffer(k,dtype=bool).reshape(cells[0].shape) for k,_ in c.most_common(len(labels))]
    return list(zip(labels, top))
def classify(k, tpl, maxd):
    if k.sum()<=3: return None
    best=min(((np.sum(k!=g),lab) for lab,g in tpl))
    return best[1] if best[0]<=maxd else -1
tcells=[m[4:16,a:b] for m in ym for a,b in ((6,14),(14,22))]
ttpl=templates(tcells,[3,4,2,1,5,6,7,0,9,8])
scells=[m[2:9,5:13] for m in wm]
stpl=templates(scells,[4,3,1,8,2,6,7,5,0,9])
print('t,timer,stage')
for i in range(len(T)):
    a=classify(ym[i,4:16,6:14],ttpl,6); b=classify(ym[i,4:16,14:22],ttpl,6)
    timer = None if b in (None,-1) or a==-1 else (b if a is None else a*10+b)
    u=classify(wm[i,2:9,5:13],stpl,5)
    tens = 1 if wm[i,2:9,0:2].sum()>=3 else 0
    stage = None if u in (None,-1) else tens*10+u
    print(f"{T[i]:.2f},{'' if timer is None else timer},{'' if stage is None else stage}")
