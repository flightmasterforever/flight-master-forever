import json,struct,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
T=json.load(open('/tmp/ot/texsel.json'))
def hdr(fid):
    p=subprocess.run(f'curl -s "https://wago.tools/api/casc/{fid}?download&version=1.60.1.71427" | head -c 148',shell=True,capture_output=True)
    b=p.stdout
    if len(b)<148 or b[:4]!=b'BLP2': return fid,None
    w,h=struct.unpack_from('<II',b,12); offs=struct.unpack_from('<16I',b,20); sz=struct.unpack_from('<16I',b,84)
    end=max(o+s for o,s in zip(offs,sz) if s); return fid,(w,h,b[8],b[9],end)
out={}
for k,ids in T.items():
    with ThreadPoolExecutor(8) as ex: out[k]=dict(ex.map(hdr,ids))
json.dump(out,open('/tmp/ot/texsizes.json','w'))
for k,d in out.items():
    ok=[v for v in d.values() if v]; tot=sum(v[4] for v in ok)
    import collections
    print(k,len(d),'read',len(ok),'MB %.1f'%(tot/2**20),collections.Counter(f'{v[0]}x{v[1]}' for v in ok).most_common(5))
