import re,json,sys
from PIL import Image
import numpy as np
repo='/home/user/repo'; S=float(sys.argv[1]); out=sys.argv[2]
g=open(repo+'/source/src/gdata.js').read()
W,H=3006,2004
Wp,Hp=round(W*S),round(H*S)
land=Image.new('RGBA',(Wp,Hp))
for key in ['mini','isleMini']:
    mm=re.search(r'"%s":(\[\[.*?\]\])'%key,g)
    if not mm: continue
    if key=='isleMini': continue
    for t in json.loads(mm.group(1)):
        im=Image.open(repo+'/source/old-map/'+t[0]).convert('RGBA')
        x0,y0=round(t[1]*S),round(t[2]*S); x1,y1=round((t[1]+t[3])*S),round((t[2]+t[4])*S)
        im=im.resize((x1-x0,y1-y0),Image.LANCZOS)
        land.alpha_composite(im,(x0,y0))
hi=Image.new('RGBA',(Wp,Hp))
for t in json.loads(re.search(r'"hires3":(\[\[.*?\]\])',g).group(1)):
    im=Image.open(repo+'/source/old-map/'+t[0]).convert('RGBA')
    x0,y0=round(t[1]*S),round(t[2]*S); x1,y1=round((t[1]+t[3])*S),round((t[2]+t[4])*S)
    hi.alpha_composite(im.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0))
gp=re.search(r'"gaps":(\[\[.*?\]\])',g)
if gp:
  for t in json.loads(gp.group(1)):
    im=Image.open(repo+'/source/old-map/'+t[0]).convert('RGBA')
    x0,y0=round(t[1]*S),round(t[2]*S); x1,y1=round((t[1]+t[3])*S),round((t[2]+t[4])*S)
    hi.alpha_composite(im.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0))
land.save(out+'/mini.png'); hi.save(out+'/hires.png')
