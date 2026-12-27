import zipfile,zlib,re,sys,struct,os
from PIL import Image
D=sys.argv[1]; out=sys.argv[2]
S=lambda b:[m.decode() for m in re.findall(rb'[\x20-\x7e]{4,}',b)]
for f in('Intro/IntroSequence','C8-1/C8-1__MAIN','C0-1/C0-1__MAIN'):
    z=zipfile.ZipFile(f'{D}/{f}.ZIP'); print('=====',f,[(i.filename[-4:],i.file_size) for i in z.infolist()])
    for n in z.namelist():
        e=n[-4:].upper(); b=z.read(n)
        if e in('.GMS','.ZGF'):
            try:b=zlib.decompressobj(-15).decompress(b[9:])
            except Exception as x: print(e,x); continue
        if f.startswith('Intro') and e in('.BUF','.GMS','.ANM','.SND','.SGP'):
            r=sorted(set(S(b))); r=[s for s in r if re.search('[A-Za-z]{4}',s)]; print(e,len(r),' ; '.join(x[:80] for x in r[:70]))
        elif not f.startswith('Intro') and e in('.BUF','.GMS','.LOC','.TEX','.ANM'):
            r=sorted({s for s in S(b) if re.search(r'mr_?x|mister|\bring\b|spy|sergei|observer|stranger|mystery|follower',s,re.I)}); print(e,len(r),' ; '.join(x[:100] for x in r[:14]))
        if f.startswith('Intro') and e=='.TEX':
            o=struct.unpack_from('<I',b,0)[0]
            for t in struct.unpack_from('<2048I',b,o):
                if t: print('  tex',b[t+4:t+8],struct.unpack_from('<HH',b,t+16),b[t+36:t+80].split(b'\0')[0])
