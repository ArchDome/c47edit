import sys,os,collections,json
sys.path[:0]=["re","."]
import c47spk as S, testcopy
f=sys.argv[1]; lv=S.Level(f)
try: W=testcopy.world_positions(lv)
except Exception: W=None
c=collections.Counter(); sc=collections.Counter()
for o in lv.objects:
    if o.classname!="ZTRACKLNKOBJ" or "Characters" not in o.path[:2]: continue
    s=[str(e[2].entries[0][2]).replace("\\","/").split("/")[-1] for e in o.dbl.entries if e[0]==S.T_SCRIPT and len(e[2].entries) and len(e[2].entries[0])>2]
    if s: sc[s[0]]+=1
print(os.path.basename(f)[:4], sum(sc.values()), dict(sc.most_common(40)))
