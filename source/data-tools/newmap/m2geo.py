import struct,numpy as np,cv2
def m2_tris(fid):
    b=open(f'/tmp/wago/m2/{fid}.m2','rb').read()
    if b[:4]==b'MD21': d=b[8:8+struct.unpack_from('<I',b,4)[0]]
    else: d=b
    assert d[:4]==b'MD20'
    nv,ov=struct.unpack_from('<II',d,60)
    V=np.frombuffer(d,np.float32,nv*12,ov).reshape(nv,12)[:,:3].astype(np.float64)
    ni,oi=struct.unpack_from('<II',d,216); ncv,ocv=struct.unpack_from('<II',d,224)
    if ni>=3 and ncv>=3:
        I=np.frombuffer(d,np.uint16,ni,oi).reshape(-1,3); CV=np.frombuffer(d,np.float32,ncv*3,ocv).reshape(-1,3).astype(np.float64)
        return CV[I],'col'
    h=cv2.convexHull(V[:,:2].astype(np.float32))[:,0].astype(np.float64)
    z=V[:,2].max(); P=np.c_[h,np.full(len(h),z)]
    return np.stack([np.repeat(P[:1],len(P)-2,0),P[1:-1],P[2:]],1),'hull'
if __name__=='__main__':
    import os
    for f in sorted(os.listdir('/tmp/wago/m2')):
        T,k=m2_tris(f[:-3]); print(f,k,len(T),T.reshape(-1,3).min(0).round(1),T.reshape(-1,3).max(0).round(1))
