# terrain from the game's root ADT files: heights (outer vertices, 4.17 yd), visible water (per cell) and area ids
# (per chunk), on one grid per continent. python adt.py <adtdir> <prefix> <out.npz>
import sys, os, struct, numpy as np
d,pre,out=sys.argv[1:4]
N=64*128+1
Hh=np.full((N,N),np.nan,np.float32)
Wt=np.zeros((N-1,N-1),np.uint8)          # 1 = water over ground
Ar=np.zeros((1024,1024),np.uint32)
Lv=np.full((N-1,N-1),np.nan,np.float32)   # water surface level per cell
Ty=np.zeros((N-1,N-1),np.uint16)          # liquid type per cell
for f in os.listdir(d):
    if not f.startswith(pre+'_') or not f.endswith('.adt') or f.count('_')!=2: continue
    a,b=map(int,f[:-4].split('_')[1:])
    buf=open(os.path.join(d,f),'rb').read(); i=0; mh2o=None; chunks=[]
    while i<len(buf):
        t=buf[i:i+4][::-1]; n=struct.unpack_from('<I',buf,i+4)[0]
        if t==b'MH2O': mh2o=(i+8,n)
        elif t==b'MCNK': chunks.append((i+8,n))
        i+=8+n
    zgrid=np.zeros((16,16,9,9),np.float32)
    for (o,n) in chunks:
        ix,iy=struct.unpack_from('<II',buf,o+4); area=struct.unpack_from('<I',buf,o+0x34)[0]
        z=struct.unpack_from('<3f',buf,o+0x68)[2]
        j=o+128
        while j<o+n:
            tt=buf[j:j+4][::-1]; nn=struct.unpack_from('<I',buf,j+4)[0]
            if tt==b'MCVT':
                v=np.frombuffer(buf,'<f4',145,j+8)
                outer=np.concatenate([v[k*17:k*17+9] for k in range(9)]).reshape(9,9)
                zgrid[iy,ix]=outer+z
            j+=8+nn
        Ar[b*16+iy,a*16+ix]=area
        r0=b*128+iy*8; c0=a*128+ix*8
        Hh[r0:r0+9,c0:c0+9]=zgrid[iy,ix]
    if mh2o:
        base,_=mh2o
        for k in range(256):
            oi,lc,oa=struct.unpack_from('<III',buf,base+k*12)
            if not lc or not oi: continue
            iy,ix=k//16,k%16
            for L in range(lc):
                q=base+oi+L*24
                typ,lvf,mn,mx,xo,yo,w,h,obm,ovd=struct.unpack_from('<HHffBBBBII',buf,q)
                ex=np.ones((h,w),bool)
                if obm:
                    bits=np.unpackbits(np.frombuffer(buf,np.uint8,(w*h+7)//8,base+obm),bitorder='little')[:w*h]
                    ex=bits.reshape(h,w).astype(bool)
                lvl=(mn+mx)/2
                zc=zgrid[iy,ix]
                cellz=(zc[:-1,:-1]+zc[1:,1:]+zc[:-1,1:]+zc[1:,:-1])/4
                sub=cellz[yo:yo+h,xo:xo+w]
                wet=ex&(lvl>sub+0.25)
                r0=b*128+iy*8+yo; c0=a*128+ix*8+xo
                Wt[r0:r0+h,c0:c0+w]|=wet.astype(np.uint8)*(2 if typ==2 else 1)
                lv=Lv[r0:r0+h,c0:c0+w]; Lv[r0:r0+h,c0:c0+w]=np.where(ex,np.fmax(lv,lvl),lv)
                ty=Ty[r0:r0+h,c0:c0+w]; Ty[r0:r0+h,c0:c0+w]=np.where(ex,typ,ty)
np.savez_compressed(out,H=Hh,W=Wt,A=Ar,L=Lv,T=Ty)
print(out,np.nanmin(Hh),np.nanmax(Hh),(Wt>0).mean())
