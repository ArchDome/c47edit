import sys,zipfile; sys.path[:0]=["J:/GameDev/C47-wt/q-fire-escape/tools","J:/GameDev/C47-wt/q-fire-escape/tools/re"]
import c47lvl as L
for p in sys.argv[1:]:
    lv=L.open_level(p); print(p)
    for o in lv.objects:
        q=o.props() if callable(o.props) else o.props
        for k,t,v in q:
            if t==12:
                r=getattr(v,"raw",None) or getattr(v,"data",None) or b""
        s=repr(q)
        if "Limo.sdl" in s or "C1_1_Limo" in s or ("Limo" in o.name and o.classname=="ZGROUP"): print("  ",o.id,o.name,"/".join(o.path),s[:700])
