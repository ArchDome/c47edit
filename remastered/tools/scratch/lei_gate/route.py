"""Start times for the ways in and out past the yard guard (after sneak.py's model).  python route.py [pause1 2 3 4]
A place counts as safe when he does not see it from MARGIN s before to MARGIN s after."""
import sys,math,os
import numpy as np
import sneak as S
TICK=0.075
DOORS={"kitchen door 2":(4030,4950),"kitchen door 3":(4030,5650),"freezer door":(4030,4450)}
def reach(safe,ok,start,steps,n,wait=True):
    """safe[t,cell grid] ticks; start: function(t)->mask put in at tick t. Yields arrival grid earliest per start handled outside."""
def flood(safe,src,t0,n,sk,dk,wait=True,leave=None):
    """earliest arrival tick (from t0) on the grid, starting on cells src at tick t0; safe[(t) % per]."""
    per=len(safe); R=[np.zeros(src.shape,bool) for _ in range(n)]; first=np.full(src.shape,-1); R[0]=src&safe[t0%per]; first[R[0]]=0
    for t in range(1,n):
        a=R[t-1].copy() if wait else np.zeros(src.shape,bool)
        if t>=sk:
            r=R[t-sk]; a[1:]|=r[:-1]; a[:-1]|=r[1:]; a[:,1:]|=r[:,:-1]; a[:,:-1]|=r[:,1:]
        if t>=dk:
            r=R[t-dk]; a[1:,1:]|=r[:-1,:-1]; a[:-1,:-1]|=r[1:,1:]; a[1:,:-1]|=r[:-1,1:]; a[:-1,1:]|=r[1:,:-1]
        a&=safe[(t0+t)%per]
        if leave is not None and t>leave[0]: a&=~leave[1]                  # no waiting in the street: he is in now
        R[t]=a; new=a&(first<0); first[new]=t
    return first,R
def trace(R,t,goal,sk,dk,Y):
    """One quickest way back from the goal: [(tick, cell)]."""
    c=np.argwhere(R[t]&goal)[0]; tr=[(t,tuple(c))]
    while t>0:
        x,z=c
        if R[t-1][x,z]: t-=1
        else:
            for dx in(-1,0,1):
                for dz in(-1,0,1):
                    d=sk if dx*dz==0 else dk
                    if (dx or dz) and t>=d and 0<=x+dx<Y.nx and 0<=z+dz<Y.nz and R[t-d][x+dx,z+dz]: c=(x+dx,z+dz); break
                else: continue
                break
            else: break
            t-=d
        tr.append((t,tuple(c)))
    return tr[::-1]
def main(pauses,margin,climb,speed,mode="stand",Y=None,say=True):
    if Y is None: Y=S.Yard(pauses)
    elif Y.legs!=S.course(pauses): Y.round(pauses); Y.c={}
    if not hasattr(Y,'c'): Y.c={}
    if mode not in Y.c: Y.c[mode]=Y.view(S.STAND if mode=="stand" else S.LOWB)
    V=Y.c[mode]; tt,tP=S.tail(climb); VT=Y.c.setdefault('tail',Y.view(S.STAND,tP) if 'tail' not in Y.c else None)
    for k in range(len(V)):                                # nor nearer to him than 2 m, seen or not
        g=S.at(Y.legs,k*Y.per/len(V))[0]; V=V.copy() if k==0 else V; V[k]|=np.hypot(Y.P[:,0]-g[0],Y.P[:,2]-g[1])<200
    V=S.widen(V,margin,Y.per); VT=S.widen(VT,margin,Y.per); per=int(round(Y.per/TICK))
    idx=(np.arange(per)*len(V)//per)
    safe=np.zeros((per,Y.nx,Y.nz),bool); safe[:,Y.cells[:,0],Y.cells[:,1]]=~V[idx]
    zc=900+20*np.arange(Y.nz)+10; street=zc<1250; safe[:,:,street]=Y.ok[:,street]      # the street is public
    sk=int(round(20/speed/TICK)); dk=int(round(28.3/speed/TICK))
    cell=lambda p:(int((p[0]-3900)//20),int((p[1]-900)//20))
    def near(p,r=30):
        m=np.zeros((Y.nx,Y.nz),bool); X=3900+20*np.arange(Y.nx)+10; m[(np.hypot(X[:,None]-p[0],zc[None]-p[1])<r)]=True; return m&Y.ok
    foot=near((4270,4250),45); gate=near((5790,1230),35)
    # which ticks can he put his foot on the ladder and go all the way
    offs=(tt/TICK).astype(int); okT=np.array([all(not VT[idx[(t+o)%per],i] for i,o in enumerate(offs)) for t in range(per)])
    down=np.array([all(not VT[idx[(t+offs[-1]-o)%per],i] for i,o in enumerate(offs)) for t in range(per)])
    out={}; N=int(75/TICK); G=[(k,near(p,45)) for k,p in DOORS.items()]
    ways={}; back={}; res={k:[] for k in ["ladder"]+list(DOORS)+["back"]}
    for t0 in range(0,per,13):                             # about every second: 47 goes through the open gate (z 1250) from t0
        first,R=flood(safe,gate,t0,N,sk,dk,leave=(int(1.5/TICK),np.broadcast_to(zc<1260,(Y.nx,Y.nz))))
        f=[t for t in range(N) if okT[(t0+t)%per] and (R[t]&foot).any()]
        if f:
            ways[t0*TICK]=trace(R,f[0],foot,sk,dk,Y)
        if f: res["ladder"].append((t0*TICK,f[0]*TICK,f[0]*TICK+tt[-1]))
        for k,m in G:
            a=first[m]; a=a[a>=0]
            if len(a): res[k].append((t0*TICK,a.min()*TICK,a.min()*TICK))
        if down[t0]:
            t1=t0+offs[-1]; first,R=flood(safe,foot,t1,N,sk,dk); inner=near((5790,1290),40); w=int(1.5/TICK)   # stands 1.5 s at the gate while it opens
            f=[t for t in range(w,N) if any(((R[t]&R[t-w]&inner).any(),))]
            if f: back[t0*TICK]=[(offs[-1]+t,c) for t,c in trace(R,f[0],inner,sk,dk,Y)]
            if f: res["back"].append((t0*TICK,tt[-1]+f[0]*TICK,tt[-1]+f[0]*TICK))
    if say:
        print("round %.1f s, pauses %s, %s %d cm/s, climb %d (ladder+stairs %.1f s), margin %.0f s; foot on the ladder allowed %.0f%% of the round, coming down %.0f%%"%(Y.per,pauses,mode,speed,climb,tt[-1],margin,100*okT.mean(),100*down.mean()))
        for k,v in res.items():
            if not v: print("  %-15s none"%k); continue
            T=[x[0] for x in v]; w=[[T[0],T[0]]]
            for a in T[1:]:
                if a-w[-1][1]<1.5: w[-1][1]=a
                else: w.append([a,a])
            print("  %-15s start windows (s after he leaves point 4): %s; quickest %.1f s to the goal, %.1f s in all"%(k,", ".join("%.0f-%.0f"%tuple(x) for x in w),min(x[1] for x in v),min(x[2] for x in v)))
    Y.ways=ways; Y.back=back; return Y,res,okT,down
def tell(Y,t0,W=None):
    """The way in words: stops of more than a second."""
    w=(W or Y.ways)[t0]; out=[]; i=0
    while i<len(w):
        j=i
        while j+1<len(w) and w[j+1][1]==w[i][1]: j+=1
        x,z=w[i][1]; stay=(w[j][0]-w[i][0])*TICK
        if stay>1 or i==0 or j==len(w)-1 or i%60==0: out.append("%.0fs (%d,%d)%s"%(t0+w[i][0]*TICK,3910+20*x,910+20*z," waits %.0f s"%stay if stay>1 else ""))
        i=j+1
    print("     from %.0f: "%t0+" > ".join(out))
if __name__=="__main__":
    a=[float(x) for x in sys.argv[1:]]; p=tuple(a[:4]) if len(a)>=4 else (0,0,0,0); Y=None
    for climb,mg in ((60,3),(100,3)):
        Y,r,*_=main(p,mg,climb,133,Y=Y); k=sorted(Y.ways)
        for t in k[::max(1,len(k)//4)]: tell(Y,t)
        print('   back (from the top of the stairs):'); k=sorted(Y.back)
        for t in k[::max(1,len(k)//4)]: tell(Y,t,Y.back)
        sys.stdout.flush()
