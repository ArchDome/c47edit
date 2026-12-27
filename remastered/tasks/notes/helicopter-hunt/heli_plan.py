"""West sniper roof: which floor spots does the helicopter see from its route? rays head(170) and crouched(100) -> helicopter seat."""
import numpy as np,sys
z=np.load('test-results/c11_tris.npz'); T=z['tr'].astype(np.float64)
lo,hi=T.min(1),T.max(1)
# everything between roof and the route's points
R=[(3285,3416,6817),(5481,3189,3157),(2598,3092,-416),(-1821,3082,376),(-1338,1863,4814),(-387,3279,6703)]
def box(x0,x1,z0,z1,y0,y1):
    c=np.array([[x,y,q] for x in(x0,x1) for y in(y0,y1) for q in(z0,z1)],float)
    f=[(0,1,3),(0,3,2),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,3,7),(2,7,6),(1,3,7),(1,7,5),(0,2,6),(0,6,4)]
    return c[np.array(f)]
def seen(P,H,tris):
    d=np.array(H,float)-P; l=np.linalg.norm(d); 
    mn=np.minimum(P,H);mx=np.maximum(P,H); a=tris[((tris.max(1)>=mn)&(tris.min(1)<=mx)).all(1)]
    if not len(a): return True
    e1=a[:,1]-a[:,0];e2=a[:,2]-a[:,0];h=np.cross(d,e2);det=(e1*h).sum(1);ok=abs(det)>1e-9;inv=np.where(ok,1/np.where(ok,det,1),0)
    s=P-a[:,0];u=inv*(s*h).sum(1);q=np.cross(s,e1);v=inv*(q@d);t=inv*(e2*q).sum(1)
    return not (ok&(u>=0)&(v>=0)&(u+v<=1)&(t>1e-3)&(t<.98)).any()
print(len(T));near=T[(hi[:,1]>1850)&(lo[:,1]<3600)]
roof=near[((near.max(1)[:,0]>-4700)&(near.min(1)[:,0]<-3100)&(near.max(1)[:,2]>2000)&(near.min(1)[:,2]<4400))]
new=[(-4330,-4230,2500,2600),(-4330,-4230,3080,3180),(-3480,-3380,3240,3340),(-3700,-3600,3960,4060),(-4180,-4080,3760,3860)]
xs=np.arange(-4350,-3300,100);zs=np.arange(2320,4200,100); out={}
for tag,extra in [(("today",[]),("five pipes 230",[box(a,b,c,d,1900,2130) for a,b,c,d in new]))[int(sys.argv[1])]]:
    tr=np.concatenate([near]+extra) if extra else near
    for hgt,nm in((170,"standing"),(100,"crouched")):
        G=np.zeros((len(R),len(zs),len(xs)),bool)
        for k,H in enumerate(R):
            A=np.array([-4400,1900,2250.]);B=np.array([-3250,2150,4250.]);mn=np.minimum(A,H);mx=np.maximum(A,H);mn=np.minimum(mn,B);mx=np.maximum(mx,B);tk=tr[((tr.max(1)>=mn)&(tr.min(1)<=mx)).all(1)]
            for i,zz in enumerate(zs):
                for j,x in enumerate(xs): G[k,i,j]=seen(np.array([x,1905+hgt,zz],float),H,tk)
        out[tag+nm]=G; print(tag,nm,"hidden share per route point:",[round(1-g.mean(),2) for g in G],"spots hidden from >=4 of 6:",round((G.sum(0)<=2).mean(),2))
np.savez('test-results/heli_grid%s.npz'%sys.argv[1],xs=xs,zs=zs,**{k.replace(' ','_'):v for k,v in out.items()})
