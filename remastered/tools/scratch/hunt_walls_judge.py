"""Re-judge test_hunt_walls --dump files with its door rule: python hunt_walls_judge.py a.json b.json ..."""
import json, math, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); T=os.path.dirname(HERE); sys.path[:0]=[T,os.path.join(T,"re")]
import levelnav
D=[tuple(d[1]) for d in levelnav.load(os.path.join(os.path.dirname(T),"build","Hitman Codename 47 TEST","C1_HongKong","C1_4.zip")).door_objs]
HIDE=(-2700,4300)
for f in sys.argv[1:]:
    out=[]; door=0; jumps=0
    for t,n,s,q,p,w in json.load(open(f)):
        fight=any(k in s for k in ("Hunt","Dist","NoPath","Attack")); jumps+=fight and math.dist(p,q)>120
        if not w: continue
        dd=min(math.dist(d,w) for d in D)
        if dd<180: door+=1; continue
        if math.dist(w[::2],HIDE)<80: continue
        out.append((t,n[:32],s.split(".")[-1],[round(x) for x in w],round(math.dist(p,q)),"door %d"%dd,fight))
    print("==",os.path.basename(f),"through walls: fighting",sum(o[-1] for o in out),"others",sum(not o[-1] for o in out),"| at doors",door,"| fighting jumps >120 cm",jumps)
    for o in out[:60 if "-v" in sys.argv else 14]: print("  ",*o[:-1])
