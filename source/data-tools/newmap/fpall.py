import json,numpy as np,cv2,sys,os
sys.path.insert(0,'/tmp/scripts'); from fp import world_tris, fit
from concurrent.futures import ProcessPoolExecutor
TS=533.3333; N=512
import re
S=[r for r in json.load(open('/tmp/wago/sel.json')) if not re.search(r'wreck|sunken|apocalypse|md_cave|mushroomden|pylon|azrclassicalelfruin|classicalelftemple',r.get('name') or '',re.I)]
WL=re.compile(r'dock|pier|bridge|boardwalk|wharf|harbor|span|walkway|ramp|platform|transportship|passengership|ship_ud|pirateship|railing|plank|pylon|beam|redridgedocks',re.I)
def tris_for(r):
    W=world_tris(r,(1,2,0)); W=W[W[...,2].max(1)>r['lv']-0.3]
    return r['p'],W,bool(WL.search(r.get('name') or ''))
def run():
    tiles={}
    for r in S:
        p,W,wl=tris_for(r)
        if not len(W): continue
        col=W[...,0]/TS; row=W[...,1]/TS
        for a in range(int(col.min()),int(col.max())+1):
            for b in range(int(row.min()),int(row.max())+1):
                sel=(col.max(1)>=a)&(col.min(1)<=a+1)&(row.max(1)>=b)&(row.min(1)<=b+1)
                if sel.any(): tiles.setdefault((p,a,b),[]).append((np.stack([(col[sel]-a)*N,(row[sel]-b)*N],-1),wl,W[sel][...,2].min(1)>r['lv']+0.4))
    for (p,a,b),L in tiles.items():
        m=np.zeros((N,N),np.uint8); h=np.zeros((N,N),np.uint8)
        for pts,wl,up in L:
            for t,u in zip(pts,up):
                tt=np.round(t*16).astype(np.int32); cv2.fillConvexPoly(m,tt,255,shift=4)
                if wl and u: cv2.fillConvexPoly(h,tt,255,shift=4)
        cv2.imwrite(f'/tmp/mock/fpm/{p}_{a}_{b}.png',m); cv2.imwrite(f'/tmp/mock/fpm/{p}_{a}_{b}_h.png',h)
    print(len(tiles),'tiles')
run()
