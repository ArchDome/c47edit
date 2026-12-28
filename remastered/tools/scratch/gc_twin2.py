# the owner's saves through the old rule (main) and d3caa8ef's plan(), for every possible set of start pistols
import glob,struct,itertools,collections
F=[["GunHardBaller","GunHardBaller2","GunSilverballer","GunSilverballer2"],["GunBeretta92","GunBeretta92_2","RR_Banana"],["GunBeretta92_Silenced","GunBeretta92_Silenced2","GunSilverballerSD","GunSilverballerSD2"],["GunDeserteagle","GunDeserteagle2"],["GunDerringer","GunDerringer2"]]
SEC={f[i+1]:f[i] for f in F for i in range(0,len(f)-1,2) if f[i+1]!="RR_Banana"}
fam={n:f for f in F for n in f}; OLD0=["GunSilverballer2","RR_Banana","GunBeretta92_Silenced2","GunDeserteagle2","GunDerringer2"]
OLD={n:o for f,o in zip(F,OLD0) for n in f}
copy=lambda n:n in fam and fam[n][0]!=n
is_=lambda s,k:s==k or s==OLD.get(k,k) or (copy(s) and k in fam and s in fam[k])
def old(items,sv):
    have=set();keep=[]
    for w in items:
        j=next((j for j,s in enumerate(sv) if j not in have and s==OLD.get(w,w)),None)
        if j is not None: have.add(j);keep.append(w)
    return keep,[s for j,s in enumerate(sv) if j not in have]
def new(items,sv):                       # all names unmarked
    slot=[None]*len(items)
    for sure in(1,0):
        for i,w in enumerate(items):
            if slot[i] is None:
                j=next((j for j,s in enumerate(sv) if j not in slot and ((s==w and not copy(s)) if sure else is_(s,w))),None)
                slot[i]=j
    keep=[w for w,s in zip(items,slot) if s is not None]; made=[]
    op=[s for j,s in enumerate(sv) if j not in slot]
    made=[s for s in op if not copy(s)]
    for s in op:
        if not copy(s): continue
        f=fam[s]; first=SEC.get(s,f[0] if s=="RR_Banana" else s)
        free=[n for n in f if n!="RR_Banana" and n not in keep and n not in made]
        own=[n for n in free if n==first or SEC.get(n)==first]
        made.append((own or free or [first])[0])
    return keep,made
P=[n for f in F for n in f if n!="RR_Banana"]
z=lambda b:b.split(b'\0')[0].decode()
seen=collections.OrderedDict(); tot=0
for f in sorted(glob.glob('playtests/04[45]*/C47Saves/**/*.sav',recursive=True)):
    b=open(f,'rb').read(); ni=struct.unpack_from('<I',b,72+6252)[0]; ni=0 if ni>64 else ni; tot+=1
    seen.setdefault(tuple(z(b[72+6256+52*i:72+6256+52*i+48]) for i in range(ni)),[]).append(f[10:13]+' '+f.replace('\\','/').split('/')[-1])
print(tot,'saves,',len(seen),'different lists')
for sv,fs in seen.items():
    sp=[s for s in sv if s in fam]; print('\n',len(fs),fs[0],sp)
    for nm,st in(('menu, nothing',[]),('start Hardballer',["GunHardBaller"]),('4 bought',["GunHardBaller","GunBeretta92" if "RR_Banana" in sp else "GunBeretta92_Silenced","GunSilverballer","GunSilverballerSD"])):
        print('  %-17s OLD kept %s given %s\n  %17s NEW kept %s given %s'%(nm,*old(st,sp),'',*new(st,sp)))
    c=collections.Counter()
    for r in range(len(P)+1):
        for st in itertools.combinations(P,r):
            ko,go=old(st,sp);kn,gn=new(st,sp); ao,an=ko+go,kn+gn
            c['sets']+=1; c['new count != saved']+=len(an)!=len(sp); c['old count != saved']+=len(ao)!=len(sp)
            c['kept differs']+=ko!=kn; c['new banana']+='RR_Banana' in gn; c['old banana']+='RR_Banana' in go
            c['new same kind twice']+=len(set(an))<len(an); c['old same kind twice']+=len(set(ao))<len(ao)
            c['new given = one he holds']+=any(g in kn for g in gn)
    print('  ',dict(c))
# non-pistols: an unmarked name that is no family member goes through both rules the same
