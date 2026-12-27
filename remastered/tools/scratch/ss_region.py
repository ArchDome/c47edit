import sys; sys.path.insert(0,'tools')
import numpy as np, levelmap as LM
x0,x1,z0,z1,y0,y1=[float(v) for v in sys.argv[2].split(',')]
lev=LM.Level(LM.level_zip(sys.argv[1])); T,a,w=LM.triangles(lev)
for oid in np.unique(lev.tri_obj):
    m=(lev.tri_obj==oid); v=T[m]
    lo=v.min(1);hi=v.max(1)
    k=(hi[:,0]>=x0)&(lo[:,0]<=x1)&(hi[:,2]>=z0)&(lo[:,2]<=z1)&(hi[:,1]>=y0)&(lo[:,1]<=y1)
    if not k.any(): continue
    v=v[k].reshape(-1,3); print(lev.byid[oid].name,'tris',k.sum(),'helper' if lev.tri_helper[m].all() else '',v.min(0).round().tolist(),v.max(0).round().tolist())
c,_=LM.pf_cells(lev)
k=(c[:,0]>=x0)&(c[:,0]<=x1)&(c[:,2]>=z0)&(c[:,2]<=z1); c=c[k]
print('walkable cells',len(c)); 
if len(c): print(c.min(0),c.max(0))
for ch in LM.characters(lev):
    p=ch.get('pos') if isinstance(ch,dict) else None
    if p is not None and x0-1500<=p[0]<=x1+1500 and z0-1500<=p[2]<=z1+1500: print({k:ch[k] for k in ('name','pos') if k in ch})
