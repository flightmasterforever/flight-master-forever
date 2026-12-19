# textured triangles of an M2 (positions, uvs, texture fdid per triangle) from root + first skin
import struct,numpy as np,json,os
INFO=json.load(open('/tmp/ot/dm2info.json'))
_c={}
def md20(fid):
    for d in ('/tmp/wago/dm2','/tmp/wago/m2'):
        f=f'{d}/{fid}.m2'
        if os.path.exists(f):
            b=open(f,'rb').read()
            return b[8:8+struct.unpack_from('<I',b,4)[0]] if b[:4]==b'MD21' else b
    return None
def m2_textured(fid):
    fid=int(fid)
    if fid in _c: return _c[fid]
    r=None
    d=md20(fid); inf=INFO.get(str(fid))
    if d is not None and inf and inf['skin'] and os.path.exists(f"/tmp/wago/skin/{inf['skin']}.skin"):
        nv,ov=struct.unpack_from('<II',d,60)
        V=np.frombuffer(d,np.float32,nv*12,ov).reshape(nv,12)
        P=V[:,:3].astype(np.float64); UV=V[:,8:10].astype(np.float64)
        nt,ot=struct.unpack_from('<II',d,80); texs=[struct.unpack_from('<I',d,ot+k*16)[0] for k in range(nt)]
        nm,om=struct.unpack_from('<II',d,112); mats=[struct.unpack_from('<HH',d,om+k*4) for k in range(nm)]
        nl,ol=struct.unpack_from('<II',d,128); tlook=struct.unpack_from(f'<{nl}H',d,ol) if nl else ()
        txid=inf['tex']
        s=open(f"/tmp/wago/skin/{inf['skin']}.skin",'rb').read()
        if s[:4]==b'SKIN':
            nlv,olv,ni,oi,_,_,nsub,osub,nb,ob=struct.unpack_from('<10I',s,4)
            look=np.frombuffer(s,np.uint16,nlv,olv).astype(np.int64)
            idx=np.frombuffer(s,np.uint16,ni,oi).astype(np.int64)
            subsz=48 if nsub and (ob-osub)>=48*nsub else 32
            subs=[struct.unpack_from('<HHHHHH',s,osub+k*subsz) for k in range(nsub)]
            Ts=[];Us=[];Fs=[]
            for k in range(nb):
                bt=struct.unpack_from('<BBHHHHHHHHHHH',s,ob+k*24)
                sec,mat,tci=bt[3],bt[6],bt[9]
                if sec>=len(subs): continue
                _,lvl,vs,vc,istart,icount=subs[sec]
                istart+=lvl<<16
                ti=tlook[tci] if tci<len(tlook) else None
                if ti is None or ti>=len(texs) or texs[ti]!=0 or ti>=len(txid) or not txid[ti]: continue
                tri=idx[istart:istart+icount].reshape(-1,3)
                vi=look[tri]
                Ts.append(P[vi]); Us.append(UV[vi]); Fs.append(np.full(len(vi),txid[ti]))
            if Ts: r=(np.concatenate(Ts),np.concatenate(Us),np.concatenate(Fs))
    _c[fid]=r; return r
def quat_rot(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
