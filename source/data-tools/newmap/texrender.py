# top-down textured render of placed WMOs (ships, docks, bridges) into 512px tile images, z-buffered by world height
import json,re,struct,os,sys,numpy as np,cv2
from PIL import Image
sys.path.insert(0,'/tmp/scripts'); from wmogeo import chunks
from m2tex import m2_textured, quat_rot
DSET=json.load(open('/tmp/ot/dset.json'))
TS=533.3333; N=512; SS=3   # supersample
INFO=json.load(open('/tmp/wago/wmoinfo.json'))
TEXOK=set(int(x[:-4]) for x in os.listdir('/tmp/wago/tex') if x[0].isdigit() and x.endswith('.blp'))
_tc={}
def tex(fid):
    if fid not in _tc:
        f=f'/tmp/wago/tex/{fid}.blp'
        if fid not in TEXOK or not os.path.exists(f): _tc[fid]=None
        else:
            im=Image.open(f).convert('RGBA'); a=np.asarray(im)[...,[2,1,0,3]].copy(); _tc[fid]=a
    return _tc[fid]
_gc={}
def wmo_geo(wid):
    if wid in _gc: return _gc[wid]
    P=[];U=[];M=[]
    mats=INFO[str(wid)]['mats']
    for g in INFO[str(wid)]['groups']:
        f=f'/tmp/wago/grp/g{g}.bin'
        if not os.path.exists(f): continue
        b=open(f,'rb').read()
        for t,o,n in chunks(b):
            if t!='MOGP': continue
            V=I=PY=TV=None
            for t2,o2,n2 in chunks(b,o+68,o+n):
                if t2=='MOVT': V=np.frombuffer(b,np.float32,n2//4,o2).reshape(-1,3)
                elif t2=='MOVI': I=np.frombuffer(b,np.uint16,n2//2,o2).reshape(-1,3).astype(np.int64)
                elif t2=='MOPY': PY=np.frombuffer(b,np.uint8,n2,o2).reshape(-1,2)
                elif t2=='MOTV' and TV is None: TV=np.frombuffer(b,np.float32,n2//4,o2).reshape(-1,2)
            if V is None or I is None or PY is None or TV is None or len(PY)!=len(I): continue
            k=PY[:,1]!=0xFF; I=I[k]; mid=PY[k,1].astype(int)
            P.append(V[I]); U.append(TV[I]); M.append(np.array([mats[x] if x<len(mats) else 0 for x in mid]))
    r=(np.concatenate(P),np.concatenate(U),np.concatenate(M)) if P else None
    _gc[wid]=r; return r
_dc={}
def doodads(wid,ds):
    k=(wid,ds)
    if k in _dc: return _dc[k]
    b=open(f'/tmp/wago/wmo/{wid}.bin','rb').read(); C={}
    for t,o,n in chunks(b): C[t]=b[o:o+n]
    modi=struct.unpack_from(f"<{len(C.get('MODI',b''))//4}I",C.get('MODI',b'')) if 'MODI' in C else ()
    mods=C.get('MODS',b''); sets=[struct.unpack_from('<20sIII',mods,q*32)[1:3] for q in range(len(mods)//32)]
    modd=C.get('MODD',b''); use=set()
    for si in {0,ds}:
        if si<len(sets): use|=set(range(sets[si][0],sets[si][0]+sets[si][1]))
    P=[];U=[];M=[]
    for q in sorted(use):
        if q*40+40>len(modd): continue
        nm=struct.unpack_from('<I',modd,q*40)[0]&0xFFFFFF
        if nm>=len(modi): continue
        g=m2_textured(modi[nm])
        if g is None: continue
        pos=np.array(struct.unpack_from('<3f',modd,q*40+4)); qu=struct.unpack_from('<4f',modd,q*40+16); sc=struct.unpack_from('<f',modd,q*40+32)[0]
        R=quat_rot(qu)
        P.append(g[0]@R.T*sc+pos); U.append(g[1]); M.append(g[2])
    r=(np.concatenate(P),np.concatenate(U),np.concatenate(M)) if P else None
    _dc[k]=r; return r
def place(r,P):
    T=P.astype(np.float64)*r.get('sc',1.0)
    th=np.deg2rad(r['rot'][1]+180); c,s=np.cos(th),np.sin(th)
    X=T[...,0]*c-T[...,1]*s; Y=T[...,0]*s+T[...,1]*c; Z=T[...,2]
    return np.stack([r['pos'][0]-Y, r['pos'][2]-X, r['pos'][1]+Z],-1)
L=np.array([-0.4,-0.5,0.77]); L/=np.linalg.norm(L)
def raster(img,zb,tri,uv,tx,nl):
    # tri: 3x3 (px,py,z) in supersampled pixels
    x0=max(int(np.floor(tri[:,0].min())),0); x1=min(int(np.ceil(tri[:,0].max())),img.shape[1]-1)
    y0=max(int(np.floor(tri[:,1].min())),0); y1=min(int(np.ceil(tri[:,1].max())),img.shape[0]-1)
    if x1<x0 or y1<y0: return
    (ax,ay,az),(bx,by,bz),(cx,cy,cz)=tri
    d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
    if abs(d)<1e-9: return
    xs,ys=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
    w0=((by-cy)*(xs-cx)+(cx-bx)*(ys-cy))/d; w1=((cy-ay)*(xs-cx)+(ax-cx)*(ys-cy))/d; w2=1-w0-w1
    ins=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6)
    if not ins.any(): return
    z=w0*az+w1*bz+w2*cz
    sub=zb[y0:y1+1,x0:x1+1]; ok=ins&(z>sub)
    if not ok.any(): return
    u=w0*uv[0,0]+w1*uv[1,0]+w2*uv[2,0]; v=w0*uv[0,1]+w1*uv[1,1]+w2*uv[2,1]
    H,W=tx.shape[:2]; ti=((v*H).astype(np.int64)%H); tj=((u*W).astype(np.int64)%W)
    col=tx[ti,tj]
    ok&=col[...,3]>=110
    if not ok.any(): return
    sh=0.55+0.5*nl
    im=img[y0:y1+1,x0:x1+1]
    im[ok,:3]=np.clip(col[ok,:3]*sh,0,255); im[ok,3]=255; sub[ok]=z[ok]
SHIPDOCK=re.compile(r'transportship|passengership|ship_ud|pirateship|wreck|boat|ship|dock|pier|bridge|boardwalk|wharf|harbor|walkway|ramp|plank',re.I)
DROP=re.compile(r'apocalypse|md_cave|mushroomden|azrclassicalelfruin|classicalelftemple',re.I)
def run(only=None):
    S=[r for r in json.load(open('/tmp/wago/sel.json')) if SHIPDOCK.search(r.get('name') or '') and not DROP.search(r.get('name') or '') and 'pylon' not in (r.get('name') or '')]
    tiles={}
    for r in S:
        if r['t']=='m2':
            g=m2_textured(r['id'])
        else:
            g=wmo_geo(r['id']); dd=doodads(r['id'],DSET.get(str(r['uid']),0)) if os.environ.get('NODOOD') is None else None
            if g is not None and dd is not None: g=tuple(np.concatenate([x,y]) for x,y in zip(g,dd))
        if g is None: continue
        P,U,M=g; W=place(r,P)
        keep=W[...,2].max(1)>r['lv']-0.3
        W,U2,M2=W[keep],U[keep],M[keep]
        if not len(W): continue
        e1=W[:,1]-W[:,0]; e2=W[:,2]-W[:,0]; nrm=np.cross(e1,e2); nrm/=np.linalg.norm(nrm,axis=1,keepdims=True)+1e-9
        nl=np.abs(nrm@np.array([L[0],L[1],L[2]]))   # two-sided, world (x,y,height)
        col=W[...,0]/TS; row=W[...,1]/TS
        for a in range(int(col.min()),int(col.max())+1):
            for b in range(int(row.min()),int(row.max())+1):
                key=f"{r['p']}_{a}_{b}"
                if only and key not in only: continue
                sel=(col.max(1)>=a)&(col.min(1)<=a+1)&(row.max(1)>=b)&(row.min(1)<=b+1)
                if sel.any(): tiles.setdefault(key,[]).append((np.stack([(col[sel]-a)*N*SS,(row[sel]-b)*N*SS,W[sel][...,2]],-1),U2[sel],M2[sel],nl[sel]))
    os.makedirs('/tmp/mock/fpt',exist_ok=True); n=0
    for key,LL in tiles.items():
        img=np.zeros((N*SS,N*SS,4),np.float32); zb=np.full((N*SS,N*SS),-1e9)
        for tri,uv,mt,nl in LL:
            for t,u,m_,l in zip(tri,uv,mt,nl):
                tx=tex(int(m_))
                if tx is None: continue
                raster(img,zb,t,u,tx,l)
        if img[...,3].max()==0: continue
        # premultiplied downsample
        pm=img.copy(); pm[...,:3]*=pm[...,3:]/255
        sm=cv2.resize(pm,(N,N),interpolation=cv2.INTER_AREA); a_=sm[...,3:]
        out=np.concatenate([np.where(a_>0,sm[...,:3]*255/np.maximum(a_,1e-3),0),a_],-1)
        cv2.imwrite(f'/tmp/mock/fpt/{key}.png',np.clip(out,0,255).astype(np.uint8)); n+=1
    print(n,'tiles rendered')
if __name__=='__main__':
    run(set(sys.argv[1].split(',')) if len(sys.argv)>1 else None)
