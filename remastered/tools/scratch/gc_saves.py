import struct,glob,collections,os,sys
SEC={b"GunHardBaller2":b"GunHardBaller",b"GunSilverballer2":b"GunSilverballer",b"GunSilverballerSD2":b"GunSilverballerSD",b"GunBeretta92_2":b"GunBeretta92",b"GunBeretta92_Silenced2":b"GunBeretta92_Silenced",b"GunDeserteagle2":b"GunDeserteagle",b"GunDerringer2":b"GunDerringer"}
z=lambda b:b.split(b'\0')[0]
def settle(ns):
    one={z(n) for n in ns if z(n) in SEC.values()}; two={z(n) for n in ns if z(n) in SEC and n[47]}
    out=[]
    for n in ns:
        k=z(n)
        if n[47] or k not in SEC: out.append(k); continue
        f=SEC[k]
        if f in one and k not in two: two.add(k); out.append(k)
        else: one.add(f); out.append(f)
    return out
full='-v' in sys.argv
for f in sorted(glob.glob('playtests/04[45]*/C47Saves/**/*.sav',recursive=True)):
    b=open(f,'rb').read(); h=struct.unpack_from('<6I8H2I I5I'.replace(' ',''),b,0)
    cks,lvs=h[14],h[15]; nl=h[16]; sp=h[17:22]
    # item table: 64 rows of 52 bytes inside Ck
    ck=b[72:72+cks]
    best=None; NI=struct.unpack_from('<I',ck,6252)[0]
    for o in range(0,cks-64*52+1,4):
        rows=[ck[o+i*52:o+i*52+52] for i in range(64)]
        n=0
        for r in rows:
            k=z(r[:48])
            if len(k)>=3 and all(48<=c<123 or c==32 or c==45 for c in k) : n+=1
            else: break
        if n and (best is None or n>best[1]): best=(o,n,rows)
    o=6256; n=NI if NI<=64 else 0; rows=[ck[o+i*52:o+i*52+52] for i in range(64)]
    # find ni: a u32 equal <=64 near: print the candidates
    cand=[x for x in range(0,cks-3,4) if not (o<=x<o+64*52) and struct.unpack_from('<I',ck,x)[0]==n]
    print('\n##',f.split('C47Saves')[0][10:13],f.split('C47Saves')[1].split('\\',1)[1],'level %08x ver %d ck %d off %d rows %d ni-cands %s blocks %s'%(h[2],h[1],cks,o,n,cand[:6],[t.decode() for t in (b'47IT',b'47WI',b'47DB',b'47WF') if t in b[-40000:]]))
    its=[r[:48] for r in rows[:n]]
    new=settle(its)
    print('  47:', ' | '.join((z(a).decode()+('->'+c.decode() if c!=z(a) else ''))+'('+str(struct.unpack_from('<i',rows[i],48)[0])+')' for i,(a,c) in enumerate(zip(its,new)) if full or z(a).startswith((b'Gun',b'Sub',b'Rifle',b'Shot',b'Heavy',b'Close'))))
    wo=72+cks+lvs+sp[1]; W=[b[wo+i*120:wo+i*120+120] for i in range(sp[2])]
    print('  floor',sp[2],':',dict(collections.Counter(z(w[:48]).decode() for w in W if full or z(w[:48]) in SEC or z(w[:48]) in SEC.values())), 'b47 set', sum(w[47]!=0 for w in W)+sum(i[47]!=0 for i in its))
