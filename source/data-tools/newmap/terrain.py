# terrain rasters in map pixels at S px a map unit, from the ADT grids: heights (yd), water (0 none, 1 inland, 2 ocean),
# and "edge" (1 where the game's terrain simply stops: near tiles with no terrain)
import sys, numpy as np, cv2
S=float(sys.argv[1]); out=sys.argv[2]
W,H=round(3006*S),round(2004*S)
fit={'ek':(35.87433578,1044.95158889,35.87055561,-482.37444603),'kal':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
Hm=np.full((H,W),np.nan,np.float32); Wm=np.zeros((H,W),np.uint8); Em=np.zeros((H,W),np.uint8)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
for f,(ax,bx,ay,by) in fit.items():
    z=np.load(f'/tmp/wago/{f}.npz'); G=z['H']; Wt=z['W']
    gx=((xx/S-bx)/ax*128).astype(np.float32); gy=((yy/S-by)/ay*128).astype(np.float32)
    have=~np.isnan(G)
    v=cv2.remap(np.where(have,G,0).astype(np.float32),gx,gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    hv=cv2.remap(have.astype(np.float32),gx,gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    Hm=np.where(hv>0.99,v,Hm)
    w=cv2.remap(Wt,gx-0.5,gy-0.5,cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    Wm=np.where(hv>0.5,w,Wm)
    # terrain that stops: no-terrain area (at tile resolution) grown a little, inside the continent's frame
    tile=cv2.resize(have[::128,::128].astype(np.uint8)[:64,:64],(64,64),interpolation=cv2.INTER_NEAREST)
    e=cv2.remap(1-tile,(gx/128).astype(np.float32),(gy/128).astype(np.float32),cv2.INTER_NEAREST,borderMode=cv2.BORDER_CONSTANT,borderValue=1)
    inside=((gx>=0)&(gx<8192)&(gy>=0)&(gy<8192))
    Em=np.where(inside,e,Em)
np.save(out+'/heights.npy',Hm); np.save(out+'/water.npy',Wm); np.save(out+'/tedge.npy',Em)
sm=lambda a:cv2.resize(a,(W//6,H//6),interpolation=cv2.INTER_AREA)
cv2.imwrite(out+'/water_s.png',sm((Wm*120).astype(np.uint8)))
print('ok',np.nanmin(Hm),np.nanmax(Hm))
