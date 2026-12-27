import zipfile,zlib,re,sys,glob,os
from concurrent.futures import ProcessPoolExecutor
def one(f):
    z=zipfile.ZipFile(f); h=set()
    for n in z.namelist():
        e=n[-4:].upper()
        if e not in('.BUF','.GMS','.TEX','.LOC','.ZGF','.ANM'): continue
        b=z.read(n)
        if e in('.GMS','.ZGF'):
            try:b=zlib.decompressobj(-15).decompress(b[9:])
            except Exception: continue
        for m in re.findall(rb'[\x20-\x7e]{4,}',b):
            s=m.decode()
            if re.search(r'mr[ ._]?x(?![a-z])|mister|(?<![a-z])rings?(?![a-z])|_ring|ring_|mystery|myster|unknown_?man|spyman|observer|watcher|puppet|boss_?man|secret_?agent',s,re.I) and re.search('[A-Za-z]{4}|MrX|Mr X',s): h.add((e,s[:120]))
            if e=='.TEX' and re.match(r'H2_(Sergei|MrX|Mister|Agent|Man|Spy|CUT_.*(Hand|Ring|Suit|Face))',s,re.I): h.add((e,s[:80]))
            if e=='.BUF' and re.search(r'_CUT_[A-Za-z]+\.zip',s) : h.add(('cut',s[-60:]))
    return os.path.basename(f),h
if __name__=='__main__':
    fs=glob.glob(sys.argv[1]+'/*/*.ZIP'); seen={}
    with ProcessPoolExecutor(8) as p:
        for f,h in p.map(one,fs):
            for x in h: seen.setdefault(x,[]).append(f)
    for x in sorted(seen): print(x[0],x[1],'<-',len(seen[x]),seen[x][0])
