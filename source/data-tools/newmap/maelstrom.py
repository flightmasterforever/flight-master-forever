# The Maelstrom, made here from random noise (no outside art). The site uses style D at TWIST=1.8:
#   TWIST=1.8 python3 maelstrom.py D ../../../docs/tv/maelstrom1.webp 3072 outer
#   TWIST=1.8 python3 maelstrom.py D ../../../docs/tv/maelstrom2.webp 1536 inner
# python3 maelstrom.py <style A|B|C|D> <out.webp> <N px> <layer outer|inner>
# The whirlpool is a shaded funnel (lit from the same side as the map's hills), with foam streaks that follow the
# spiral flow, vary in width and break up into flecks, a churned lighter ring, and a dark eye.
import sys,numpy as np,cv2
from PIL import Image
sty,out,N,layer=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4]
rng=np.random.default_rng(11 if layer=='outer' else 23)
c=(N-1)/2; yy,xx=np.mgrid[0:N,0:N].astype(np.float32); dx,dy=(xx-c)/c,(yy-c)/c; del yy,xx
r=np.sqrt(dx*dx+dy*dy)+1e-4; th=np.arctan2(dy,dx)
R0=1.0 if layer=='outer' else 0.5        # inner layer covers the middle half of the outer one (same radius scale)
rr=r*R0                                    # radius in outer-layer units (1 = rim of the whole Maelstrom)
import os
twist=float(os.environ.get('TWIST','1.8')); TW1,TW2,TW3=int(os.environ.get('TW1','40')),int(os.environ.get('TW2','90')),int(os.environ.get('TW3','200'))
def warp(n,s): return cv2.resize(rng.standard_normal((n,n)).astype(np.float32),(N,N),interpolation=cv2.INTER_CUBIC)*s
u=(th/(2*np.pi)+twist*np.log(rr)/(2*np.pi)+warp(7,0.006)+warp(19,0.002))%1.0
lr=np.clip((np.log(rr)+4.6)/4.6,0,1)      # 0 near the eye, 1 at the rim
def streaks(cu,cr,along,sharp,seed):
    # foam bands that run ALONG the spiral arms: fine around (cu cells), long down the arm (cr cells, blurred)
    g=np.random.default_rng(seed).random((cr,cu)).astype(np.float32); g=np.concatenate([g,g[:,:4]],1)
    S=16; T=cv2.resize(g,((cu+4)*S,cr*S),interpolation=cv2.INTER_CUBIC)[:,:cu*S]
    T=cv2.GaussianBlur(T,(0,0),sigmaX=1.6,sigmaY=along*S)
    T=(T-T.mean())/(T.std()+1e-6)
    v=cv2.remap(T,(u*cu*S).astype(np.float32),(lr*(cr*S-1)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    return v
s1=streaks(TW1,14,1.2,1,1); s2=streaks(TW2,30,1.0,1,2); s3=streaks(TW3,60,0.8,1,3); br=streaks(160,24,0.25,1,4)
flow=0.5*s1+0.35*s2+0.25*s3
foam=np.clip((flow-0.35)/0.8,0,1)**1.3
foam*=np.clip(0.55+0.6*br,0,1)                         # breaks up into flecks and dashes
fine=np.clip((s3-1.2)/0.8,0,1)*0.5                     # thin bright threads
foam=np.clip(foam+fine*np.clip(0.4+br,0,1),0,1)
# funnel: depth grows toward the eye; streak ridges add a little relief
fun=-(np.clip(1-rr,0,1)**2.2)*1.0 - 0.9*np.exp(-(rr/0.09)**2)
h=fun*60+flow*float(os.environ.get("RELIEF","0.6"))*np.clip(rr/0.2,0,1)
gy,gx=np.gradient(cv2.GaussianBlur(h,(0,0),1.2*N/1024)); 
L=np.array([-0.6,-0.6,0.53]); nx,ny=-gx*N/300,-gy*N/300; nl=np.sqrt(nx*nx+ny*ny+1)
shade=(nx*L[0]+ny*L[1]+L[2])/nl/ L[2]                  # 1 on flat water
shade=np.clip(shade,0.5,1.6)
# colours (RGB 0..1): the map's sea at the rim, darker and greener down the funnel
sea=np.array([0.05,0.20,0.25]); deep=np.array([0.01,0.05,0.07]); churn=np.array([0.16,0.40,0.42])
fc=np.array([0.86,0.95,0.93])
t=np.clip(1-rr,0,1)
col=sea[None,None]*(1-t[...,None])+deep[None,None]*t[...,None]
ring=np.exp(-((rr-0.42)/0.22)**2)                      # churned, lighter ring of broken water
col=col*(1-0.55*ring[...,None])+churn*0.55*ring[...,None]
eye=np.exp(-(rr/0.10)**2)
if sty=='C':                                           # a faint green glow rising from the eye
    glow=np.array([0.20,0.75,0.55]); g=np.exp(-(rr/0.22)**2)
    col=col*(1-0.7*g[...,None])+glow*0.7*g[...,None]
if sty=='D':                                           # A + a softer green glow deep in the funnel
    glow=np.array([0.14,0.62,0.48]); g=np.exp(-(rr/0.18)**2)*0.62
    col=col*(1-g[...,None])+glow*g[...,None]
col=col*shade[...,None]
col=col*(1-0.85*eye[...,None])
fade=np.clip((1-rr)/0.30,0,1)**1.2
inner=np.clip((rr-0.03)/0.10,0,1)
fa=foam*fade*inner*(0.55+0.45*np.clip(shade,0,1.3))
if sty=='B':                                           # stormier: whitecaps and spray mist round the rim
    caps=np.clip((streaks(300,90,0.15,1,7)-1.6)/0.7,0,1)*np.exp(-((rr-0.85)/0.18)**2)
    mist=np.clip(0.5+0.5*warp(10,1),0,1)*np.exp(-((rr-0.6)/0.3)**2)*0.10
    fa=np.clip(fa*1.15+caps*0.9,0,1)
    col=col*(1-mist[...,None])+fc*mist[...,None]
col=col*(1-fa[...,None])+fc*fa[...,None]
# alpha: solid inside, melts into the map's sea at the rim
a=np.clip((1-rr)/0.38,0,1)**1.1
a=np.clip(np.maximum(a,fa),0,1)
if layer=='inner':                                     # the inner layer fades out before its own edge
    a=a*np.clip((1-r)/0.35,0,1)
rgba=np.dstack([np.clip(col,0,1),a])
im=(rgba*255+.5).astype(np.uint8)
Image.fromarray(im).save(out,lossless=True,quality=100,method=4)
