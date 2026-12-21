import numpy as np, cv2, sys
W,H=1503,1002; rng=np.random.default_rng(7)
n=np.zeros((H,W),np.float32)
for s,a in [(8,1),(16,.5),(32,.25),(64,.12),(128,.06)]:
    g=rng.random((H*s//W+2,s+2)).astype(np.float32); n+=a*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)
n=(n-n.min())/(n.max()-n.min())
c=np.clip((n-0.56)/0.2,0,1)**1.4
c=cv2.GaussianBlur(c,(0,0),1.5)
sh=np.roll(np.roll(c,9,0),12,1)
out=np.zeros((H,W,4),np.float32)
# shadow first (dark), then cloud (white) on top
a_sh=0.35*sh; a_c=0.85*c
col=np.ones(3,np.float32)*0.97
A=a_c+a_sh*(1-a_c)
rgb=(col*a_c[...,None]+0*a_sh[...,None]*(1-a_c[...,None]))/np.maximum(A,1e-4)[...,None]
# the clouds thin out toward the picture's edges, unevenly, so no straight edge shows where the sea goes on past the sheet
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); e=np.minimum(np.minimum(xx,W-1-xx),np.minimum(yy,H-1-yy))
g=cv2.resize(np.random.default_rng(5).random((H//45+2,W//45+2)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
e=np.clip((e-90*g)/110,0,1)
A=A*e*e*(3-2*e)
out[...,:3]=rgb[...,::-1]; out[...,3]=A
cv2.imwrite(sys.argv[1],(np.clip(out,0,1)*255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,101])
