# pack the close (512px) and mid (256px) tiles into 4x4 sheets, so the preview has a few hundred files, not 3,800
import json, os, numpy as np
from PIL import Image
R='/home/user/repo/docs'; O='/home/user/preview'; G=4
L=json.load(open(R+'/tvc/list.json'))
fit={'e':(35.87433578,1044.95158889,35.87055561,-482.37444603),'k':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
groups={}
for p,a,b,*_ in L: groups.setdefault((p,a//G,b//G),[]).append((a,b))
out=[]
for (p,A,B),ts in sorted(groups.items()):
    ax,bx,ay,by=fit[p]
    for d,N in (('tvc',512),('tvm',256)):
        sh=Image.new('RGBA',(N*G,N*G),(0,0,0,0))
        for a,b in ts: sh.paste(Image.open(f'{R}/{d}/{p}_{a}_{b}.webp').convert('RGB'),((a-A*G)*N,(b-B*G)*N))
        full=len(ts)==G*G
        (sh.convert('RGB') if full else sh).save(f'{O}/{d}/{p}_{A}_{B}.webp',lossless=True,quality=80,method=4)
    out.append([f'{p}_{A}_{B}',round(ax*A*G+bx,3),round(ay*B*G+by,3),round(ax*G,3),round(ay*G,3)])
json.dump(out,open('/home/user/preview/sheets.json','w')); print(len(out))
