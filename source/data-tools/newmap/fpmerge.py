# final mask = earlier masks (keep wrecks etc. already reviewed) + new masks, minus models we now drop
import os,re,json,numpy as np,cv2,sys
sys.path.insert(0,'/tmp/scripts'); from fp import world_tris
TS=533.3333;N=512
A='/tmp/mock/fpm-v1';B='/tmp/mock/fpm'
DROP=re.compile(r'md_cave|mushroomden|pylon|azrclassicalelfruin|classicalelftemple',re.I)
drop={}
for r in json.load(open('/tmp/wago/sel.json')):
    if not DROP.search(r.get('name') or ''): continue
    W=world_tris(r,(1,2,0)); W=W[W[...,2].max(1)>r['lv']-0.3]
    if not len(W): continue
    col=W[...,0]/TS; row=W[...,1]/TS
    for a in range(int(col.min()),int(col.max())+1):
        for b in range(int(row.min()),int(row.max())+1):
            m=drop.setdefault((r['p'],a,b),np.zeros((N,N),np.uint8))
            for t in np.stack([(col-a)*N,(row-b)*N],-1): cv2.fillConvexPoly(m,np.round(t*16).astype(np.int32),255,shift=4)
for f in set(os.listdir(A))|set(os.listdir(B)):
    get=lambda d: cv2.imread(f'{d}/{f}',0) if os.path.exists(f'{d}/{f}') else np.zeros((N,N),np.uint8)
    m=np.maximum(get(A),get(B))
    k=f.replace('_h.png','').replace('.png','').split('_'); key=(k[0],int(k[1]),int(k[2]))
    if key in drop: m[cv2.dilate(drop[key],np.ones((3,3),np.uint8))>0]=0
    cv2.imwrite(f'{B}/{f}',m)
print(len(drop),'tiles with dropped models')
