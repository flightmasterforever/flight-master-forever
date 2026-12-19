# Zephras Isle in the new look, from the island's raw game minimap (Map 2991) + its terrain files:
# close tiles (preview/zephras/*.webp, 512 px, lossless) and the far sprite (isle-baked.webp) with glow and shadow.
import json,cv2,numpy as np,glob,os
from PIL import Image
g=json.load(open('/tmp/ot/isleg.json')); ix,iy,iw,ih=g['isle']
C0,R0,NC,NR=25,22,9,8; T=512; U=35.877; NS=T/U
XA=1323.9+(C0-27)*U; YA=365.8+(R0-23)*U          # map units of the raw canvas origin
raw=np.zeros((NR*T,NC*T,3),np.uint8); have=np.zeros((NR,NC),bool)
for f in glob.glob('/tmp/wago/mm2991/map*.blp'):
    c,r=map(int,os.path.basename(f)[3:-4].split('_'))
    im=Image.open(f).convert('RGB')
    if im.size!=(T,T): im=im.resize((T,T),Image.BICUBIC)
    raw[(r-R0)*T:(r-R0+1)*T,(c-C0)*T:(c-C0+1)*T]=np.array(im)[...,::-1]; have[r-R0,c-C0]=True
ch,cw=raw.shape[:2]
# island = everything not joined to the black sky
gray=cv2.cvtColor(raw,cv2.COLOR_BGR2GRAY)
lit=(gray>=40).astype(np.uint8)
ff=np.pad(1-lit,1,constant_values=1); msk=np.zeros((ch+4,cw+4),np.uint8)
cv2.floodFill(ff,msk,(0,0),2); sky=(ff[1:-1,1:-1]==2)
isl=(~sky).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(isl,8); keep=st[:,4]>=40; keep[0]=False; isl=keep[l].astype(np.uint8)
# terrain: heights and water on the raw canvas (ADT grid = 128 cells per tile, same tiles)
Tz=np.load('/tmp/ot/isle_terrain.npz')
Wt=Tz['W'][R0*128:(R0+NR)*128,C0*128:(C0+NC)*128]; Lv=Tz['L'][R0*128:(R0+NR)*128,C0*128:(C0+NC)*128]
Hv=Tz['H'][R0*128:(R0+NR)*128+1,C0*128:(C0+NC)*128+1].astype(np.float32)
Lz=np.where(Wt>0,Lv,-1e4).astype(np.float32); Lz=np.where(Wt>0,Lz,cv2.dilate(Lz,np.ones((3,3),np.uint8)))
yy,xx=np.mgrid[0:ch,0:cw].astype(np.float32); gc=(xx+.5)/4; gr=(yy+.5)/4; del yy,xx
Hp=cv2.remap(Hv,gc,gr,cv2.INTER_LINEAR)
Lp=cv2.remap(Lz,gc-.5,gr-.5,cv2.INTER_NEAREST)
Wp=cv2.remap((Wt>0).astype(np.float32),gc-.5,gr-.5,cv2.INTER_LINEAR); del gc,gr
# flat olive ground at sea level under the floating island: minimap filler, not the island
low=((Hp<20)&(isl>0)).astype(np.uint8)
oliv=(raw[...,0]<40)&(raw[...,1]>55)&(raw[...,2]>50)
n,l,st,_=cv2.connectedComponentsWithStats(low,8)
fr=np.bincount(l.ravel(),weights=oliv.ravel(),minlength=n)/np.maximum(st[:,4],1)
drop=fr>0.5; drop[0]=False; isl[drop[l]]=0; print('dropped olive px',int(drop[l].sum()))
n,l,st,_=cv2.connectedComponentsWithStats(isl,8); keep=st[:,4]>=40; keep[0]=False; isl=keep[l].astype(np.uint8)
# lakes from the game water: level above the ground
lake=((Lp-Hp>0)&(Wp>0.01)&(isl>0)).astype(np.uint8)
lake=cv2.morphologyEx(lake,cv2.MORPH_OPEN,np.ones((5,5),np.uint8))
n,l,st,_=cv2.connectedComponentsWithStats(lake,8); lk=st[:,4]>=300; lk[0]=False; lake=lk[l].astype(np.uint8)
depth=np.clip(Lp-Hp,0,None)
# lake colour: shallow edge to deep, from real depth and distance to shore, with soft noise
d=cv2.distanceTransform(lake,cv2.DIST_L2,5)/NS
t=np.clip(np.maximum(d/2.5,depth/12.0),0,1); t=np.where(lake>0,t,0)[...,None]
sh=np.array([136,140,61],np.float32); dp=np.array([104,98,36],np.float32)
rng=np.random.default_rng(3); nz=cv2.resize(cv2.GaussianBlur(rng.standard_normal((ch//4,cw//4)).astype(np.float32),(0,0),3),(cw,ch)); nz/=nz.std()+1e-6
wc=(sh*(1-t)+dp*t)*(1+0.04*nz[...,None])
# keep the minimap's own detail (reflections, shore lines) as a faint luminance texture on the water
lum=gray.astype(np.float32); lm=cv2.GaussianBlur(lum,(0,0),6); wc=wc+np.clip((lum-lm)*0.35,-12,12)[...,None]
# bridges and piers over the water: minimap pixels clearly brighter than its dark water, with crisp edges
lab=cv2.cvtColor(raw,cv2.COLOR_BGR2LAB)
sob=cv2.magnitude(cv2.Sobel(lum,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(lum,cv2.CV_32F,0,1,ksize=3))
sobm=cv2.dilate((sob>60).astype(np.uint8),np.ones((5,5),np.uint8))
st_=((lake>0)&(gray>85)&(sobm>0)&(lab[...,2]>=122)).astype(np.uint8)
st_=cv2.morphologyEx(st_,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
n,l,st,_=cv2.connectedComponentsWithStats(st_,8); kk=st[:,4]>=200; kk[0]=False; st_=kk[l].astype(np.uint8)
print('structure px over water',int(st_.sum()))
cv2.imwrite('/tmp/ot/isle2/struct.png',(st_*255).astype(np.uint8))
lake_draw=lake*(1-st_)
lf=cv2.GaussianBlur(lake_draw.astype(np.float32),(0,0),1.5)[...,None]
out=np.clip(raw.astype(np.float32)*(1-lf)+wc*lf,0,255).astype(np.uint8); del wc,lf,t,d,nz
alpha=cv2.GaussianBlur(isl.astype(np.float32),(0,0),1.2)
np.save('/tmp/ot/isle2/alpha.npy',alpha); cv2.imwrite('/tmp/ot/isle2/out.png',out)
# close tiles
zone=lambda c,r:(281.836+(c-27)*96.072,28.146+(r-23)*96.072)
mini=[]; os.makedirs('/tmp/ot/isle2/zephras',exist_ok=True)
for r in range(NR):
    for c in range(NC):
        a=alpha[r*T:(r+1)*T,c*T:(c+1)*T]
        if a.max()<0.05 or (a>0.05).sum()<30: continue
        tile=np.dstack([out[r*T:(r+1)*T,c*T:(c+1)*T],np.clip(a*255+.5,0,255).astype(np.uint8)])
        nm=f'zephras/{c+C0}_{r+R0}.webp'
        Image.fromarray(tile[...,[2,1,0,3]]).save('/tmp/ot/isle2/'+nm,lossless=True,quality=100,method=6)
        px,py=zone(c+C0,r+R0); mini.append([nm,round(px,3),round(py,3),96.072,96.072])
json.dump(mini,open('/tmp/ot/isle2/mini.json','w')); print('tiles',len(mini))
# far sprite at S=8 px/unit over the page's box (x-.3w, y-.3h, 1.6w x 1.7h)
X0,Y0,Wd,Hd=ix-.3*iw,iy-.3*ih,1.6*iw,1.7*ih; S=8.0; sw,shh=int(round(Wd*S)),int(round(Hd*S))
f=S/NS; M=np.float32([[f,0,(XA-X0)*S],[0,f,(YA-Y0)*S]])
small=cv2.resize(np.dstack([out.astype(np.float32)*alpha[...,None],alpha]),None,fx=f,fy=f,interpolation=cv2.INTER_AREA)
M2=np.float32([[1,0,(XA-X0)*S],[0,1,(YA-Y0)*S]])
pre=cv2.warpAffine(small,M2,(sw,shh),flags=cv2.INTER_LINEAR,borderValue=0)
a=pre[...,3]; col=pre[...,:3]/np.maximum(a[...,None],1e-4)
isS=(a>0.5).astype(np.uint8)
dout=cv2.distanceTransform(1-isS,cv2.DIST_L2,5)/S
# glow only around real ground, not round thin tethers: use the island opened
body=cv2.morphologyEx(isS,cv2.MORPH_OPEN,np.ones((7,7),np.uint8))
dob=cv2.distanceTransform(1-body,cv2.DIST_L2,5)/S
glow=np.exp(-dob/2.2)*(1-a); a_glow=np.clip(glow*0.75,0,1)
shadow=cv2.GaussianBlur(np.roll(np.roll(body.astype(np.float32),int(4*S),0),int(2*S),1),(0,0),3*S)*0.45
gcol=np.array([175,182,88],np.float32)
A_out=a_glow+shadow*(1-a_glow)
alp=a+(1-a)*A_out
C=(col*a[...,None]+(1-a[...,None])*gcol*a_glow[...,None])/np.maximum(alp[...,None],1e-4)
res=np.dstack([np.clip(C,0,255),np.clip(alp*255,0,255)]).astype(np.uint8)
cv2.imwrite('/tmp/ot/isle2/isle-baked.png',res)
Image.fromarray(res[...,[2,1,0,3]]).save('/tmp/ot/isle2/isle-baked.webp',lossless=True,quality=100,method=6)
bg=np.full(res.shape[:2]+(3,),(70,60,18),np.float32); prev=(res[...,:3]*(res[...,3:]/255.)+bg*(1-res[...,3:]/255.)).astype(np.uint8)
cv2.imwrite('/tmp/ot/isle2/prev.jpg',cv2.resize(prev,None,fx=0.35,fy=0.35,interpolation=cv2.INTER_AREA))
print(res.shape, int(lake.sum()))
