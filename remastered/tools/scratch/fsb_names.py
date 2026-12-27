# read only: names in the FSB5 banks of the owner's own Absolution copy (nothing is copied out)
import os,sys,struct,mmap,collections,re,time
D="J:/SteamLibrary/steamapps/common/Hitman Absolution/runtime"; t=time.time(); modes=collections.Counter(); hits=[]; tot=0; banks=0; noname=0
fs=[os.path.join(r,f) for r,_,x in os.walk(D) for f in x if f.endswith('.pc_resourcelib')]
fs.sort(key=os.path.getsize); done=0
for p in fs:
    if time.time()-t>75: break
    done+=1
    if os.path.getsize(p)<64: continue
    with open(p,'rb') as h, mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as m:
        o=m.find(b'FSB5')
        while o>=0:
            v,n,sh,nt,ds,mode=struct.unpack_from('<6I',m,o+4)
            if v in(0,1) and 0<n<20000:
                banks+=1; tot+=n; modes[mode]+=n
                if nt:
                    base=o+(64 if v==0 else 60)+sh; raw=m[base:base+nt]
                    for q in raw[4*n:].split(b'\0'):
                        if q: hits.append((q.decode('latin1'),os.path.relpath(p,D)))
                else: noname+=1
            o=m.find(b'FSB5',o+4)
print(done,'of',len(fs),'files;',banks,'banks',tot,'sounds, modes',dict(modes),'without names',noname,'names',len(hits))
k=[x for x in hits if re.search(r'alert|detect|attent|instinct|whist|suspic|notice|spotted|hud|indicator',x[0],re.I)]
for x in k[:45]: print(x)
print([x[0] for x in hits[:12]])
