"""Lei's run past the moved roadblock: how near does anything solid come to her line?  And the two invisible walls compared."""
import sys,os
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0]=[T,T+"/re"]
import numpy as np, levelmap as LM, walkgrid as W
import rr_lei_gate as G
lev=LM.Level(os.path.join(T,"test-results","lei_gate_C1_4.zip")); lv=lev.lv
for o in lv.objects:
    if not lev.is_clip(o.id) and o.path[-1:]==["C1-4__ExitBoxes"] or o.name=="LeisExit" or o.name.startswith("PosExit"):
        try: pr={k:o.get(k) for k in("Background","Shot","Coli3","NoWalk","BlockSight","Invisible") if k in o._names()}
        except Exception: pr={}
        print(o.name,lev.world[o.id][3][:3].round().tolist(),pr,o.get("Routs") if "Routs" in o._names() else "")
ex=[lev.world[o.id][3][:3] for o in lv.objects if o.name=="LeisExit" and not lev.is_clip(o.id)]
tri,ids=W.solid(lev,("IronFenceDoor_01","IronFenceDoor_02"))
line=[(5848,1365),(5848,1260)]+list(G.LEI_RUN)+([(ex[0][0],ex[0][2])] if ex else [])
def dist(p,t):   # flat distance point - triangle edges, for faces between knee and head
    a=t[:,:,[0,2]]; r=np.full(len(t),1e9)
    for k in range(3):
        u,v=a[:,k],a[:,(k+1)%3]; d=v-u; f=np.clip(((p-u)*d).sum(1)/np.maximum((d*d).sum(1),1e-6),0,1)[:,None]; r=np.minimum(r,np.hypot(*(u+f*d-p).T))
    return r
m=(tri[:,:,1].max(1)>25)&(tri[:,:,1].min(1)<165); tri,ids=tri[m],ids[m]
for a,b in zip(line,line[1:]):
    a,b=np.array(a,float),np.array(b,float); best={}
    for f in np.linspace(0,1,max(2,int(np.hypot(*(b-a))/10))):
        p=a+f*(b-a); near=((tri[:,:,[0,2]].min(1)<p+200)&(tri[:,:,[0,2]].max(1)>p-200)).all(1); r=dist(p,tri[near]); 
        for d,i in zip(r,ids[near]):
            n=lv.byid[i].path[-1]+"/"+lv.byid[i].name
            if d<best.get(n,(1e9,))[0]: best[n]=(round(float(d)),p.round().tolist())
    print(a.round().tolist(),"->",b.round().tolist(),sorted(((v,k) for k,v in best.items()))[:5])
