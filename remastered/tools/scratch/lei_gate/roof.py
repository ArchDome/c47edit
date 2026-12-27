"""When do the roof's patrols have the way from the stairs' top down the roof ladder to the brothel door in view?"""
import sneak as S, numpy as np, math, levelmap as LM
S.LO=np.array((-1000.,600.,2700.)); S.HI=np.array((3400.,1500.,5300.))
occ=S.occupancy(LM.Level(S.MOD)); print("occ",occ.mean())
way=[(3200,1235,4250),(3140,1235,4250),(3120,1235,4250),(3120,700,4250),(3110,700,4000),(3140,700,3520)]
P=[];t=[];now=0
for a,b in zip(way,way[1:]):
    L=math.dist(a,b); v=100. if a[1]!=b[1] else S.SNEAK
    for f in np.arange(0,1,25/L if L>25 else 1): P.append(np.array(a)+f*(np.array(b)-np.array(a))); t.append(now+f*L/v)
    now+=L/v
P=np.array(P,float); t=np.array(t); print("way takes %.1f s, ladder %.1f s"%(now,5.35))
for name,pts,stop in (("RoofTop3",[(2827,3838),(2075,4702),(906,3743)],6),("RoofTopPtrl",[(373,2914),(675,4109),(-225,4513),(-825,3313)],6)):
    n=len(pts); legs=[]
    for i in range(n):
        j=(i+1)%n; legs.append((math.dist(pts[i],pts[j])/S.GS,pts[i],pts[j]))
        if j in(0,n-1): legs.append((stop,pts[j],pts[j]))
    per=sum(l[0] for l in legs); N=int(per/.45); V=np.zeros((N,len(P)),bool)
    for k in range(N):
        g,y,tu=S.at(legs,k*per/N); q=P-np.array((0,700.,0)); 
        r=np.zeros(len(P),bool); e=np.array((g[0],865.,g[1]))
        for h in S.STAND:
            Q=P+np.array((0,h,0)); d=Q-e; fl=np.hypot(d[:,0],d[:,2]); a=(np.arctan2(d[:,0],d[:,2])-y+math.pi)%(2*math.pi)-math.pi
            c=np.where((np.linalg.norm(d,axis=1)<3000)&(np.abs(np.arctan2(d[:,1],np.maximum(fl,1)))<math.radians(45))&(np.abs(a)<math.radians(70)+tu))[0]
            if len(c): r[c[S.clear(occ,e,Q[c])]]=True
        V[k]=r
    print(name,"round %.0f s"%per,"legs",[round(l[0],1) for l in legs])
    for m in (0,3):
        W=S.widen(V,m,per) if m else V
        ok=[k*per/N for k in range(N) if not any(W[int((k*per/N+tt)/per*N)%N,i] for i,tt in enumerate(t))]
        r=[];
        for x in ok:
            if r and x-r[-1][1]<1: r[-1][1]=x
            else: r.append([x,x])
        print("  margin",m,"whole way unseen when starting at",[(round(a),round(b)) for a,b in r]," seen share per spot",(100*W.mean(0)).round().astype(int).tolist()[::4])
