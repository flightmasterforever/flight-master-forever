import struct,os,json,glob,numpy as np
def chunks(b):
    i=0
    while i+8<=len(b):
        t=b[i:i+4][::-1].decode('latin1'); n=struct.unpack_from('<I',b,i+4)[0]; yield t,b[i+8:i+8+n]; i+=8+n
res=[]
for f in sorted(glob.glob('/tmp/wago/obj/*_obj0.adt')):
    nm=os.path.basename(f); p='e' if nm.startswith('azeroth') else 'k'
    b=open(f,'rb').read()
    for t,d in chunks(b):
        if t=='MODF':
            for k in range(len(d)//64):
                nid,uid,px,py,pz,rx,ry,rz,x0,y0,z0,x1,y1,z1,fl,ds,ns,sc=struct.unpack_from('<II3f3f3f3fHHHH',d,k*64)
                res.append(dict(t='wmo',p=p,id=nid,uid=uid,pos=[px,py,pz],rot=[rx,ry,rz],ext=[x0,y0,z0,x1,y1,z1],fl=fl,sc=sc/1024 if fl&4 else 1.0))
        if t=='MDDF':
            for k in range(len(d)//36):
                nid,uid,px,py,pz,rx,ry,rz,sc,fl=struct.unpack_from('<II3f3fHH',d,k*36)
                res.append(dict(t='m2',p=p,id=nid,uid=uid,pos=[px,py,pz],rot=[rx,ry,rz],sc=sc/1024,fl=fl))
# dedupe by uid (objects spanning tiles are listed in each)
u={}
for r in res: u[(r['t'],r['p'],r['uid'])]=r
res=list(u.values())
json.dump(res,open('/tmp/wago/placements.json','w'))
from collections import Counter
print(len(res),Counter((r['t'],r['fl']&0x40!=0 if r['t']=='wmo' else r['fl']&0x40!=0) for r in res))
print(res[0])
