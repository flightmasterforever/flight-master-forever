# Zephras Isle place names from the game's own areas (ADT MCNK area ids of Map 2991), same rule as labels.py
import csv,json,numpy as np,cv2
names={};parent={}
for r in csv.DictReader(open('/tmp/wago/AreaTable.csv',encoding='utf-8')):
    names[int(r['ID'])]=r['AreaName_lang']; parent[int(r['ID'])]=int(r['ParentAreaID'])
A=np.load('/tmp/ot/isle_terrain.npz')['A']
out=[]
for aid in np.unique(A):
    if aid==0 or aid not in names or parent.get(aid,0)!=16593: continue
    m=(A==aid).astype(np.uint8)
    n,lab,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    i=1+np.argmax(st[1:,cv2.CC_STAT_AREA]); size=int(st[i,cv2.CC_STAT_AREA])
    dt=cv2.distanceTransform(np.pad((lab==i).astype(np.uint8),1),cv2.DIST_L2,5)[1:-1,1:-1]
    r,c=np.unravel_index(np.argmax(dt),dt.shape)
    x=1323.9+((c+.5)/16-27)*35.877; y=365.8+((r+.5)/16-23)*35.877
    out.append([names[aid],round(float(x),2),round(float(y),2),size])
out.sort(key=lambda t:-t[3]); print(json.dumps(out,indent=0))
json.dump(out,open('/tmp/ot/isle2/labels.json','w'))
