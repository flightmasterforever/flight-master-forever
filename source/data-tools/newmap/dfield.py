# low-frequency colour shift from the game minimap to the painted map, in Lab, on the S=3 grid (seamless across tiles)
import numpy as np, cv2
D='/tmp/mock'
tv=cv2.imread(D+'/tv.png'); m=cv2.imread(D+'/mini.png',cv2.IMREAD_UNCHANGED)
a=((m[...,3]>200)&(cv2.imread(D+'/flat.png',0)==0)).astype(np.float32)
def lab(x): return cv2.cvtColor(x,cv2.COLOR_BGR2LAB).astype(np.float32)
def nblur(x,w,s):
    num=cv2.GaussianBlur(x*w[...,None],(0,0),s); den=cv2.GaussianBlur(w,(0,0),s)
    return num/np.maximum(den,1e-3)[...,None], den
S=2.0
mt,den=nblur(lab(m[...,:3]),a,S); tt,_=nblur(lab(tv),a,S)
d=(tt-mt)*(den>0.05)[...,None]
lo=cv2.GaussianBlur(d[...,0],(0,0),6); d[...,0]=lo+0.3*(d[...,0]-lo)   # keep the painted tone, soften its hill shading on top of the minimap's own
np.save(D+'/dfield.npy',d.astype(np.float16))
print(np.percentile(d[a>0],[1,50,99],axis=0))
