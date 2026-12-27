import zipfile,zlib,struct,re,sys,glob,os
D=sys.argv[1]; pat=re.compile(sys.argv[2],re.I)
for f in sorted(glob.glob(D+'/C0-*/*.ZIP')+glob.glob(D+'/C1-1/*.ZIP')):
    z=zipfile.ZipFile(f); names=set()
    for i in z.namelist():
        e=i[-4:].upper()
        if e not in('.GMS','.LOC','.ZGF','.SGP','.SND','.ANM','.BUF','.TEX','.PRM'): continue
        b=z.read(i)
        if e in('.GMS','.ZGF'):
            try: b=zlib.decompressobj(-15).decompress(b[9:])
            except Exception as x: print('  inflate',i,x)
        for m in re.findall(rb'[\x20-\x7e]{4,}',b):
            s=m.decode()
            if pat.search(s): names.add((e,s[:110]))
    print('==',os.path.basename(f),len(names))
    for n in sorted(names)[:45]: print('  ',*n)
