import struct,json,glob,os
def chunks(b):
    i=0
    while i+8<=len(b):
        t=b[i:i+4][::-1].decode('latin1'); n=struct.unpack_from('<I',b,i+4)[0]; yield t,b[i+8:i+8+n]; i+=8+n
s=json.load(open('/tmp/wago/sel.json')); wm={r['id'] for r in s if r['t']=='wmo'}
info={}; groups=[]; tex=set()
for i in sorted(wm):
    b=open(f'/tmp/wago/wmo/{i}.bin','rb').read(); g=[]; mt=[]
    for t,d in chunks(b):
        if t=='GFID': g=list(struct.unpack_from(f'<{len(d)//4}I',d))
        if t=='MOMT':
            for k in range(len(d)//64):
                v=struct.unpack_from('<IIIIIIIIII',d,k*64)
                mt.append(v[3])  # texture_1
        if t=='MOHD': ng=struct.unpack_from('<I',d,4)[0]
    info[i]=dict(groups=[x for x in g if x],mats=mt)
    groups+= [x for x in g if x]; tex|=set(x for x in mt if x)
json.dump(info,open('/tmp/wago/wmoinfo.json','w'))
print('groups',len(groups),'textures',len(tex))
open('/tmp/wago/groups.txt','w').write('\n'.join(f'{g} g{g}.bin' for g in sorted(set(groups)))+'\n')
open('/tmp/wago/tex.txt','w').write('\n'.join(f'{g} t{g}.blp' for g in sorted(tex))+'\n')
