"""Camera spots round every walkable cell of the new way that lie in no ZBOUND box (nothing would be drawn there).
A spot counts only if a straight line from 47's head to it is free of solid faces (the camera cannot be behind a wall)."""
from geo import *
import pf, c47mesh as M, collections, math
lv=lev.lv
B=[]
for o in lv.objects:
    if lev.is_clip(o.id) or not o.name.lower().startswith("insidebound") and o.classname!="ZBOUND" and "InsideGate" not in o.name and not o.name.startswith("Inside"): continue
    if not M.has_mesh(lv,o): continue
    v=np.frombuffer(M.mesh_raw(lv,o)["verts"],"<f4").reshape(-1,3)
    if not len(v): continue
    w=(np.c_[v,np.ones(len(v))]@lev.world[o.id])[:,:3]
    B.append((o.id,o.path[-1],o.name,w.min(0),w.max(0)))
# a room without a ZBOUND is taken as the box round its own things (kitchen, freezer, brothel rooms work that way)
have={b[1] for b in B}; ext=collections.defaultdict(list)
def room_of(o):
    i=o.id
    while i and lv.byid[i].classname!="ZROOM": i=lev.parent.get(i)
    return lv.byid[i] if i else None
for o in lv.objects:
    if lev.is_clip(o.id) or not M.has_mesh(lv,o) or "BackDrop" in o.name: continue
    r=room_of(o)
    if r is None or r.name in have or "BackDrop" in r.name: continue
    v=np.frombuffer(M.mesh_raw(lv,o)["verts"],"<f4").reshape(-1,3)
    if len(v): ext[r.name,r.id].append((np.c_[v,np.ones(len(v))]@lev.world[o.id])[:,:3])
for (n,i),l in ext.items(): w=np.concatenate(l); B.append((i,n,"room box",w.min(0),w.max(0)))
if __name__=="__main__":
    extra=[eval(a) for a in sys.argv[2:]]
    T,al,_=LM.triangles(lev); keep=~lev.tri_helper; T=T[keep]; 
    blob=[o for o in lv.objects if o.classname=="ZPathFinder2"][0].dbl.entries[14][2]; rooms,inst,di,_=pf.parse(blob)
    pts=[]
    for key in ("C1-4_Backyard","C1-4_RoadOutside04","C1-4_RoofTop"):
        r=[rooms[x[1]] for x in inst if x[0].endswith("\\"+key)][0]
        for l,v in pf.rects(r).items():
            for a in v:
                if a[1]<3000 and key!="C1-4_RoofTop" : continue
                pass
                for x in np.arange(a[0]+12,a[1],100):
                    for z in np.arange(a[2]+12,a[3],100): pts.append((x,a[4]-15+ (0),z,key))
    # the ladders and the stairs over the roof (47's feet)
    pts+=[(4250,y,4250,"ladder1") for y in range(0,706,50)]+[(x,705,z,"platform1") for x in (4090,4170) for z in (4170,4250,4390)]
    pts+=[(4095-k*883/12, 705+k*(1235-705)/12,4250,"stairs") for k in range(13)]+[(3220,1235,z,"platform2") for z in (4100,4250)]+[(3110,y,4250,"ladder2") for y in range(700,1236,60)]
    inb=lambda P:[(b[1],b[2]) for b in B if (P>=b[3]-1).all() and (P<=b[4]+1).all()] or [1 for lo,hi in extra if (P>=np.array(lo)).all() and (P<=np.array(hi)).all()]
    def blocked(p,q,S):
        d=q-p; e1=S[:,1]-S[:,0]; e2=S[:,2]-S[:,0]; h=np.cross(d,e2); a=(e1*h).sum(1); ok=abs(a)>1e-6; f=np.where(ok,1/np.where(ok,a,1),0)
        s=p-S[:,0]; u=f*(s*h).sum(1); c=np.cross(s,e1); v=f*(c@d); t=f*(e2*c).sum(1)
        return bool((ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0.0)&(t<1.0)).any())
    lo_=T.min(1); hi_=T.max(1); bad=collections.defaultdict(list); n=0
    for x,y,z,k in pts:
        p=np.array([x,y+165.,z]); S=None
        for r in (0,120,250):
            for ang in (range(0,360,45) if r else (0,)):
                for up in (0,60,130):
                    q=p+np.array([r*math.sin(math.radians(ang)),up,r*math.cos(math.radians(ang))]); n+=1
                    if inb(q): continue
                    if S is None:
                        m=((lo_<=p+260)&(hi_>=p-260)).all(1); S=T[m].astype(float)
                    if blocked(p,q,S): continue
                    bad[k].append((tuple(round(v) for v in (x,y,z)),tuple(q.round().astype(int).tolist())))
    print(len(pts),"places",n,"camera spots")
    for k,v in bad.items():
        P=np.array([q for _,q in v]); c=collections.Counter((a//400*400,b//400*400,d//400*400) for a,b,d in P.tolist()); print(k,len(v),"min",P.min(0),"max",P.max(0)); print("   ",sorted(c.items())[:30]); print("   ",v[:3])
    import json; json.dump({k:v for k,v in bad.items()},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"holes.json"),"w"))
