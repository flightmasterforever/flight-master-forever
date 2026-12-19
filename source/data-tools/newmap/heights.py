# height raster (yards) in map pixels at S px a map unit, from the continents' WDL files
import sys, numpy as np, cv2
sys.path.insert(0,'/tmp/scripts'); from wdl import read
S=float(sys.argv[1]); out=sys.argv[2]
W,H=round(3006*S),round(2004*S)
fit={'775970':(35.87433578,1044.95158889,35.87055561,-482.37444603),'782778':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
Hm=np.full((H,W),np.nan,np.float32)
for fid,(ax,bx,ay,by) in fit.items():
    t=read(f'/tmp/wago/{fid}.wdl')
    G=np.full((64*16+1,64*16+1),np.nan,np.float32)
    for (c,r),(o,i) in t.items(): G[r*16:r*16+17,c*16:c*16+17]=o
    # fill nan with a low sea floor so interpolation near coasts doesn't explode
    Gf=np.where(np.isnan(G),-200,G)
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    gx=((xx/S-bx)/ax*16).astype(np.float32); gy=((yy/S-by)/ay*16).astype(np.float32)
    v=cv2.remap(Gf,gx,gy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT,borderValue=np.nan)
    have=cv2.remap(np.where(np.isnan(G),0,1).astype(np.float32),gx,gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    Hm=np.where(have>0.5,v,Hm)
np.save(out,Hm)
v=np.nan_to_num(Hm,nan=-300); v=np.clip((v+300)/1500,0,1)
cv2.imwrite(out.replace('.npy','.jpg'),cv2.resize((v*255).astype(np.uint8),(W//6,H//6)))
