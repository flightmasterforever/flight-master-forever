import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
src,out,pre=sys.argv[1:4]
im=Image.open(src).convert('RGB');W,H=im.size;T=1024
import os;os.makedirs(out,exist_ok=True)
for r in range((H+T-1)//T):
  for c in range((W+T-1)//T):
    im.crop((c*T,r*T,min(W,(c+1)*T),min(H,(r+1)*T))).save(f'{out}/{pre}_{r}_{c}.webp',lossless=True,quality=80)
print(W,H)
