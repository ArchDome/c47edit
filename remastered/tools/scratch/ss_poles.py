import sys; sys.path.insert(0,'tools')
import numpy as np, levelmap as LM
lev=LM.Level(LM.level_zip('C1_4')); T,a,w=LM.triangles(lev)
for oid in np.unique(lev.tri_obj):
    if lev.byid[oid].name!='FoundationPoles': continue
    t=T[lev.tri_obj==oid]; n=len(t); key={}; par=list(range(n))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for i in range(n):
        for v in t[i]:
            k=tuple(np.round(v,0)); 
            if k in key: par[f(i)]=f(key[k])
            else: key[k]=i
    g={}
    for i in range(n): g.setdefault(f(i),[]).append(i)
    for k,ix in g.items():
        v=t[ix].reshape(-1,3); lo,hi=v.min(0),v.max(0); xz=v[:,[0,2]]
        ws=[np.ptp(xz@np.array([np.cos(q),np.sin(q)])) for q in np.radians(np.arange(0,180,5))]
        print('x %6.0f z %6.0f y %6.0f..%5.0f  w %3.0f..%3.0f  tris %d'%((lo[0]+hi[0])/2,(lo[2]+hi[2])/2,lo[1],hi[1],min(ws),max(ws),len(ix)))
