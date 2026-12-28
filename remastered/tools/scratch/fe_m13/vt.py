import glob,struct,re,os
f=[x for x in glob.glob("J:/GameDev/C47/Hitman Codename 47 GOG FRESH/*") if x.lower().endswith("enginedata.dll")][0]
b=open(f,"rb").read(); pe=struct.unpack_from("<I",b,0x3c)[0]; n=struct.unpack_from("<H",b,pe+6)[0]; opt=struct.unpack_from("<H",b,pe+20)[0]
base=struct.unpack_from("<I",b,pe+52)[0]; secs=[]
for i in range(n):
    o=pe+24+opt+40*i; vs,va,rs,rp=struct.unpack_from("<4I",b,o+8); secs.append((va,vs,rp,rs))
def off(a):
    r=a-base
    for va,vs,rp,rs in secs:
        if va<=r<va+max(vs,rs): return rp+r-va
def addr(o):
    for va,vs,rp,rs in secs:
        if rp<=o<rp+rs: return base+va+o-rp
print(f,hex(base))
i=-1; pat=struct.pack("<I",0x0ff645d0)
while (i:=b.find(pat,i+1))>=0:
    vt=i-4; print("vtable",hex(addr(vt)))
    for s in (0,4,0x14,0x2c,0x30,0x88,0x8c,0x90,0xf8,0xfc,0x100): print("  slot %x -> %x"%(s,struct.unpack_from("<I",b,vt+s)[0]))
