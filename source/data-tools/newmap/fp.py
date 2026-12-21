import json,numpy as np,cv2,sys
sys.path.insert(0,'/tmp/scripts'); from wmogeo import wmo_tris
from m2geo import m2_tris
fit={'e':(35.87433578,1044.95158889,35.87055561,-482.37444603),'k':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
TS=533.3333
def world_tris(r,opt):
    s,k,mir=opt
    T=(m2_tris(r['id'])[0] if r['t']=='m2' else wmo_tris(r['id'])).copy()*r.get('sc',1.0)
    if mir: T[...,1]*=-1
    th=np.deg2rad(s*r['rot'][1]+k*90)
    c,si=np.cos(th),np.sin(th)
    X=T[...,0]*c-T[...,1]*si; Y=T[...,0]*si+T[...,1]*c; Z=T[...,2]
    px=r['pos'][0]-Y; pz=r['pos'][2]-X; h=r['pos'][1]+Z
    return np.stack([px,pz,h],-1)
def to_map(p,px,pz):
    ax,bx,ay,by=fit[p]; return ax*px/TS+bx, ay*pz/TS+by
def footprint(r,opt,tile,N=512,above=None):
    p,a,b=tile; ax,bx,ay,by=fit[p]; x0,y0=ax*a+bx,ay*b+by
    W=world_tris(r,opt)
    if above is not None:
        W=W[W[...,2].max(1)>above]
    mx,my=to_map(p,W[...,0],W[...,1])
    pts=np.stack([(mx-x0)/ax*N,(my-y0)/ay*N],-1)
    m=np.zeros((N,N),np.uint8)
    pts=pts[(pts[...,0].max(1)>-50)&(pts[...,0].min(1)<N+50)&(pts[...,1].max(1)>-50)&(pts[...,1].min(1)<N+50)]
    for t in pts: cv2.fillConvexPoly(m,np.round(t*16).astype(np.int32),1,shift=4)
    return m
OPTS=[(s,k,mir) for s in (1,-1) for k in range(4) for mir in (0,1)]
if __name__=='__main__':
    S=json.load(open('/tmp/wago/sel.json'))
    for wid,tiles in ((107922,None),(114117,None)):
        for r in [r for r in S if r['id']==wid]:
            col=r['pos'][0]/TS; row=r['pos'][2]/TS; tile=(r['p'],int(col),int(row))
            mm=cv2.imread(f'/home/user/repo/source/old-map/minimap/{tile[0]}_{tile[1]}_{tile[2]}.webp',cv2.IMREAD_UNCHANGED)
            if mm is None: print('no mini',tile); continue
            mm=cv2.resize(mm[...,:3],(512,512)); L=cv2.cvtColor(mm,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
            sc=[]
            for o in OPTS:
                f=footprint(r,o,tile,above=r['lv']-0.5)
                if f.sum()<20: sc.append((-1,o)); continue
                ring=cv2.dilate(f,np.ones((15,15),np.uint8))-f
                sc.append((float(L[f>0].mean()-L[ring>0].mean()),o))
            sc.sort(reverse=True); print(wid,tile,r['rot'],sc[:4])
