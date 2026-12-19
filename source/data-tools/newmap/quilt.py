# fine ground texture for the minimap's holes: patches of real minimap detail, picked from nearby ground of a
# similar colour and steepness, blended with soft overlaps (writes /tmp/mock/qdet.npy, float16 HxWx3 detail)
import cv2, numpy as np, sys
D='/tmp/mock'
m=cv2.imread(D+'/mini.png',cv2.IMREAD_UNCHANGED); H,W=m.shape[:2]
rgb=m[...,:3].astype(np.float32)/255; valid=(m[...,3]>250)&(cv2.imread(D+'/flat.png',0)==0)
Hc=np.load(D+'/heights.npy'); hasT=~np.isnan(Hc)
hi=cv2.imread(D+'/hires.png',cv2.IMREAD_UNCHANGED); land=hasT|(hi[...,3]>128); del hi
# steepness from the game heights (yards per pixel), smoothed
h0=np.where(hasT,Hc,0).astype(np.float32)
gx=cv2.Sobel(h0,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(h0,cv2.CV_32F,0,1,ksize=3)/8
slope=cv2.GaussianBlur(np.sqrt(gx*gx+gy*gy),(0,0),6); del gx,gy,h0
slope=np.clip(slope,0,6)
# colour detail of the minimap
bl=cv2.GaussianBlur(rgb,(0,0),4)
_lum=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY); _ld=_lum-cv2.GaussianBlur(_lum,(0,0),4)
det=np.where(valid[...,None],np.repeat(_ld[...,None],3,2),0).astype(np.float16)   # brightness only: no colour fringes
_hsv=cv2.cvtColor(rgb,cv2.COLOR_BGR2HSV); vivid=((_hsv[...,1]>0.55)&(_hsv[...,2]>0.25)).astype(np.uint8); del _hsv,_lum,_ld   # lava, water, glowing bits
lab=cv2.cvtColor(bl,cv2.COLOR_BGR2Lab)   # L 0-100
del rgb
# smooth colour expected in the holes (pull-push of the surrounding minimap colour)
def pushpull(img,a):
    levels=[];c=img*a[...,None];w=a.copy()
    while min(w.shape)>8:
        levels.append((c,w)); c=cv2.resize(c,(c.shape[1]//2,c.shape[0]//2),interpolation=cv2.INTER_AREA); w=cv2.resize(w,(w.shape[1]//2,w.shape[0]//2),interpolation=cv2.INTER_AREA)
    f=c/np.maximum(w,1e-6)[...,None]
    for c,w in reversed(levels):
        up=cv2.resize(f,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_LINEAR)
        ww=np.clip(w*4,0,1)[...,None]; f=(c/np.maximum(w,1e-6)[...,None])*ww+up*(1-ww)
    return f
S=4; labS=cv2.resize(lab,(W//S,H//S),interpolation=cv2.INTER_AREA); vS=cv2.resize(valid.astype(np.float32),(W//S,H//S),interpolation=cv2.INTER_AREA)
T=cv2.resize(pushpull(labS,(vS>0.99).astype(np.float32)),(W,H),interpolation=cv2.INTER_LINEAR)
import os
if os.path.exists(D+'/island.png'):
    ig=cv2.imread(D+'/island.png',cv2.IMREAD_UNCHANGED); ia=ig[...,3]>0
    il=cv2.cvtColor(cv2.GaussianBlur(ig[...,:3].astype(np.float32)/255,(0,0),4),cv2.COLOR_BGR2Lab)
    T[ia]=il[ia]; del ig,il,ia
# donors: fully valid blocks
B=64; st=24; half=B//2
vi=cv2.integral(valid.astype(np.uint8))
def bsum(I,y,x): return I[y+B,x+B]-I[y,x+B]-I[y+B,x]+I[y,x]
ys,xs=np.mgrid[0:H-B:st,0:W-B:st]; ys=ys.ravel(); xs=xs.ravel()
ok=bsum(vi,ys,xs)==B*B; dy,dx=ys[ok],xs[ok]
dl=lab[dy+half,dx+half]; ds=slope[dy+half,dx+half]
ea=cv2.integral(np.abs(det.astype(np.float32)).sum(2)); de=bsum(ea,dy,dx)/(B*B)
vv=cv2.integral(vivid); dv=bsum(vv,dy,dx)/(B*B)
calm=(de<np.percentile(de,80))&(dv<0.01); dy,dx,dl,ds,de=dy[calm],dx[calm],dl[calm],ds[calm],de[calm]
print('donors',len(dy))
# targets: blocks touching holes
hole=(~valid)&land
hi_=cv2.integral(hole.astype(np.uint8))
T_=40; ty,tx=np.mgrid[0:H-B:T_,0:W-B:T_]; ty=ty.ravel(); tx=tx.ravel()
sel=bsum(hi_,ty,tx)>0; ty,tx=ty[sel],tx[sel]; print('targets',len(ty))
win=np.outer(np.hanning(B+2)[1:-1],np.hanning(B+2)[1:-1]).astype(np.float32)+1e-3
picks=[]
acc=np.zeros((H,W,3),np.float32); wac=np.zeros((H,W),np.float32)
rng=np.random.default_rng(7)
for y,x in zip(ty,tx):
    tl=T[y+half,x+half]; tsl=slope[y+half,x+half]
    d2=(dy-y)**2+(dx-x)**2
    near=d2<900**2
    if near.sum()<20: near=d2<2500**2
    idx=np.nonzero(near)[0]
    c=np.sqrt(((dl[idx]-tl)**2*[1,1.5,1.5]).sum(1))+6*np.abs(ds[idx]-tsl)+np.sqrt(d2[idx])/300+200*de[idx]
    k=idx[np.argsort(c)[:6]]; k=k[rng.integers(len(k))]
    picks.append((y,x,dy[k],dx[k]))
    p=det[dy[k]:dy[k]+B,dx[k]:dx[k]+B].astype(np.float32)
    acc[y:y+B,x:x+B]+=p*win[...,None]; wac[y:y+B,x:x+B]+=win
q=(acc/np.maximum(wac,1e-6)[...,None])*hole[...,None]
np.save(D+'/qblocks.npy',np.array(picks,np.int32)); np.save(D+'/qdet.npy',q.astype(np.float16)); print('done')
