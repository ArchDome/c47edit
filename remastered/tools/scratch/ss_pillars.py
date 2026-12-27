import sys; sys.path.insert(0,'tools')
import numpy as np, levelmap as LM, re
tag=sys.argv[1]; box=[float(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else None
lev=LM.Level(LM.level_zip(tag)); T,a,w=LM.triangles(lev)
out=[]
for oid in np.unique(lev.tri_obj):
    v=T[(lev.tri_obj==oid)&~lev.tri_helper].reshape(-1,3)
    if not len(v): continue
    # split into columns: connected by xz clusters is skipped; whole object only
    lo,hi=v.min(0),v.max(0); s=hi-lo
    if s[1]>=190 and max(s[0],s[2])<=(140 if box else 45) and min(s[0],s[2])>=8:
        # min horizontal width over angle
        ang=np.radians(np.arange(0,180,5)); xz=v[:,[0,2]]
        ws=[np.ptp(xz@np.array([np.cos(t),np.sin(t)])) for t in ang]
        c=(lo+hi)/2
        if box and not(box[0]<=c[0]<=box[1] and box[2]<=c[2]<=box[3] and lo[1]<box[4]): continue
        out.append((lev.byid[oid].name,[round(float(x)) for x in (c[0],lo[1],hi[1],c[2])],round(float(min(ws))),round(float(max(ws)))))
out.sort()
for o in out: print(o)
if box:
    print('--- big objects in the box')
    for oid in np.unique(lev.tri_obj):
        v=T[(lev.tri_obj==oid)&~lev.tri_helper].reshape(-1,3)
        if not len(v): continue
        lo,hi=v.min(0),v.max(0)
        if hi[0]<box[0] or lo[0]>box[1] or hi[2]<box[2] or lo[2]>box[3] or lo[1]>box[4]: continue
        print(lev.full[oid],len(v)//3,lo.round(),hi.round())
