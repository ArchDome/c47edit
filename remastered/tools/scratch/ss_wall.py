import sys; sys.path.insert(0,'tools'); sys.path.insert(0,'tools/scratch')
import numpy as np, levelmap as LM
exec(open('tools/scratch/ss_find.py').read().split('for tag in')[0])
lev=LM.Level(LM.level_zip('C2_1')); T,a,w=LM.triangles(lev); keep=~lev.tri_helper; T=T[keep].astype(float); ob=lev.tri_obj[keep]
c=np.array([600,0,-11170.]); cells,_=LM.pf_cells(lev)
cells=cells[(np.hypot(cells[:,0]-c[0],cells[:,2]-c[2])<2500)&(abs(cells[:,1])<60)]
k=(T.max(1)[:,0]>c[0]-3000)&(T.min(1)[:,0]<c[0]+3000)&(T.max(1)[:,2]>c[2]-3000)&(T.min(1)[:,2]<c[2]+3000); T=T[k]; ob=ob[k]
rng=np.random.default_rng(1); n=0
print(len(cells),len(T))
for _ in range(6000):
    G,H=cells[rng.integers(len(cells),size=2)]; d=G-H; L=np.hypot(d[0],d[2])
    if not 350<L<700: continue
    u=np.array([d[0],0,d[2]])/L; m=np.array([-u[2],0,u[0]]); ids=[]
    for off in (-150,-75,0,75,150):
        hh=hits(T,G+[0,165,0],H+[0,145,0]+m*off-G-[0,165,0]); ids.append(set(ob[hh]))
    if all(ids) and set.intersection(*ids):
        print([lev.byid[i].name for i in set.intersection(*ids)][:3],G.round(),H.round()); n+=1
        if n>8: break
