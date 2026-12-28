# load of an old save in its own mission: the restart's loadout -> ck_items, old rule and new rule
import sys; sys.argv=['x']
SEC={"GunHardBaller2":"GunHardBaller","GunSilverballer2":"GunSilverballer","GunSilverballerSD2":"GunSilverballerSD","GunBeretta92_2":"GunBeretta92","GunBeretta92_Silenced2":"GunBeretta92_Silenced","GunDeserteagle2":"GunDeserteagle"}
OLD={**{k:"GunSilverballer2" for k in("GunHardBaller","GunHardBaller2","GunSilverballer","GunSilverballer2")},**{k:"GunBeretta92_Silenced2" for k in("GunBeretta92_Silenced","GunBeretta92_Silenced2","GunSilverballerSD","GunSilverballerSD2")},**{k:"RR_Banana" for k in("GunBeretta92","GunBeretta92_2","RR_Banana")},"GunDeserteagle":"GunDeserteagle2","GunDeserteagle2":"GunDeserteagle2"}
def settle(v):
    one={n for n,m in v if n in SEC.values()}; two=set(); o=[]
    for n,m in v:
        if m or n not in SEC: o.append((n,m)); continue
        f=SEC[n]
        if f in one and n not in two: two.add(n); o.append((n,1))
        else: one.add(f); o.append((f,1))
    return o
def load(sv,lo,new):
    v=[(n,0) for n in sv]; v=settle(v) if new else v
    have=[0]*len(v); keep=[]; rem=[]
    for w in lo:
        i=next((i for i,(n,m) in enumerate(v) if not have[i] and ((n==w or(not m and n==OLD[w])) if new else n==OLD[w])),None)
        if i is None: rem.append(w)
        else: have[i]=1; keep.append(w)
    return 'kept',keep,'removed',rem,'given',[n for i,(n,m) in enumerate(v) if not have[i]]
S,B,D,R="GunSilverballer2","GunBeretta92_Silenced2","GunDeserteagle2","RR_Banana"
for t,sv,lo in(("C1_4 start gun",[S],["GunHardBaller"]),("045 C1_2 autosave",[S,B,S,B,D,B],["GunHardBaller","GunBeretta92_Silenced","GunSilverballer","GunSilverballerSD"]),("045 C1_4 _02.._06",[S,R,S,B,D,B],["GunHardBaller","GunBeretta92","GunSilverballer","GunSilverballerSD"]),("045 C1_4, from the menu/other loadout",[S,R,S,B,D,B],[])):
    print(t); print('  old rule',*load(sv,lo,0)); print('  new rule',*load(sv,lo,1))
