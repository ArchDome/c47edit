"""Picture: west sniper roof today / with tall units, helicopter low at the side (ring path) - share of the ring that sees each spot (standing)."""
import numpy as np,sys
exec(open('scratch/heli_plan.py').read().split("near=T[(hi")[0].replace("sys.argv[1]","'0'"))
near=T[(hi[:,1]>1850)&(lo[:,1]<3600)]
# low ring round the west lift house, 26 m from its middle, 8 m above the roof
C=(-3850,3200); ring=[(C[0]+2600*np.cos(a),2700,C[1]+2600*np.sin(a)) for a in np.linspace(0,2*np.pi,8,endpoint=False)]
rows=[(-4260,-4060,2620,2720),(-3690,-3490,2560,2660),(-4260,-4160,3080,3280),(-3560,-3460,3120,3320),(-4260,-4060,3920,4020),(-3520,-3420,3700,3900)]
units=[box(a,b,c,d,1900,2130) for a,b,c,d in rows]
v=int(sys.argv[1]); tr=np.concatenate([near]+(units if v else []))
xs=np.arange(-4360,-3300,80);zs=np.arange(2330,4200,80); G=np.zeros((8,len(zs),len(xs)),bool)
for k,H in enumerate(ring):
    A=np.array([-4400,1900,2250.]);B=np.array([-3250,2150,4250.]);H=np.array(H);mn=np.minimum(np.minimum(A,H),B);mx=np.maximum(np.maximum(A,H),B)
    tk=tr[((tr.max(1)>=mn)&(tr.min(1)<=mx)).all(1)]
    for i,z0 in enumerate(zs):
        for j,x in enumerate(xs): G[k,i,j]=seen(np.array([x,1905+170,z0],float),H,tk)
print(v,"spots seen from every side %.2f"%(G.all(0).mean()),"hidden share per side",[round(1-float(g.mean()),2) for g in G],"best spot hidden from",int(8-G.sum(0).min()),"of 8")
np.savez('test-results/ring%d.npz'%v,xs=xs,zs=zs,G=G,rows=rows)
