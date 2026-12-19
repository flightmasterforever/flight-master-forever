# water mask for boat icons: the repainted far map (tv.png, 3 px a map unit) -> 1 px a map unit, 1-bit PNG, base64 into
# gdata.js as G.water. Water = the map's teal (blue and green well above red)
import cv2,numpy as np,io,base64,sys
from PIL import Image
tv=cv2.imread(sys.argv[1] if len(sys.argv)>1 else '/tmp/mock/tv.png').astype(np.int16)
B,G,R=tv[...,0],tv[...,1],tv[...,2]
w=(((B>R+20)&(G>R+5)).astype(np.uint8))*255
w=cv2.morphologyEx(w,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
s=cv2.resize(w,(w.shape[1]//3,w.shape[0]//3),interpolation=cv2.INTER_AREA)>127
b=io.BytesIO(); Image.fromarray(s.astype(np.uint8)*255).convert('1').save(b,'PNG',optimize=True)
print(base64.b64encode(b.getvalue()).decode())
