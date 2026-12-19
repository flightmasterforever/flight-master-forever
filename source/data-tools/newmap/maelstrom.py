import numpy as np, cv2, sys
# an original Maelstrom: spiral streaks of foam round a dark eye, made from random noise in spiral coordinates
N=int(sys.argv[2]) if len(sys.argv)>2 else 1536; out=sys.argv[1]; seed=int(sys.argv[3]) if len(sys.argv)>3 else 5
rng=np.random.default_rng(seed)
c=(N-1)/2; yy,xx=np.mgrid[0:N,0:N].astype(np.float32); dx,dy=(xx-c)/c,(yy-c)/c
r=np.sqrt(dx*dx+dy*dy)+1e-4; th=np.arctan2(dy,dx)
twist=2.6
w1=cv2.resize(rng.random((9,9)).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)
w2=cv2.resize(rng.random((25,25)).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)
u=(th/(2*np.pi)+twist*np.log(r)/(2*np.pi)+0.05*(w1-.5)+0.015*(w2-.5))%1.0          # spiral coordinate, 0..1 round
lr=np.clip((np.log(r)+5)/5,0,1)                         # 0 at the eye, 1 at the rim
def tex(cu,cr,sharp):
    g=rng.random((cr,cu)).astype(np.float32)
    g=np.concatenate([g,g[:,:3]],1)                    # wrap round
    T=cv2.resize(g,((cu+3)*32,cr*32),interpolation=cv2.INTER_CUBIC)[:, :cu*32]
    mx=(u*cu*32).astype(np.float32); my=(lr*(cr*32-1)).astype(np.float32)
    v=cv2.remap(T,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    return np.clip((v-0.5)*sharp+0.5,0,1)
v=0.45*tex(70,22,2.4)+0.35*tex(170,40,2.2)+0.2*tex(23,9,1.6)
v=np.clip((v-0.5)/0.35,0,1)**1.8
fade=np.clip((1-r)/0.35,0,1)**1.3                       # gone at the rim
inner=np.clip((r-0.05)/0.25,0,1)
foam=v*fade*inner
eye=np.clip(1-r/0.32,0,1)**1.4                           # dark eye
ring=np.exp(-((r-0.14)/0.07)**2)*0.6                     # bright churn round the eye
deep=np.array([0.10,0.07,0.03])                          # BGR
foamc=np.array([0.86,0.92,0.80])
tealc=np.array([0.62,0.55,0.18])
a_dark=np.clip(eye*0.9+0.35*fade*(1-r),0,1)
bowl=np.clip(1-r,0,1)**0.8*np.clip((r-0.12)/0.3,0,1)*0.55   # churned, lighter water
col=np.zeros((N,N,3),np.float32)+deep
col=col*(1-bowl[...,None])+tealc*bowl[...,None]
a_b=np.maximum(a_dark,bowl)
f=np.clip(foam*0.75+ring*inner*fade*v*0.6,0,1)
col=(col*a_b[...,None]*(1-f[...,None])+foamc*f[...,None])/np.maximum(a_b+f*(1-a_b),1e-4)[...,None]
a=np.clip(a_b+f*(1-a_b),0,1)
rgba=np.dstack([col,a]); rgba=cv2.GaussianBlur(rgba,(0,0),0.8)
cv2.imwrite(out,(np.clip(rgba,0,1)*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101])
