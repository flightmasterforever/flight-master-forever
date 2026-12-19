# install rebuilt close/mid tiles from SRC dirs, patch the far map, cut changed far tiles, list sheets
import cv2,numpy as np,json,math,os,shutil,sys
SC,SM=sys.argv[1],sys.argv[2]
F={'e':(35.87433578,1044.95158889,35.87055561,-482.37444603),'k':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
R='/home/user/repo/docs'
ch=[]
for f in sorted(os.listdir(SC)):
    a=cv2.imread(f'{R}/tvc/{f}'); b=cv2.imread(f'{SC}/{f}')
    if a is None or np.abs(a.astype(int)-b.astype(int)).max()>0: ch.append(f[:-5])
tv=cv2.imread('/tmp/mock/tv.png'); H,W=tv.shape[:2]; dt=set()
for t in ch:
    p,a,b=t.split('_'); a=int(a); b=int(b); ax,bx,ay,by=F[p]
    x0=(ax*a+bx)*3; y0=(ay*b+by)*3; x1=x0+ax*3; y1=y0+ay*3
    X0,Y0,X1,Y1=math.floor(x0),math.floor(y0),math.ceil(x1),math.ceil(y1); sz=(X1-X0,Y1-Y0)
    def small(im):
        w,h=int(round(x1-x0))*2,int(round(y1-y0))*2
        return cv2.warpAffine(cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA),np.float32([[(x1-x0)/w,0,x0-X0],[0,(y1-y0)/h,y0-Y0]]),sz,flags=cv2.INTER_LINEAR).astype(np.float32)
    o=cv2.imread(f'{R}/tvc/{t}.webp'); n=cv2.imread(f'{SC}/{t}.webp')
    dn=small(n)
    if o is not None:
        do=small(o); m=(np.abs(dn-do).max(2)>4).astype(np.uint8)
        if not m.any(): continue
        m=cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3),np.uint8)).astype(np.float32),(3,3),0)[...,None]
        tv[Y0:Y1,X0:X1]=np.clip(tv[Y0:Y1,X0:X1].astype(np.float32)*(1-m)+dn*m,0,255).astype(np.uint8)
    for r in range(Y0//1024,(Y1-1)//1024+1):
        for c in range(X0//1024,(X1-1)//1024+1): dt.add((r,c))
cv2.imwrite('/tmp/mock/tv.png',tv)
from PIL import Image
im=Image.fromarray(cv2.cvtColor(tv,cv2.COLOR_BGR2RGB)); T=1024; out=[]
for r,c in sorted(dt):
    f=f'd_{r}_{c}.webp'; im.crop((c*T,r*T,min(W,(c+1)*T),min(H,(r+1)*T))).save('/home/user/preview/tv/'+f,lossless=True,quality=80)
    shutil.copy('/home/user/preview/tv/'+f,f'{R}/tv/'+f); out.append(f)
S=set()
for t in ch:
    shutil.copy(f'{SC}/{t}.webp',f'{R}/tvc/{t}.webp'); shutil.copy(f'{SM}/{t}.webp',f'{R}/tvm/{t}.webp')
    p,a,b=t.split('_'); S.add(f'{p}_{int(a)//4}_{int(b)//4}')
json.dump(sorted(S),open('/tmp/ot/sheets.json','w')); json.dump(out,open('/tmp/ot/dchg3.json','w'))
print(len(ch),'tiles',len(S),'sheets',len(out),'far')
