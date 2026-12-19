import sys, cv2, numpy as np
d=sys.argv[1]; night='--night' in sys.argv
mini=cv2.imread(d+'/mini.png',cv2.IMREAD_UNCHANGED); hi=cv2.imread(d+'/hires.png',cv2.IMREAD_UNCHANGED)
H,W=mini.shape[:2]
ma=mini[...,3].astype(np.float32)/255; ha=hi[...,3].astype(np.float32)/255
# minimap patches with no ground detail (filler on unfinished ground) count as holes (flat.py)
ma=np.where(cv2.imread(d+'/flat.png',0)>0,0,ma).astype(np.float32)
land=np.maximum(ma,(ha>0.5).astype(np.float32))
Hc=np.load(d+'/heights.npy'); WT=np.load(d+'/water.npy'); TE=np.load(d+'/tedge.npy')
def nfield(c,seed):
    g=np.random.default_rng(seed).random((H*c//W+2,c+2)).astype(np.float32)
    return cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)-0.5
# the coast and the lakes are the game's own water (ADT liquids); where there is no terrain, the map art's land
hasT=~np.isnan(Hc)
land=np.where(hasT,(WT==0).astype(np.float32),(land>0.5).astype(np.float32)).astype(np.float32)
# slivers one or two pixels wide where a terrain tile's water data stops short (a line out at sea): drop them
_o=cv2.morphologyEx(land,cv2.MORPH_OPEN,np.ones((11,11),np.uint8)); land=np.where(hasT&(land>_o)&((Hc<-20)|(np.abs(Hc)<0.01)),0,land).astype(np.float32); del _o
# open sea: water joined to the outside
sea=(land<0.5).astype(np.uint8); ff=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(sea,ff,(0,0),2); ocean=(sea==2); del sea,ff
inland=(land<0.5)&~ocean
inland=cv2.erode(inland.astype(np.uint8),np.ones((2,2),np.uint8)).astype(bool)
# where the game's terrain simply stops (straight tile edges), eat into the land by a ragged amount
near=cv2.dilate(TE,np.ones((31,31),np.uint8)).astype(bool)
dl=cv2.distanceTransform((~ocean).astype(np.uint8),cv2.DIST_L2,5)
er=nfield(W//30,51)+0.5*nfield(W//8,52)+0.25*nfield(W//3,53)
cut=np.clip((dl-np.clip(11*er+2,0,None))/2.5,0,1)
land=np.where(near&~inland,np.minimum(land,cut),land).astype(np.float32)
del dl,er,cut,near
land=np.maximum(land,inland.astype(np.float32))   # lakes are drawn on the land layer, as water
land=cv2.GaussianBlur(land,(0,0),0.8)
inl=cv2.GaussianBlur(inland.astype(np.float32),(0,0),0.8)
del Hc,WT,TE,hasT,ocean
# pull-push fill of minimap colour into holes
def pushpull(rgb,a):
    levels=[];c=rgb*a[...,None];w=a.copy()
    while min(w.shape)>8:
        levels.append((c,w)); c=cv2.resize(c,(c.shape[1]//2,c.shape[0]//2),interpolation=cv2.INTER_AREA); w=cv2.resize(w,(w.shape[1]//2,w.shape[0]//2),interpolation=cv2.INTER_AREA)
    f=c/np.maximum(w,1e-6)[...,None]
    for c,w in reversed(levels):
        up=cv2.resize(f,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_LINEAR)
        ww=np.clip(w*4,0,1)[...,None]; f=(c/np.maximum(w,1e-6)[...,None])*ww+up*(1-ww)
    return f
rgb=mini[...,:3].astype(np.float32)/255
# the holes: Blizzard's own zone art there, recoloured to the minimap's colours around it (a local linear fit
# per channel, guided by the zone art's brightness), plus the minimap's fine detail cloned in from nearby ground
hl=cv2.cvtColor(hi[...,:3],cv2.COLOR_BGR2GRAY).astype(np.float32)/255
valid=(ma>0.98); vf=valid.astype(np.float32); Rb=(61,61)
box=lambda a:cv2.boxFilter(a,-1,Rb,normalize=False)
ws=box(vf)+1e-3; mg=box(vf*hl)/ws; vg=box(vf*hl*hl)/ws-mg*mg
ok=(ws>300).astype(np.float32)
fill=np.zeros_like(rgb)
for c in range(3):
    t=rgb[...,c]; mt=box(vf*t)/ws; cv=box(vf*hl*t)/ws-mg*mt
    a=cv/(vg+0.004); b=mt-a*mg
    ab=pushpull(np.dstack([a,b,np.zeros_like(a)]),ok)
    fill[...,c]=ab[...,0]*hl+ab[...,1]
    del t,mt,cv,a,b,ab
del ws,mg,vg,ok
fill=np.clip(fill,0,1)
# small holes inside the minimap (Blackrock Mountain's peak, cut-outs): the world map art there carries lettering and a
# different palette, so fill them from the surrounding minimap ground instead (not from lava), with a tight edge
_hh=(ma<=0.8).astype(np.uint8); _n,_lab,_st,_=cv2.connectedComponentsWithStats(_hh,connectivity=8)
_Hn=np.isnan(np.load(d+'/heights.npy'))
_touch=np.zeros(_n,bool); _touch[np.unique(_lab[_Hn])]=True; _touch[0]=True
_int=(~_touch)&(_st[:,4]<40000)&(_st[:,4]>30)
INT=_int[_lab]
_lv=cv2.imread(d+'/lava.png',0)>0
_okc=((ma>0.8)&~cv2.dilate(_lv.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)&(rgb.max(2)<0.75)).astype(np.float32)
_pp=pushpull(rgb,_okc)
_INTd=cv2.GaussianBlur(cv2.dilate(INT.astype(np.uint8),np.ones((9,9),np.uint8)).astype(np.float32),(0,0),2)[...,None]
fill=fill*(1-_INTd)+_pp*_INTd
del _hh,_lab,_Hn,_pp,_okc
# fine texture: real minimap detail quilted in from nearby ground of a similar colour and steepness (quilt.py)
q=np.load(d+'/qdet.npy').astype(np.float32)
holes=np.clip(fill+1.3*q,0,1)
import os
if os.path.exists(d+'/island.png'):   # our own painted islands (islands.py): their colour guide instead of a fit
    ig=cv2.imread(d+'/island.png',cv2.IMREAD_UNCHANGED); ia=ig[...,3:4]>0
    holes=np.where(ia,np.clip(ig[...,:3].astype(np.float32)/255+0.9*q,0,1),holes); del ig,ia
del q
del valid,vf,fill,hl
def fbm(shape,cells,seed,octs=4):
    r=np.random.default_rng(seed); h,w=shape; out=np.zeros(shape,np.float32); a=1.0; tot=0
    for o in range(octs):
        c=cells*2**o; g=r.random((h*c//w+2,c+2)).astype(np.float32)
        out+=a*cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC); tot+=a; a*=0.5
    return out/tot-0.5
nz=fbm((H,W),W//40,11)               # ~40 px features
_h=cv2.morphologyEx((ma<=0.8).astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))   # only real holes, not specks
_h=np.where(ma<0.05,1,_h).astype(np.uint8)
_hx=np.where(INT,0,_h).astype(np.uint8)
din=cv2.distanceTransform((1-_hx).astype(np.uint8),cv2.DIST_L2,5)
dini=cv2.distanceTransform((1-INT).astype(np.uint8),cv2.DIST_L2,5)
mas=np.minimum(np.clip((din+nz*34-9)/8,0,1),np.clip((dini+nz*4-1.5)/3,0,1))
a3=mas[...,None]; base=rgb*a3+holes*(1-a3)
cv2.imwrite(d+'/mas.png',(mas*255).astype(np.uint8))
del nz,din,mas,a3,holes
# 2) straight seams between zones: move only the broad colour, by a wavy offset, and keep the fine detail in place
dxn=fbm((H,W),W//60,21)*16; dyn=fbm((H,W),W//60,22)*16
yy0,xx0=np.mgrid[0:H,0:W].astype(np.float32)
C=cv2.GaussianBlur(base,(0,0),4)
Cw=cv2.remap(C,xx0+dxn,yy0+dyn,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
base=np.clip(base-C+Cw,0,1)
del C,Cw,dxn,dyn,xx0,yy0
# grade: a little less saturated, warmer, lifted
lab=cv2.cvtColor(np.clip(base,0,1),cv2.COLOR_BGR2LAB)
L=lab[...,0]/100
Lb=cv2.GaussianBlur(L,(0,0),5)
# real relief from the game's own heights (WDL, 33-yard grid), lit from the upper left
Hy=np.load(d+'/heights.npy'); Hy=np.nan_to_num(Hy,nan=-50.0); Hy=np.maximum(Hy,-50)
Hy=cv2.GaussianBlur(Hy,(0,0),1.5)
px=533.333/35.8*(3006/W)          # yards a pixel
Z=float(__import__('os').environ.get('TVZ','2.2'))
gx=cv2.Sobel(Hy,cv2.CV_32F,1,0,ksize=3)/(8*px)*Z; gy=cv2.Sobel(Hy,cv2.CV_32F,0,1,ksize=3)/(8*px)*Z
lx,ly,lz=-0.5,-0.5,0.707
nrm=np.sqrt(gx*gx+gy*gy+1)
lam=(-gx*lx-gy*ly+lz)/nrm
shade=np.clip(0.3+0.75*np.clip(lam/lz,0,None)**1.2,0.45,1.25)
L2=np.clip((L+0.35*(L-Lb))*shade*1.02+0.04,0,1)
lab[...,0]=L2*100; lab[...,1]*=0.82; lab[...,2]=lab[...,2]*0.85+5
land_rgb=cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
del lab,L,Lb,Hy,gx,gy,nrm,lam,shade,L2,base
# sea
dist=cv2.distanceTransform((land<0.5).astype(np.uint8),cv2.DIST_L2,5)
S=W/3006
def ramp(t,cols,stops):
    out=np.zeros(t.shape+(3,),np.float32)
    for i in range(3): out[...,i]=np.interp(t,stops,[c[i] for c in cols])
    return out
hexes=['#8fcfc4','#4fb0aa','#1f7a80','#12505c','#0b3340','#07202b']
cols=[tuple(int(x[j:j+2],16)/255 for j in (5,3,1)) for x in hexes]  # BGR
t=dist/S  # map units from shore
sea=ramp(t,cols,[0,1.2,5,16,45,140])
rng=np.random.default_rng(3)
n=cv2.resize(rng.random((H//64+1,W//64+1)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
n2=cv2.resize(rng.random((H//16+1,W//16+1)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
sea*= (0.88+0.18*n+0.06*n2)[...,None]
# land shadow on the sea, down and right
sh=cv2.GaussianBlur(land,(0,0),6*S); sh=np.roll(np.roll(sh,int(3*S),0),int(3*S),1)
sea*= (1-0.45*sh*(t>0.5))[...,None]
# vignette
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); v=((xx/W-.5)**2+(yy/H-.5)**2)
sea*= (1-0.55*v)[...,None]
# inland water: the game's own lakes and rivers
wm=inl
wd=cv2.distanceTransform((wm<0.5).astype(np.uint8),cv2.DIST_L2,5)
wcol=ramp(np.clip(cv2.distanceTransform((wm>0.5).astype(np.uint8),cv2.DIST_L2,5)/S,0,20),[tuple(int(x[j:j+2],16)/255 for j in (5,3,1)) for x in ['#3f8f8c','#2a737a','#1d5a66','#164a57']],[0,1,4,12])*(0.85+0.15*n)[...,None]
land_rgb=land_rgb*(1-wm[...,None])+wcol*wm[...,None]
cv2.imwrite(d+'/wm.png',(np.clip(wm*land,0,1)*255).astype(np.uint8))
out=land_rgb*land[...,None]+sea*(1-land[...,None])
if night:
    out=out*np.array([0.78,0.58,0.46],np.float32)  # BGR: blue night
cv2.imwrite(d+('/tv-night.png' if night else '/tv.png'),np.clip(out*255,0,255).astype(np.uint8))
