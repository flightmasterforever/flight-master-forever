# the game's minimap tiles carry a thin line along their edges; over water the close tiles kept it (it looks like a
# crisp structure), so the tiles meet in a faint grid across lakes and sea. Over water only, the outer D pixels of each
# edge take the colour of the pixel just inside them. python3 fixedges.py <dir> <D> [names...]
import sys,os,cv2,numpy as np
from PIL import Image
d=sys.argv[1]; D=int(sys.argv[2]); names=sys.argv[3:] or sorted(f for f in os.listdir(d) if f.endswith('.webp'))
def teal(p): p=p.astype(np.int16); return (p[...,0]>p[...,2]+20)&(p[...,1]>p[...,2]+5)
ch=0
for f in names:
    im=cv2.imread(os.path.join(d,f)); o=im.copy(); n=im.shape[0]
    for side in range(4):
        a=np.rot90(im,side)  # view: fix the top rows of a
        ref=a[D+1].copy(); ok=teal(ref)&teal(a[D+3])
        for r in range(D+1):
            diff=np.abs(a[r].astype(np.int16)-ref.astype(np.int16)).sum(1)
            m=ok&(diff>10)
            a[r][m]=ref[m]
        im=np.ascontiguousarray(np.rot90(a,-side))
    if (im!=o).any():
        ch+=1; Image.fromarray(im[...,::-1]).save(os.path.join(d,f),lossless=True,quality=100,method=4)
print('changed',ch,'of',len(names))
