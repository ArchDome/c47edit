"""Can 47 sneak past the yard guard?  python sneak.py [climb cm/s ...]
Works out, for every 0.075 s of the guard's round and every 20 cm of the yard, whether he sees 47 (140 x 90 degrees, 30 m, things
with BlockSight in between; all round for half a second at each corner), then where 47 can be without being seen within MARGIN
seconds before or after.  Calculated, not measured."""
import sys,os,math
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,T); sys.path.insert(0,T+"/re")
import numpy as np, walkgrid as W, levelmap as LM, c47mesh as M
MOD=os.path.join(T,"test-results","lei_gate_C1_4.zip")
POS=[(4926,3290),(4624,5024),(5202,4607),(5805,1580)]; GS=121.0; DT=0.075; STEPV=0.45; EYE=165.0
SNEAK=133.0; CROUCH=71.0
LADDER=(4225,4250)
def sight(lev):
    """10 cm occupancy of everything with BlockSight, by lending walkgrid the other property."""
    class P:
        pass
    lv=lev.lv; tris=[]
    for o in lv.objects:
        if o.classname!="ZSTDOBJ" or lev.is_clip(o.id) or o.path[:1]==["Characters"] or not M.has_mesh(lv,o): continue
        try:
            if not o.get("BlockSight"): continue
        except KeyError: continue
        m=M.mesh_raw(lv,o); v=np.frombuffer(m["verts"],"<f4").reshape(-1,3)
        if not len(v): continue
        w=(np.c_[v,np.ones(len(v))]@lev.world[o.id])[:,:3]
        t=np.frombuffer(m["tris"],"<u2").reshape(-1,3).astype(int)//2; q=np.frombuffer(m["quads"],"<u2").reshape(-1,4).astype(int)//2
        tris.append(w[np.concatenate([t,q[:,[0,1,2]],q[:,[0,2,3]]])])
    return np.concatenate(tris)
LO=np.array((3100.,-30.,800.)); HI=np.array((6500.,1500.,6050.))
def occupancy(lev):
    tr=sight(lev); tr=tr[((tr.max(1)>=LO)&(tr.min(1)<=HI)).all(1)]; n=np.ceil((HI-LO)/10).astype(int); occ=np.zeros(n,bool)
    for t in tr:
        st=[t]
        while st:
            t=st.pop()
            if (t.max(0)<LO).any() or (t.min(0)>HI).any(): continue
            e=[np.linalg.norm(t[(k+1)%3]-t[k]) for k in range(3)]; k=int(np.argmax(e))
            if e[k]>300: p,q,r=t[k],t[(k+1)%3],t[(k+2)%3]; m=(p+q)/2; st+=[np.array((p,m,r)),np.array((m,q,r))]; continue
            c=max(2,int(e[k]/6)+2); i,j=np.meshgrid(np.arange(c+1),np.arange(c+1)); ok=i+j<=c; i,j=i[ok]/c,j[ok]/c
            P=t[0]+i[:,None]*(t[1]-t[0])+j[:,None]*(t[2]-t[0]); P=P[((P>=LO)&(P<HI)).all(1)]; I=((P-LO)/10).astype(int); occ[I[:,0],I[:,1],I[:,2]]=True
    return occ
def clear(occ,e,P):
    """bool per point: nothing between eye e and P (the last 15 cm do not count)."""
    out=np.ones(len(P),bool); d=P-e; L=np.linalg.norm(d,axis=1); live=np.arange(len(P)); s=20.0
    while len(live):
        live=live[s<L[live]-15]
        if not len(live): break
        q=e+d[live]*(s/L[live])[:,None]; I=((q-LO)/10).astype(int); ins=((I>=0)&(I<occ.shape)).all(1); h=np.zeros(len(live),bool); h[ins]=occ[I[ins,0],I[ins,1],I[ins,2]]
        out[live[h]]=False; live=live[~h]; s+=6.0
    return out
def course(pauses=(0,0,0,0)):
    """[(length s, from, to, yaw or None = turning/standing)]; round starts as he leaves Pos4 for Pos1."""
    legs=[]; o=[3,0,1,2]
    for k in range(4):
        a,b=POS[o[k]],POS[o[(k+1)%4]]; legs.append((math.dist(a,b)/GS,a,b)); 
        if pauses[o[(k+1)%4]]: legs.append((pauses[o[(k+1)%4]],b,b))
    return legs
def _yaw(l): return math.atan2(l[2][0]-l[1][0],l[2][1]-l[1][1])
def at(legs,t):
    """(place, yaw, half-width extra): while he turns, the middle of the sweep and half its size."""
    per=sum(l[0] for l in legs); u=t%per; N=len(legs)
    walk=lambda i,d: next(legs[(i+d*k)%N] for k in range(N) if legs[(i+d*k)%N][1]!=legs[(i+d*k)%N][2])
    def turn(y0,y1): d=(y1-y0+math.pi)%(2*math.pi)-math.pi; return y0+d/2,abs(d)/2
    for i,(s,a,b) in enumerate(legs):
        if u<s:
            if a==b:
                y=_yaw(walk(i,-1))                               # stands looking the way he came, turns at the end
                return (a,)+(turn(y,_yaw(walk(i,1))) if s-u<.5 else (y,0.0))
            y=_yaw((s,a,b)); f=u/s; g=(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
            if u<.5: return (g,)+turn(_yaw(walk(i-1,-1)),y)
            if s-u<.5 and legs[(i+1)%N][1]!=legs[(i+1)%N][2]: return (g,)+turn(y,_yaw(legs[(i+1)%N]))
            return g,y,0.0
        u-=s
def seen(occ,g,yaw,turn,P,heights):
    """P: feet points (N,3)."""
    e=np.array((g[0],EYE,g[1])); r=np.zeros(len(P),bool)
    for h in heights:
        Q=P+np.array((0,h,0)); d=Q-e; flat=np.hypot(d[:,0],d[:,2]); a=(np.arctan2(d[:,0],d[:,2])-yaw+math.pi)%(2*math.pi)-math.pi
        c=(np.linalg.norm(d,axis=1)<3000)&(np.abs(np.arctan2(d[:,1],np.maximum(flat,1)))<math.radians(45))&(np.abs(a)<math.radians(70)+turn)&~r
        k=np.where(c)[0]
        if len(k): r[k[clear(occ,e,Q[k])]]=True
    return r
STAND=(165.,120.,60.); LOWB=(95.,50.)
def tail(climb):
    """(times, feet points) from the first rung to the far side of the stairs' top."""
    P=[];t=[];now=0.0
    for y in np.arange(0,706,25.): P.append((4225,y,4250)); t.append(now); now+=25/climb
    now+=1.0                                                # over the edge
    way=[(4150,705,4250),(4095,705,4250),(3212,1235,4250),(3150,1235,4250)]
    for a,b in zip(way,way[1:]):
        L=math.dist(a,b)
        for f in np.arange(0,1,25/L): P.append(tuple(np.array(a)+f*(np.array(b)-np.array(a)))); t.append(now+f*L/SNEAK)
        now+=L/SNEAK
    return np.array(t),np.array(P,float)
class Yard:
    def __init__(self,pauses=(0,0,0,0)):
        c=os.path.join(T,"test-results","lei_sneak_occ.npz")
        lev=LM.Level(MOD); self.occ=occupancy(lev)
        G=W.Grid(MOD,(3900,-180,900),(6400,260,6050),20,("IronFenceDoor_01","IronFenceDoor_02")); F=G.flood([(5790,0,1400)])
        self.nx,self.nz=125,258; self.ok=np.zeros((self.nx,self.nz),bool); self.y=np.zeros((self.nx,self.nz)); cnt=np.zeros((self.nx,self.nz),int)
        for a,b,h in F: cnt[a//2,b//2]+=1; self.y[a//2,b//2]=h
        self.ok=cnt>=3; self.cells=np.argwhere(self.ok); self.P=np.c_[3900+20*self.cells[:,0]+10,self.y[self.ok],900+20*self.cells[:,1]+10].astype(float)
        self.round(pauses)
    def round(self,pauses):
        self.legs=course(pauses); self.per=sum(l[0] for l in self.legs); self.n=int(round(self.per/STEPV))
    def view(self,heights,P=None):
        P=self.P if P is None else P; V=np.zeros((self.n,len(P)),bool)
        for k in range(self.n): g,y,t=at(self.legs,k*self.per/self.n); V[k]=seen(self.occ,g,y,t,P,heights)
        return V
def widen(V,secs,per):
    k=int(math.ceil(secs/(per/len(V)))); out=V.copy()
    for d in range(1,k+1): out|=np.roll(V,d,0)|np.roll(V,-d,0)
    return out
if __name__=="__main__":
    Y=Yard(); print("round %.1f s: "%Y.per," ".join("%.1f"%l[0] for l in Y.legs),"cells",len(Y.P),flush=True)
    S=Y.view(STAND); C=Y.view(LOWB); tP=tail(100)[1]; Tl=Y.view(STAND,tP)
    np.savez(os.path.join(T,"test-results","lei_sneak.npz"),S=S,C=C,T=Tl,ok=Y.ok,P=Y.P,cells=Y.cells,per=Y.per)
    print("share of the round he sees: ladder foot %.0f%%, ladder %.0f%%, stairs %.0f%%"%(100*Tl[:,0].mean(),100*Tl[:,:29].mean(),100*Tl[:,30:].mean()))
    for i in range(0,len(tP),4): print("  ",tP[i].round(),"%.0f%%"%(100*Tl[:,i].mean()))
