import sys; sys.path[:0]=["J:/GameDev/C47-wt/q-fire-escape/tools","J:/GameDev/C47-wt/q-fire-escape/tools/re"]
import c47lvl as L
lv=L.open_level(sys.argv[1]); by={o.id:o for o in lv.objects}
def pr(o): return o.props() if callable(o.props) else o.props
def sc(v):
    try: return [ (getattr(v,"items",None) or getattr(v,"vals",None) or [a for a in dir(v) if not a.startswith("_")]) ]
    except Exception as e: return e
for o in lv.objects:
    s=repr(pr(o))
    if "CutSequenceList" in s:
        g=[v for k,t,v in pr(o) if k=="GeomList"]; print("LIST",o.id,o.name,"/".join(o.path)); print("   raw",[ (t,v) for k,t,v in pr(o) if t in (2,3,8)][:14])
        for i in (g[0] if g else []):
            m=by.get(i); print("     ",i,m and m.name, m and [round(v,1) for k,t,v in pr(m) if t==2][:4], m and [v for k,t,v in pr(m) if t==4][1:4])
    if "Heli" in o.name and o.name.startswith("BlueLotus"):
        print("MAN",o.id,o.name); 
        for k,t,v in pr(o):
            if t==12: print("   script",v.__dict__ if hasattr(v,"__dict__") else sc(v))
