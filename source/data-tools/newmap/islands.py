# the world map's islands that have no game terrain: our own painted islands (shape from Blizzard's world map land mask)
# writes heights (into heights.npy, backup heights-orig.npy) and a colour guide island.png (BGRA, alpha = island)
import cv2, numpy as np, os
from PIL import Image
D='/tmp/mock'
if not os.path.exists(D+'/heights-orig.npy'): os.rename(D+'/heights.npy',D+'/heights-orig.npy')
Hc=np.load(D+'/heights-orig.npy'); H,W=Hc.shape
m=cv2.imread(D+'/mini.png',cv2.IMREAD_UNCHANGED)[...,3]; hi=cv2.imread(D+'/hires.png',cv2.IMREAD_UNCHANGED)[...,3]
lm=np.array(Image.open('/home/user/repo/source/old-map/landmask.png'))[...,3]
lm=cv2.GaussianBlur(cv2.resize(lm,(W,H),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255,(0,0),6)
def fbm(cells,seed,octs=5):
    r=np.random.default_rng(seed); out=np.zeros((H,W),np.float32); a=1;t=0
    for o in range(octs):
        c=cells*2**o; g=r.random((H*c//W+2,c+2)).astype(np.float32)
        out+=a*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC); t+=a; a*=.5
    return out/t-.5
free=(m==0)&(hi<10)&np.isnan(Hc)
free=cv2.erode(free.astype(np.uint8),np.ones((41,41),np.uint8)).astype(bool)
# ragged coast: threshold the soft mask after adding noise
n1=fbm(W//60,3)
isl=((lm+0.6*n1+0.25*fbm(W//15,8,3))>0.5)&free
n,lab,st,_=cv2.connectedComponentsWithStats(isl.astype(np.uint8))
keep=np.zeros_like(isl)
for i in range(1,n):
    if st[i,4]>=400: keep|=lab==i
isl=keep; print('island px',isl.sum())
d=cv2.distanceTransform(isl.astype(np.uint8),cv2.DIST_L2,5)
n2,lab2=cv2.connectedComponents(isl.astype(np.uint8))
# a mountain spine along the middle (distance from the coast), ridges cut into it, gentle hills by the shore
dm=np.zeros_like(d)
for i in range(1,n2):
    k=lab2==i; dm[k]=d[k].max()
sp=np.where(isl,(d/np.maximum(dm,1))**1.4,0)
ri=1-np.abs(fbm(W//12,5,4)*2)
h=4+sp*(170+90*fbm(W//20,4,3))+sp*70*ri**2+18*(fbm(W//90,9,4)+.5)*np.clip(d/15,0,1)
h=cv2.GaussianBlur(h.astype(np.float32),(0,0),1.5)
Hn=np.where(isl,h,Hc).astype(np.float32); np.save(D+'/heights.npy',Hn)
# colour guide: sandy shore, green lowland, brown-grey rock on the heights
sand=np.array([124,160,174],np.float32)/255; green=np.array([40,82,72],np.float32)/255; forest=np.array([37,75,74],np.float32)/255
rock=np.array([70,88,104],np.float32)/255
hn=np.clip((h-80)/130,0,1)
gmix=np.clip(0.5+fbm(W//22,6)*3.5,0,1)[...,None]
col=green*(1-gmix)+forest*gmix
col=col*(1-hn[...,None]**1.5)+rock*hn[...,None]**1.5
sh=np.clip(1-(d-6+8*fbm(W//80,7))/10,0,1)[...,None]
col=col*(1-sh)+sand*sh
out=np.zeros((H,W,4),np.uint8); out[...,:3]=np.clip(col*255,0,255); out[...,3]=isl*255
cv2.imwrite(D+'/island.png',out)
