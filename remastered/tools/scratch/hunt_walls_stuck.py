"""From test_hunt_walls --dump files: characters that jitter on the spot (many steps, no progress) = held at a wall / door.
Per character and 3 s window: >= 10 steps recorded (> 4 cm each) but net movement < 60 cm. python hunt_walls_stuck.py a.json ..."""
import collections, json, math, os, sys
for f in sys.argv[1:]:
    T=collections.defaultdict(list)
    for t,n,s,q,p,w in json.load(open(f)): T[n].append((t,q,p,s))
    tot=0; rows=[]
    for n,v in T.items():
        t0=v[0][0]; st=0; where=None; ss=None
        for k in range(int((v[-1][0]-t0)/3)+1):
            x=[e for e in v if t0+3*k<=e[0]<t0+3*k+3]
            if len(x)>=10 and max(math.dist(x[0][1],e[2]) for e in x)<60 and sum(math.dist(e[1],e[2]) for e in x)>100: st+=3; where=x[-1][2]; ss=x[-1][3]
        if st: rows.append((st,n,ss,[round(c) for c in where])); tot+=st
    walked=sum(math.dist(e[1],e[2]) for v in T.values() for e in v if math.dist(e[1],e[2])<120)/100
    cells=len({(n,round(e[2][0]/300),round(e[2][2]/300)) for n,v in T.items() for e in v})
    print("==",os.path.basename(f),"jittering in place: %d s in %d characters; 3 m cells visited %d"%(tot,len(rows),cells))
    for r in sorted(rows,reverse=True)[:12]: print("  ",*r)
