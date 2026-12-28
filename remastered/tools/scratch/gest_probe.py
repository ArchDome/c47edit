import sys,zipfile
sys.path.insert(0,"J:/GameDev/C47/tools"); import anm_decode as A
src=open("J:/GameDev/C47/tools/anm_decode.py").read(); print([l for l in src.split("\n") if l.startswith("class") or "def __init__" in l])
B="J:/SteamLibrary/steamapps/common/"
import inspect; print(inspect.getsource(A.Anm.__init__) if hasattr(A,"Anm") else "")
for g in ("Hitman 2 Silent Assassin/Scenes/C2-1/C2-1__MAIN.ZIP","Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP"):
    z=zipfile.ZipFile(B+g); mem=[n for n in z.namelist() if n.endswith("ANM")][0]
    try: a=A.Anm(z.read(mem))
    except Exception as e: print("ctor",repr(e)); continue
    print(g,"sets",[(i,a.set_name(i)[-50:],sum(1 for _ in a.records(i))) for i in range(len(a.sets))])
    for i in range(len(a.sets)):
        d=dict((n,m) for n,m in a.records(i))
        for c in ("UB_Grumble","Stand_Relaxed","FA_State_suspicious"):
            if c in d:
                rec,b,r,p,k=A.decode(a,i,d[c]); print(" set",i,c,len(r[0]),"frames fps",rec["fps"],[(a.name_at(x[0]),round(sum(v*v for v in q[0])**.5,1)) for x,q in zip(b,p)][:75]); 
        if i>1: break
