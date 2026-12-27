import zipfile,zlib,re,sys
D=sys.argv[1]
def data(z,ext):
    n=[i for i in z.namelist() if i.upper().endswith(ext)][0]; b=z.read(n)
    if ext in('.GMS','.ZGF'):
        try:b=zlib.decompressobj(-15).decompress(b[9:])
        except Exception:b=b''
    return b
S=lambda b:[m.decode() for m in re.findall(rb'[\x20-\x7e]{4,}',b)]
for lv in('C0-1/C0-1__MAIN','C0-2/C0-2__MAIN','C1-1/C1-1__MAIN','C8-1/C8-1__MAIN'):
    try: z=zipfile.ZipFile(f'{D}/{lv}.ZIP')
    except Exception as x: print(lv,x); continue
    print('=====',lv)
    for e,p in(('.BUF','gardener|hero_as|shed|cutscene|cut_|camera_|hitman_|spade|basket|bucket|rake|tomat|hoe|dig'),('.ANM','hero|hitman|garden|dig|spade|hoe|rake|max$|walk.*carry'),('.TEX','hitman|garden|straw|hero|monk|dirt.*suit'),('.SND','garden|dig|spade|bird|cicad|bell')):
        r=sorted({s for s in S(data(z,e)) if re.search(p,s,re.I)}); print(e,len(r),' ; '.join(x[:70] for x in r[:40]))
    if lv.startswith('C0-1'):
        for e in('.GMS','.ZGF','.LOC'):
            r=[s for s in S(data(z,e)) if re.search('garden|cutscene|vittorio|intro|abduct',s,re.I)]; print(e,len(r)); [print('   ',x[:170]) for x in r[:28]]
