"""Unpack an InstallShield 5 cabinet (data1.hdr + data1.cab) by its published layout. python is5_extract.py <folder> <out>"""
import struct,sys,os,zlib
src,out=sys.argv[1:3]
h=open(os.path.join(src,"data1.hdr"),"rb").read(); cab=open(os.path.join(src,"data1.cab"),"rb").read()
u=lambda o:struct.unpack_from("<I",h,o)[0]
D=u(12); FT=D+u(D+12); ND,NF=u(D+0x1c),u(D+0x28)
tab=[u(FT+4*i) for i in range(ND+NF)]
def s(o): e=h.index(b"\0",o); return h[o:e].decode("latin-1")
dirs=[s(FT+tab[i]) for i in range(ND)]; bad=0
for i in range(NF):
    p=FT+tab[ND+i]; nm,di=u(p),u(p+4); fl=struct.unpack_from("<H",h,p+8)[0]; ex,co=u(p+10),u(p+14); off=u(p+18+0x14)
    if fl&8 or not nm: continue
    name=s(FT+nm); dst=os.path.normpath(os.path.join(out,dirs[di],name))
    if not dst.startswith(os.path.normpath(out)): raise SystemExit("outside: "+name)
    d=cab[off:off+co]
    if fl&2: print("obfuscated",name); bad+=1; continue
    if fl&4:
        r=bytearray(); q=0
        try:
            while q<len(d):
                n=struct.unpack_from("<H",d,q)[0]; r+=zlib.decompressobj(-15).decompress(d[q+2:q+2+n]); q+=2+n
        except zlib.error as e: print("ERR",name,e,len(r),ex)
        d=bytes(r)
    if len(d)!=ex: bad+=1; print("size?",name,len(d),ex)
    os.makedirs(os.path.dirname(dst),exist_ok=True); open(dst,"wb").write(d); print(ex,os.path.join(dirs[di],name))
print("files",NF,"bad",bad)
