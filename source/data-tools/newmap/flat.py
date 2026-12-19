# minimap patches with no ground detail (filler the game paints on unfinished ground) -> /tmp/mock/flat.png
import cv2, numpy as np
D='/tmp/mock'
mini=cv2.imread(D+'/mini.png',cv2.IMREAD_UNCHANGED); H,W=mini.shape[:2]
l=cv2.resize(cv2.cvtColor(mini[...,:3],cv2.COLOR_BGR2GRAY),(W//2,H//2),interpolation=cv2.INTER_AREA).astype(np.float32)/255
d=l-cv2.GaussianBlur(l,(0,0),1); s=np.sqrt(cv2.GaussianBlur(d*d,(0,0),4))
a=cv2.resize(mini[...,3],(W//2,H//2),interpolation=cv2.INTER_AREA)>250
f=((s<0.012)&a).astype(np.uint8)
f=cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((9,9),np.uint8)); f=cv2.dilate(f,np.ones((7,7),np.uint8))
smooth=(s<0.02)
f=cv2.resize(f,(W,H),interpolation=cv2.INTER_NEAREST); smooth=cv2.resize(smooth.astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)
n,lab,st,_=cv2.connectedComponentsWithStats(cv2.erode(f,np.ones((15,15),np.uint8)))
for i in range(1,n):
    if st[i,4]<3000: continue
    x,y,w,h=st[i,:4]; X0=max(0,x-300); Y0=max(0,y-300); X1=min(W,x+w+300); Y1=min(H,y+h+300)
    yy,xx=np.where(lab[Y0:Y1,X0:X1]==i); sy,sx=yy[len(yy)//2],xx[len(xx)//2]
    bl=cv2.GaussianBlur(mini[Y0:Y1,X0:X1,:3],(0,0),4).copy()
    bl[smooth[Y0:Y1,X0:X1]==0]=(255,0,255)   # textured ground stops the fill
    mk=np.zeros((Y1-Y0+2,X1-X0+2),np.uint8)
    cv2.floodFill(bl,mk,(int(sx),int(sy)),0,(16,)*3,(16,)*3,cv2.FLOODFILL_MASK_ONLY|cv2.FLOODFILL_FIXED_RANGE|8|(255<<8))
    grown=(mk>0).sum(); ok=grown<=8*st[i,4]
    print(st[i],grown,'grow' if ok else 'core only')
    if ok: f[Y0:Y1,X0:X1]|=cv2.dilate(mk[1:-1,1:-1],np.ones((35,35),np.uint8))
f=(f>0).astype(np.uint8)*255
cv2.imwrite(D+'/flat.png',f); print('flat px',(f>0).sum())
