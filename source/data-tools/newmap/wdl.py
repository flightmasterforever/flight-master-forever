import struct, numpy as np, sys, re, json
def read(p):
    b=open(p,'rb').read(); i=0; ofs=None; tiles={}
    while i<len(b):
        tag=b[i:i+4][::-1].decode(); n=struct.unpack_from('<I',b,i+4)[0]
        if tag=='MAOF': ofs=struct.unpack_from('<4096I',b,i+8)
        i+=8+n
    for k,o in enumerate(ofs):
        if o:
            assert b[o:o+4][::-1]==b'MARE'
            h=np.frombuffer(b,'<i2',545,o+8).astype(np.float32)
            tiles[(k%64,k//64)]=(h[:289].reshape(17,17),h[289:].reshape(16,16))  # (col,row)
    return tiles
if __name__=='__main__':
    for p in sys.argv[1:]:
        t=read(p); cs=[c for c,r in t]; rs=[r for c,r in t]
        allh=np.concatenate([v[0].ravel() for v in t.values()])
        print(p,len(t),min(cs),max(cs),min(rs),max(rs),allh.min(),allh.max())
