# close-zoom and mid-zoom tiles that match the repainted map exactly: the repainted map (S=3) as the base colour,
# plus the game minimap's fine detail and fine hill shading from the 4-yard terrain grid
import sys, os, json, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
D='/tmp/mock'; REPO='/home/user/repo/docs'; OUTC=os.environ.get('OUTC',REPO+'/tvc'); OUTM=os.environ.get('OUTM',REPO+'/tvm')
os.makedirs(OUTC,exist_ok=True); os.makedirs(OUTM,exist_ok=True)
S=3.0; N=512; Z=3.5; GAIN=float(os.environ.get('GAIN','1'))
Q=int(os.environ.get('WQ','92')); OBJT=float(os.environ.get('OBJT','3.5')); OBJA=int(os.environ.get('OBJA','40')); GROWT=float(os.environ.get('GROWT','2.5')); DEEPF=float(os.environ.get('DEEPF','0.6')); EDGEM=float(os.environ.get('EDGEM','55'))
fit={'e':('ek',35.87433578,1044.95158889,35.87055561,-482.37444603),'k':('kal',35.72337234,-558.80447295,35.72627924,-150.21686139)}
TV=MAS=WM=FL=NZ=TY=None; GR={}; QB=None; LAND=None; DF=None
def init():
    global TV,MAS,WM,GR,QB
    global RSEG,DOCKS
    gd=json.load(open(D+'/gdump.json')); P=gd['roads']['p']; E_=gd['roads']['e']
    RSEG=np.array([[P[2*E_[k]],P[2*E_[k]+1],P[2*E_[k+1]],P[2*E_[k+1]+1]] for k in range(0,len(E_),2)],np.float32)
    DOCKS=np.array([pt for t in gd['trans'] for pt in t[5]],np.float32)
    global DF
    QB=np.load(D+'/qblocks.npy'); DF=np.load(D+'/dfield.npy',mmap_mode='r')
    TV=cv2.imread(D+'/tv.png'); MAS=cv2.imread(D+'/mas.png',0); WM=cv2.imread(D+'/wm.png',0)
    for p,(f,*_) in fit.items():
        z=np.load(f'/tmp/wago/{f}2.npz'); Lx=z['L'].copy(); Lx[np.isin(z['T'],[7,1267,1268,1269,1347,1348,1349])]=np.nan   # lava and slime keep the minimap's own look
        GR[p]=(z['H'],z['W'],Lx)
    global WC
    WC=cv2.imread(D+'/wcol.png'); global FL
    FL=cv2.GaussianBlur(cv2.imread(D+'/flat.png',0),(0,0),4)
    global ZC
    ZC={p:np.load(D+f'/zonechunk_{p}.npy') for p in ('e','k')}
    global NZ, TY
    r=np.random.default_rng(5); NZ=np.zeros((1024,1024),np.float32); a=1.0
    for c in [8,16,32,64,128]:   # tileable value noise
        g=r.random((c,c)).astype(np.float32); g=np.tile(g,(3,3))
        NZ+=a*cv2.resize(g,(3072,3072),interpolation=cv2.INTER_CUBIC)[1024:2048,1024:2048]; a*=0.55
    NZ=(NZ-NZ.min())/(NZ.max()-NZ.min())
    TY={}
    for p,(f,*_) in fit.items():
        T=np.load(f'/tmp/wago/{f}2.npz')['T']; k=np.zeros(T.shape,np.uint8); k[np.isin(T,[7,1267])]=1; k[np.isin(T,[1268,1269,1347,1348,1349])]=2; TY[p]=k
def shade(h,ypx):
    gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/(8*ypx)*Z; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/(8*ypx)*Z
    lam=(0.5*gx+0.5*gy+0.707)/np.sqrt(gx*gx+gy*gy+1)
    return np.clip(0.3+0.75*np.clip(lam/0.707,0,None)**1.2,0.45,1.25)
def sample(img,x0,y0,w,h,interp=cv2.INTER_CUBIC):
    j=(np.arange(N,dtype=np.float32)+0.5)/N
    mx=np.tile((x0+j*w)*S-0.5,(N,1)); my=np.tile(((y0+j*h)*S-0.5)[:,None],(1,N))
    return cv2.remap(img,mx.astype(np.float32),my.astype(np.float32),interp,borderMode=cv2.BORDER_REFLECT)
def lowpass(a):   # what the S=3 map can hold of this tile
    k=max(2,round(N/(35.87*S)))
    s=cv2.resize(a,(N//k*1,N//k*1),interpolation=cv2.INTER_AREA) if False else cv2.resize(a,(round(35.87*S),round(35.87*S)),interpolation=cv2.INTER_AREA)
    return cv2.resize(s,(N,N),interpolation=cv2.INTER_CUBIC)
from functools import lru_cache
@lru_cache(maxsize=64)
def mdet(p,a,b):   # fine luminance detail of one game minimap tile (None where there is no picture)
    mp=f'{REPO}/../source/old-map/minimap/{p}_{a}_{b}.webp'
    if not os.path.exists(mp): return None
    m=cv2.imread(mp,cv2.IMREAD_UNCHANGED)
    if m.ndim==2: m=cv2.cvtColor(m,cv2.COLOR_GRAY2BGRA)
    if m.shape[2]==3: m=np.dstack([m,np.full(m.shape[:2],255,np.uint8)])
    if m.shape[:2]!=(N,N): m=cv2.resize(m,(N,N),interpolation=cv2.INTER_AREA)
    L=cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    return (L-lowpass(L))*(m[...,3]>250)
def qfine(p,x0,y0,w,h):
    # the minimap holes: the same ground patches quilt.py chose for the S=3 map, now at full minimap detail
    f,ax,bx,ay,by=fit[p]; B=64
    X0,Y0,X1,Y1=x0*S,y0*S,(x0+w)*S,(y0+h)*S
    sel=QB[(QB[:,1]<X1)&(QB[:,1]+B>X0)&(QB[:,0]<Y1)&(QB[:,0]+B>Y0)]
    if len(sel)==0: return None
    j=(np.arange(N,dtype=np.float32)+0.5)/N
    U=(x0+j*w)*S; V=(y0+j*h)*S          # tv pixel coords of tile columns / rows
    acc=np.zeros((N,N),np.float32); wac=np.zeros((N,N),np.float32)
    for ty,tx,dy,dx in sel:
        cu=(U-tx)/B; cv=(V-ty)/B
        iu=(cu>0)&(cu<1); iv=(cv>0)&(cv<1)
        if not iu.any() or not iv.any(): continue
        wv=np.sin(np.pi*np.clip(cv,0,1))**2; wu=np.sin(np.pi*np.clip(cu,0,1))**2
        wt=np.outer(wv,wu)+0
        # donor point in map units, then minimap tile + pixel
        mx=(U+(dx-tx))/S; my=(V+(dy-ty))/S
        fa=(mx-bx)/ax; fb=(my-by)/ay
        a0,a1=int(np.floor(fa[iu].min())),int(np.floor(fa[iu].max())); b0,b1=int(np.floor(fb[iv].min())),int(np.floor(fb[iv].max()))
        mos=np.zeros(((b1-b0+1)*N,(a1-a0+1)*N),np.float32); ok=np.zeros_like(mos)
        for bb in range(b0,b1+1):
            for aa in range(a0,a1+1):
                t=mdet(p,aa,bb)
                if t is not None: mos[(bb-b0)*N:(bb-b0+1)*N,(aa-a0)*N:(aa-a0+1)*N]=t; ok[(bb-b0)*N:(bb-b0+1)*N,(aa-a0)*N:(aa-a0+1)*N]=1
        px=np.tile(((fa-a0)*N-0.5).astype(np.float32),(N,1)); py=np.tile(((fb-b0)*N-0.5).astype(np.float32)[:,None],(1,N))
        d=cv2.remap(mos,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); o=cv2.remap(ok,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        wt=wt*o; acc+=d*wt; wac+=wt
    return acc/np.maximum(wac,1e-4)
def mtile(p,a,b):
    mp=f'{REPO}/../source/old-map/minimap/{p}_{a}_{b}.webp'
    if not os.path.exists(mp): return np.zeros((N,N,4),np.uint8)
    m=cv2.imread(mp,cv2.IMREAD_UNCHANGED)
    if m.ndim==2: m=cv2.cvtColor(m,cv2.COLOR_GRAY2BGRA)
    if m.shape[2]==3: m=np.dstack([m,np.full(m.shape[:2],255,np.uint8)])
    if m.shape[:2]!=(N,N): m=cv2.resize(m,(N,N),interpolation=cv2.INTER_AREA)
    return m
def seamwarp(p,a,b,m):
    # straight zone borders in the game minimap: near a border between two zones, bend the picture (detail and all)
    # along a wavy noise offset, so the border reads as a natural wavy edge; nothing moves away from the borders
    Z=ZC[p]; C=16; M=3
    r0,c0=b*C-M,a*C-M
    zc=np.full((C+2*M,C+2*M),-1,np.int32)
    rs,cs=max(r0,0),max(c0,0); re,ce=min(r0+C+2*M,Z.shape[0]),min(c0+C+2*M,Z.shape[1])
    zc[rs-r0:re-r0,cs-c0:ce-c0]=Z[rs:re,cs:ce]
    edge=np.zeros(zc.shape,bool)
    edge[:,1:]|=(zc[:,1:]!=zc[:,:-1])&(zc[:,1:]>0)&(zc[:,:-1]>0); edge[:,:-1]|=(zc[:,1:]!=zc[:,:-1])&(zc[:,1:]>0)&(zc[:,:-1]>0)
    edge[1:,:]|=(zc[1:,:]!=zc[:-1,:])&(zc[1:,:]>0)&(zc[:-1,:]>0); edge[:-1,:]|=(zc[1:,:]!=zc[:-1,:])&(zc[1:,:]>0)&(zc[:-1,:]>0)
    if not edge.any(): return m
    P=N//C   # 32 px a chunk
    # the border lines themselves, at pixel resolution, over the tile and a margin
    zp=cv2.resize(zc.astype(np.float32),(zc.shape[1]*P,zc.shape[0]*P),interpolation=cv2.INTER_NEAREST)
    bd=np.zeros(zp.shape,np.uint8)
    bd[:,1:]|=(zp[:,1:]!=zp[:,:-1]); bd[1:,:]|=(zp[1:,:]!=zp[:-1,:])
    bd&=(zp>0)
    if not bd.any(): return m
    dist=cv2.distanceTransform((1-bd).astype(np.uint8),cv2.DIST_L2,5)[M*P:M*P+N,M*P:M*P+N]
    w=np.clip(1-dist/56,0,1); w=w*w*(3-2*w)
    if w.max()<0.01: return m
    big=np.zeros((3*N,3*N,4),np.uint8)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            big[(dy+1)*N:(dy+2)*N,(dx+1)*N:(dx+2)*N]=m if (dx==0 and dy==0) else mtile(p,a+dx,b+dy)
    j=np.arange(N)
    X=((a*N+j)//2)%1024; Y=((b*N+j)//2)%1024
    nx=NZ[np.ix_(Y,X)]-0.5; ny=NZ[np.ix_((Y+511)%1024,(X+257)%1024)]-0.5
    amp=40.0
    gx=np.tile(j.astype(np.float32),(N,1))+N+nx*amp*2*w; gy=np.tile(j.astype(np.float32)[:,None],(1,N))+N+ny*amp*2*w
    return cv2.remap(big,gx.astype(np.float32),gy.astype(np.float32),cv2.INTER_CUBIC)
def one(job):
    p,a,b=job; f,ax,bx,ay,by=fit[p]; G,Wt,LV=GR[p]
    x0,y0=ax*a+bx,ay*b+by
    hv=G[b*128:b*128+129,a*128:a*128+129]
    if hv.shape!=(129,129) or np.isnan(hv).all(): return None
    U=sample(TV,x0,y0,ax,ay).astype(np.float32)/255
    out=U.copy()
    land=1-cv2.resize(np.clip(Wt[b*128:b*128+128,a*128:a*128+128],0,1).astype(np.float32),(N,N),interpolation=cv2.INTER_LINEAR)
    # fine hills: the 4-yard terrain's shading, over what the S=3 map already has
    if not np.isnan(hv).any():
        hf=cv2.resize(hv,(N,N),interpolation=cv2.INTER_CUBIC)
        sf=shade(cv2.GaussianBlur(hf,(0,0),1.0),533.333/N); sl=lowpass(sf)
        out*= (1+np.clip(sf/np.maximum(sl,0.2)-1,-0.45,0.45)*land)[...,None]  # kept for holes only (blended out below)
    # the game's own shoreline: water surface level against the 4-yard terrain, at full tile resolution
    FW=None
    if not np.isnan(hv).any():
        M_=4; r0,c0=b*128-M_,a*128-M_
        Lc=np.full((128+2*M_,128+2*M_),np.nan,np.float32)
        rs,cs=max(r0,0),max(c0,0); re,ce=min(r0+128+2*M_,LV.shape[0]),min(c0+128+2*M_,LV.shape[1])
        Lc[rs-r0:re-r0,cs-c0:ce-c0]=LV[rs:re,cs:ce]
        if np.isfinite(Lc).any():
            have=np.isfinite(Lc); lg=np.where(have,Lc,-1e4).astype(np.float32)
            lg=np.where(have,lg,cv2.dilate(lg,np.ones((5,5),np.uint8)))   # carry the level into the dry cells next to water
            # cells -> pixels (cell centers at (i+0.5)*4 px)
            j=(np.arange(N,dtype=np.float32)+0.5)/N*128+M_-0.5
            lf=cv2.remap(lg,np.tile(j,(N,1)),np.tile(j[:,None],(1,N)),cv2.INTER_LINEAR)
            hf0=cv2.resize(hv,(N,N),interpolation=cv2.INTER_CUBIC) if False else cv2.remap(hv,np.tile((np.arange(N,dtype=np.float32)+0.5)/N*128,(N,1)),np.tile(((np.arange(N,dtype=np.float32)+0.5)/N*128)[:,None],(1,N)),cv2.INTER_CUBIC)
            dep=lf-hf0
            FW=np.clip(dep*1.5+0.5,0,1)*(lf>-1e3)
            if FW.max()==0: FW=None
    # the minimap's own fine detail, where the game has a minimap picture
    mp=f'{REPO}/../source/old-map/minimap/{p}_{a}_{b}.webp'
    if os.path.exists(mp):
        m=cv2.imread(mp,cv2.IMREAD_UNCHANGED)
        if m.ndim==2: m=cv2.cvtColor(m,cv2.COLOR_GRAY2BGRA)
        if m.shape[2]==3: m=np.dstack([m,np.full(m.shape[:2],255,np.uint8)])
        if m.shape[:2]!=(N,N): m=cv2.resize(m,(N,N),interpolation=cv2.INTER_AREA)
        m=seamwarp(p,a,b,m)
        L=cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)/255
        det=L-lowpass(L)
        al=np.clip((m[...,3].astype(np.float32)-170)/60,0,1)
        al=np.minimum(al,cv2.erode(al,np.ones((5,5),np.uint8)))
        # piers, bridges and boats drawn on the minimap over water: sharp bright detail where the game has water, keep it above our water
        OBJ=None; zz=None
        if FW is not None and os.environ.get('NOOBJ') is None:
            lab=cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2LAB).astype(np.float32)
            vd=(m[...,:3].max(2)>25)&(m[...,3]>0)  # the game drew something here (our cleanup alpha fades it over water, the colour is still there)
            vd=cv2.erode(vd.astype(np.uint8),np.ones((5,5),np.uint8))>0
            Lm=lab[...,0]; wat=(dep>0.6)&vd
            # how unlike the minimap's own water each pixel is (colour distance in units of the water's own spread, local mean)
            dw=((dep>1.5)&vd).astype(np.float32); sw=cv2.GaussianBlur(dw,(0,0),40)
            mu=np.dstack([cv2.GaussianBlur(lab[...,k]*dw,(0,0),40) for k in range(3)])/np.maximum(sw,1e-3)[...,None]
            if dw.sum()>300:
                sd=np.array([max(np.std(lab[...,k][dw>0]),3.0) for k in range(3)],np.float32)
            else: sd=np.array([8,4,4],np.float32)
            z=np.sqrt((((lab-mu)/sd)**2).sum(2)); z=np.where(sw>0.01,z,0); zz=z
            seed=((z>OBJT)&wat&(lab[...,0]>mu[...,0])).astype(np.uint8)
            if os.environ.get('ZDBG'): cv2.imwrite(f'/tmp/ot/z-{p}_{a}_{b}.png',np.dstack([np.clip(z*20,0,255),np.clip(np.maximum(dep,0)*40,0,255),wat*255]).astype(np.uint8)); print(p,a,b,'sd',sd,'wsum',dw.sum(),flush=True)
            grow=((z>GROWT)&(dep>0.2)&vd).astype(np.uint8)
            seed=cv2.morphologyEx(seed,cv2.MORPH_OPEN,np.ones((2,2),np.uint8))
            grow=cv2.morphologyEx(grow|seed,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
            # only where a traced road or a boat/zeppelin dock meets the water: piers and bridges the runs use
            sc=N/ax; rz=np.zeros((N,N),np.uint8)
            sel=(np.minimum(RSEG[:,0],RSEG[:,2])<x0+ax+5)&(np.maximum(RSEG[:,0],RSEG[:,2])>x0-5)&(np.minimum(RSEG[:,1],RSEG[:,3])<y0+ay+5)&(np.maximum(RSEG[:,1],RSEG[:,3])>y0-5)
            for x1,y1,x2,y2 in RSEG[sel]:
                cv2.line(rz,(int((x1-x0)*sc),int((y1-y0)*N/ay)),(int((x2-x0)*sc),int((y2-y0)*N/ay)),1,int(10*sc))
            for dx,dy in DOCKS:
                if x0-9<dx<x0+ax+9 and y0-9<dy<y0+ay+9: cv2.circle(rz,(int((dx-x0)*sc),int((dy-y0)*N/ay)),int(8*sc),1,-1)
            n_,lbl,st,_=cv2.connectedComponentsWithStats(grow,8)
            keep=np.zeros(n_,bool)
            if rz.any():
                hs=np.zeros(n_,bool); hs[np.unique(lbl[(seed>0)])]=True
                hr=np.zeros(n_,bool); hr[np.unique(lbl[(rz>0)&(grow>0)])]=True
                keep=hs&hr&(st[:,cv2.CC_STAT_AREA]>=OBJA)&(st[:,cv2.CC_STAT_AREA]<60000); keep[0]=False
                gm=cv2.magnitude(cv2.Sobel(Lm,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(Lm,cv2.CV_32F,0,1,ksize=3))
                for k in np.nonzero(keep)[0]:
                    cm=(lbl==k); bd=cm&~(cv2.erode(cm.astype(np.uint8),np.ones((3,3),np.uint8))>0)
                    df=float((dep[cm]>1.5).mean()); eg=float(gm[bd].mean()); zm=float(z[cm].mean())
                    if os.environ.get('CDBG'): print('COMP',p,a,b,k,int(st[k,cv2.CC_STAT_AREA]),round(df,2),round(eg,1),round(zm,1),st[k,:2].tolist(),flush=True)
                    bb=float(lab[...,2][cm].mean())
                    if df<DEEPF or eg<EDGEM or bb<122: keep[k]=False   # bluish pieces are the game's own water or streams, not structures
            ob=cv2.dilate(keep[lbl].astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32)
            if ob.any(): OBJ=cv2.GaussianBlur(ob,(0,0),0.7)
        # the game's own placed docks, bridges and buildings (model outlines from the map's placement files), wherever they stand over water
        fpf=f'/tmp/mock/fpm/{p}_{a}_{b}.png'
        if FW is not None and os.path.exists(fpf) and os.environ.get('NOFP') is None:
            fpm=(cv2.imread(fpf,0)>0)&(FW>0.05)
            fph=cv2.imread(fpf.replace('.png','_h.png'),0); fph=(fph>0)&(FW>0.05) if fph is not None else np.zeros_like(fpm)
            if fpm.any():
                vd2=(m[...,:3].max(2)>25)
                vd2=cv2.erode(vd2.astype(np.uint8),np.ones((3,3),np.uint8))>0
                _g=cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32); _mu=cv2.blur(_g,(15,15)); _sd=np.sqrt(np.maximum(cv2.blur(_g*_g,(15,15))-_mu*_mu,0))
                vd2&=~(cv2.dilate((_sd<2.0).astype(np.uint8),np.ones((5,5),np.uint8))>0)  # flat filler colour is not a picture
                # where the minimap has a picture, keep only what doesn't look like its own water; where it has none, draw only docks/bridges/ships standing clear of the water
                unl=((zz>1.5)&(cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2LAB)[...,2]>=124)&(cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2LAB)[...,1]>=122)) if zz is not None else np.ones_like(fpm)
                unl=cv2.morphologyEx(unl.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
                hole=fph&~vd2
                oth=cv2.morphologyEx((fpm&vd2&unl&~fph).astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
                n2,l2,s2,_=cv2.connectedComponentsWithStats(oth,8); k2=s2[:,cv2.CC_STAT_AREA]>=150; k2[0]=False
                fpm=k2[l2]|(fph&vd2)|hole
                if hole.any():
                    have=fph&vd2&unl
                    base=np.median(m[...,:3][have],0) if have.sum()>60 else np.array([60,100,140],np.float32)
                    if base.mean()<60: base=np.array([60,100,140],np.float32)
                    j=np.arange(N); nz=NZ[np.ix_((b*N+j)%1024,(a*N+j)%1024)]
                    edge=cv2.morphologyEx(fpm.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
                    col=np.clip(base[None,None,:]*(0.8+0.4*nz[...,None])*np.where(edge,0.6,1.0)[...,None],0,255)
                    m=m.copy(); m[...,:3]=np.where(hole[...,None],col,m[...,:3]).astype(np.uint8)
                ftf=f'/tmp/mock/fpt/{p}_{a}_{b}.png'
                if os.path.exists(ftf) and os.environ.get('NOTEX') is None:
                    rt=cv2.imread(ftf,cv2.IMREAD_UNCHANGED)
                    reg=(cv2.dilate((hole if os.environ.get('TEXHOLE') else (fph|hole)).astype(np.uint8),np.ones((3,3),np.uint8))>0) if os.environ.get('TEXFP') else np.ones_like(fph)
                    ra=(rt[...,3].astype(np.float32)/255)*reg*(FW>0.05)
                    if ra.any():
                        _n,_l,_s,_=cv2.connectedComponentsWithStats(cv2.dilate((ra>0.3).astype(np.uint8),np.ones((3,3),np.uint8)),8)
                        _k=_s[:,cv2.CC_STAT_AREA]>=int(os.environ.get('TEXMIN','90')); _k[0]=False; ra=ra*_k[_l]   # no lone floating sticks
                        m=m.copy(); m[...,:3]=(m[...,:3]*(1-ra[...,None])+rt[...,:3]*ra[...,None]).astype(np.uint8)
                        fpm=fpm|(ra>0.5)
                fo=cv2.GaussianBlur(fpm.astype(np.float32),(0,0),0.7)
                OBJ=fo if OBJ is None else np.maximum(OBJ,fo)
        # lava and slime: the game cuts them out of the minimap; keep its colour and give it our own moving-free texture
        lm=np.zeros((N,N),np.float32)
        kc=TY[p][b*128:b*128+128,a*128:a*128+128]
        if kc.any() and kc.shape==(128,128):
            kf=cv2.resize(kc,(N,N),interpolation=cv2.INTER_NEAREST)
            lm=cv2.GaussianBlur(cv2.dilate((kf>0).astype(np.float32),np.ones((5,5),np.uint8)),(0,0),2)*(m[...,:3].max(2)>20)
            al=np.maximum(al,lm)
            j=np.arange(N); X=((a*N+j)%1024); Y=((b*N+j)%1024)
            nz=NZ[np.ix_(Y,X)]
            col=m[...,:3].astype(np.float32)
            tex=np.clip(col*(0.55+0.9*nz[...,None])+np.where(nz>0.72,(nz-0.72)*500,0)[...,None]*np.array([0.2,0.75,1.0],np.float32)*(kf==1)[...,None],0,255)
            sl=(kf==2)[...,None]; tex=np.where(sl,np.clip(np.array([40,140,72],np.float32)*(0.7+0.5*nz[...,None])+np.where(nz>0.75,(nz-0.75)*160,0)[...,None]*np.array([0.3,1,0.5],np.float32),0,255),tex)
            m=m.copy(); m[...,:3]=np.where((kf>0)[...,None],tex,col).astype(np.uint8)
        wgt=cv2.GaussianBlur(al,(0,0),1.5)*(1-sample(FL,x0,y0,ax,ay,cv2.INTER_LINEAR).astype(np.float32)/255)
        if OBJ is not None: wgt=np.maximum(wgt,np.clip(OBJ,0,1))
        out*= (1+1.5*det*wgt)[...,None]
        # top quality: the game minimap itself, every pixel of its detail, shifted to the painted colours at low frequency
        X0=int(np.floor(x0*S))-4; Y0=int(np.floor(y0*S))-4; X1=int(np.ceil((x0+ax)*S))+5; Y1=int(np.ceil((y0+ay)*S))+5
        sub=np.zeros((Y1-Y0,X1-X0,3),np.float32); H_,W_=DF.shape[:2]
        ys,xs=max(Y0,0),max(X0,0); ye,xe=min(Y1,H_),min(X1,W_)
        sub[ys-Y0:ye-Y0,xs-X0:xe-X0]=DF[ys:ye,xs:xe].astype(np.float32)
        j=(np.arange(N,dtype=np.float32)+0.5)/N
        mx=np.tile((x0+j*ax)*S-0.5-X0,(N,1)).astype(np.float32); my=np.tile(((y0+j*ay)*S-0.5-Y0)[:,None],(1,N)).astype(np.float32)
        dl=cv2.remap(sub,mx,my,cv2.INTER_CUBIC)
        if 'lm' in dir(): dl=dl*(1-np.clip(lm,0,1))[...,None]
        if OBJ is not None: dl=dl*(1-np.clip(OBJ*1.5,0,1))[...,None]   # piers and bridges keep the minimap's own colors
        ml=cv2.cvtColor(m[...,:3],cv2.COLOR_BGR2LAB).astype(np.float32)+dl*GAIN
        mo=cv2.cvtColor(np.clip(ml,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR).astype(np.float32)/255
        out=out*(1-wgt[...,None])+mo*wgt[...,None]
    if FW is not None:
        wc=sample(WC,x0,y0,ax,ay,cv2.INTER_LINEAR).astype(np.float32)/255
        d=np.maximum(dep,0)
        wc=wc*(1+0.3*np.exp(-d/2.0))[...,None]  # a thin bright rim where the water is shallow
        if 'OBJ' in dir() and OBJ is not None: FW=FW*(1-np.clip(OBJ,0,1))
        out=out*(1-FW[...,None])+wc*FW[...,None]
    qf=qfine(p,x0,y0,ax,ay)
    if qf is not None:
        wh=(1-sample(MAS,x0,y0,ax,ay,cv2.INTER_LINEAR).astype(np.float32)/255)*(1-sample(WM,x0,y0,ax,ay,cv2.INTER_LINEAR).astype(np.float32)/255)*land
        out*= (1+3.0*qf*wh)[...,None]
    out=np.clip(out*255,0,255).astype(np.uint8)
    cv2.imwrite(f'{OUTC}/{p}_{a}_{b}.webp',out,[cv2.IMWRITE_WEBP_QUALITY,Q])
    cv2.imwrite(f'{OUTM}/{p}_{a}_{b}.webp',cv2.resize(out,(N//2,N//2),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_WEBP_QUALITY,Q])
    return [p,a,b,round(x0,3),round(y0,3),round(ax,3),round(ay,3)]
if __name__=='__main__':
    init()
    jobs=[]
    for p,(f,*_) in fit.items():
        G=GR[p][0]
        for b in range(64):
            for a in range(64):
                if not np.isnan(G[b*128+64,a*128+64]) or not np.isnan(G[b*128,a*128]): jobs.append((p,a,b))
    only=sys.argv[1] if len(sys.argv)>1 else None
    if only: jobs=[j for j in jobs if f'{j[0]}_{j[1]}_{j[2]}' in only.split(',')]
    print(len(jobs),flush=True)
    res=[]
    with ProcessPoolExecutor(4,initializer=init) as ex:
        for i,r in enumerate(ex.map(one,jobs,chunksize=8)):
            if r: res.append(r)
            if i%200==0: print(i,flush=True)
    if not only: json.dump(res,open(REPO+'/tvc/list.json','w'))
    print('done',len(res))
