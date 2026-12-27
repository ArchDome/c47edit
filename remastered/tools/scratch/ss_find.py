import sys; sys.path.insert(0,'tools')
import numpy as np, levelmap as LM
def hits(T,o,d):
    e1=T[:,1]-T[:,0]; e2=T[:,2]-T[:,0]; p=np.cross(d,e2); det=(e1*p).sum(1)
    with np.errstate(all='ignore'):
        inv=1/det; s=o-T[:,0]; u=(s*p).sum(1)*inv; q=np.cross(s,e1); v=(q@d)*inv; t=(e2*q).sum(1)*inv
        return (abs(det)>1e-6)&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1)
for tag in sys.argv[1:]:
    lev=LM.Level(LM.level_zip(tag)); T,a,w=LM.triangles(lev); T=T.astype(float); keep=~lev.tri_helper; T=T[keep]; ob=lev.tri_obj[keep]
    cells,_=LM.pf_cells(lev); res=[]
    lo=T.min(1); hi=T.max(1)
    for oid in np.unique(ob):
        v=T[ob==oid].reshape(-1,3); l,h=v.min(0),v.max(0)
        if h[1]-l[1]<200: continue
        if max(h[0]-l[0],h[2]-l[2])>60: continue
        ws=[np.ptp(v[:,[0,2]]@np.array([np.cos(q),np.sin(q)])) for q in np.radians(np.arange(0,180,5))]
        if min(ws)<10: continue
        c=(l+h)/2
        near=cells[(np.hypot(cells[:,0]-c[0],cells[:,2]-c[2])<900)&(abs(cells[:,1]-l[1])<150)] if len(cells) else cells
        if not len(near): continue
        k=(hi[:,0]>c[0]-700)&(lo[:,0]<c[0]+700)&(hi[:,2]>c[2]-700)&(lo[:,2]<c[2]+700)&(hi[:,1]>l[1]-50)&(lo[:,1]<l[1]+400)
        t=T[k]; o2=ob[k]
        for deg in range(0,360,15):
            u=np.array([np.cos(np.radians(deg)),0,np.sin(np.radians(deg))]); n=np.array([-u[2],0,u[0]])
            G=c+u*500; H=c-u*70
            dg=np.hypot(near[:,0]-G[0],near[:,2]-G[2]); dh=np.hypot(near[:,0]-H[0],near[:,2]-H[2])
            if dg.min()>60 or dh.min()>60: continue
            yg=near[dg.argmin(),1]; yh=near[dh.argmin(),1]
            if abs(yg-yh)>40: continue
            good=True; 
            for off in (-55,-40,0,40,55):
                A=np.array([G[0],yg+165,G[2]]); B=np.array([H[0],yh+155,H[2]])-u*40+n*off
                hh=hits(t,A,B-A); s=set(o2[hh])
                if off==0: good&= s=={oid}
                else: good&= not s
                if not good: break
            if good: wd=np.ptp(v@n); res.append((round(float(wd)),lev.byid[oid].name,[round(float(x)) for x in (c[0],l[1],h[1],c[2])],deg,round(float(yg)),round(float(yh))))
    print(tag,len(res))
    seen={}
    for r in sorted(res,key=lambda r:(r[0],r[1])): seen.setdefault((r[1],tuple(r[2])),[]).append((r[0],r[3],r[4],r[5]))
    for k,v in list(seen.items())[:45]: print('  ',k,v[:5])
