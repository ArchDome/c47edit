import sys; sys.path[:0]=["J:/GameDev/C47-wt/q-fire-escape/tools","J:/GameDev/C47-wt/q-fire-escape/tools/re"]
import c47lvl as L, inspect
lv=L.open_level("J:/GameDev/C47-wt/q-fire-escape/build/Hitman Codename 47 TEST/C1_HongKong/C1_1.zip")
o=[x for x in lv.objects if x.name=="CutSequence01Limo1"][0]
print([m for m in dir(o) if not m.startswith("_")]); p=o.props
p=p() if callable(p) else p; print(repr(p)[:1500])
for x in lv.objects:
    q=x.props() if callable(x.props) else x.props
    s=repr(q)
    if "BlueLotusInHeli" in s or ("CutSequence" in s and x.classname=="ZLIST"): print("==",x.id,x.name,"/".join(x.path),s[:900])
