import struct,json,numpy as np,os
def chunks(b,i=0,end=None):
    end=len(b) if end is None else end
    while i+8<=end:
        t=b[i:i+4][::-1].decode('latin1'); n=struct.unpack_from('<I',b,i+4)[0]; yield t,i+8,n; i+=8+n
INFO=json.load(open('/tmp/wago/wmoinfo.json'))
_cache={}
def wmo_tris(wid):
    """triangles (n,3,3) in WMO local space (x,y,z z-up), render triangles only"""
    if wid in _cache: return _cache[wid]
    out=[]
    for g in INFO[str(wid)]['groups']:
        f=f'/tmp/wago/grp/g{g}.bin'
        if not os.path.exists(f): continue
        b=open(f,'rb').read()
        for t,o,n in chunks(b):
            if t!='MOGP': continue
            V=I=PY=None
            for t2,o2,n2 in chunks(b,o+68,o+n):
                if t2=='MOVT': V=np.frombuffer(b,np.float32,n2//4,o2).reshape(-1,3)
                elif t2=='MOVI': I=np.frombuffer(b,np.uint16,n2//2,o2).reshape(-1,3)
                elif t2=='MOPY': PY=np.frombuffer(b,np.uint8,n2,o2).reshape(-1,2)
            if V is None or I is None: continue
            if PY is not None and len(PY)==len(I):
                keep=PY[:,1]!=0xFF; I=I[keep]
            out.append(V[I.astype(np.int64)])
    T=np.concatenate(out) if out else np.zeros((0,3,3),np.float32)
    _cache[wid]=T; return T
if __name__=='__main__':
    for w in (107922,114117,113271):
        T=wmo_tris(w); print(w,T.shape,T.reshape(-1,3).min(0),T.reshape(-1,3).max(0))
