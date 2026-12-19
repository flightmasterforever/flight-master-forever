# place names from the game's own areas: each subzone's biggest patch of terrain chunks (ADT MCNK area ids),
# labelled at the point farthest inside it
import csv, json, numpy as np, cv2
names={};parent={}
for r in csv.DictReader(open('/tmp/wago/AreaTable.csv',encoding='utf-8')):
    names[int(r['ID'])]=r['AreaName_lang']; parent[int(r['ID'])]=int(r['ParentAreaID'])
fit={'ek':(35.87433578,1044.95158889,35.87055561,-482.37444603),'kal':(35.72337234,-558.80447295,35.72627924,-150.21686139)}
out=[]
for f,(ax,bx,ay,by) in fit.items():
    z=np.load(f'/tmp/wago/{f}.npz'); A=z['A']; Wt=z['W']
    # chunks that are mostly water don't count (a lake's name sits on the lake, fine, but not open sea)
    for aid in np.unique(A):
        if aid==0 or aid not in names or parent.get(aid,0)==0: continue
        m=(A==aid).astype(np.uint8)
        n,lab,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
        if n<2: continue
        i=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); size=int(st[i,cv2.CC_STAT_AREA])
        if size<4: continue
        wfrac=(Wt.reshape(1024,8,1024,8).max(axis=(1,3))>0)[lab==i].mean()
        if wfrac>0.5: continue
        comp=np.pad((lab==i).astype(np.uint8),1)
        dt=cv2.distanceTransform(comp,cv2.DIST_L2,5)[1:-1,1:-1]
        r,c=np.unravel_index(np.argmax(dt),dt.shape)
        x=ax*((c+0.5)/16)+bx; y=ay*((r+0.5)/16)+by
        out.append([names[aid],round(float(x),2),round(float(y),2),size])
out.sort(key=lambda t:-t[3])
seen=set();out=[t for t in out if not (t[0] in seen or seen.add(t[0]))]
json.dump(out,open('/tmp/mock/tvl.json','w'))
print(len(out),out[:8])
