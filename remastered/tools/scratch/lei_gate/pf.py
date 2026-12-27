"""The whole pathfinder blob (ZPathFinder2 DBL entry 14), read and written; leaf rectangles from the node tree."""
import struct, sys, os
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,T)
def parse(b):
    p=0
    def u(f):
        nonlocal p
        v=struct.unpack_from("<"+f,b,p); p+=struct.calcsize("<"+f); return v if len(v)>1 else v[0]
    n=u("I")
    if n==0x12312312: n=u("i")
    names=b[p:p+n]; p+=n
    nm=lambda o: names[o:names.index(b"\0",o)].decode("latin-1")
    rooms=[]
    for _ in range(u("I")):
        r={}
        r["leaves"]=[list(u("iifffi")) for _ in range(u("I"))]
        r["nodes"]=[list(u("HBii")) for _ in range(u("I"))]
        r["layers"]=[u("i") for _ in range(u("I"))]
        ne=u("I"); a=[u("i") for _ in range(ne)]; c=[u("f") for _ in range(ne)]; r["edges"]=list(zip(a,c))
        r["min"]=u("3f"); r["max"]=u("3f"); r["res"]=u("3f")
        nd=u("I"); r["doors"]=[u("4f") for _ in range(nd)]
        r["dedges"]=[u("fii") for _ in range(nd*(nd-1)//2)]
        r["dadd"]=[u("12B") for _ in range(nd)]
        r["kongs"]=[u("3f") for _ in range(u("I"))]; r["name"]=nm(u("I")); rooms.append(r)
    inst=[]
    for _ in range(u("I")):
        name=nm(u("I")); ri=u("i"); inst.append((name,ri,[u("i") for _ in range(len(rooms[ri]["doors"]))]))
    dinst=[u("4i") for _ in range(u("I"))]; last=u("I")
    assert p==len(b),(p,len(b))
    return rooms,inst,dinst,last
if __name__=="__main__":
    import levelmap as LM
    lev=LM.Level(LM.FRESH+r"\C1_HongKong\C1_4.zip")
    b=[o for o in lev.lv.objects if o.classname=="ZPathFinder2"][0].dbl.entries[14][2]
    rooms,inst,di,last=parse(b); print(len(rooms),len(inst),len(di),last)
    for key in ("C1-4_Backyard","C1-4_RoadOutside04"):
        i=[x for x in inst if x[0].endswith("\\"+key)][0]; r=rooms[i[1]]
        print(key,{k:(len(v) if isinstance(v,list) else v) for k,v in r.items()}); print(" doors",r["doors"],i[2],[di[k] for k in i[2]])
        print(r["leaves"][:4]); print(r["nodes"][:12]); print(r["layers"]); print(r["edges"][:8],r["dadd"][:3],r["dedges"][:4])

AXIS="zxzxxzxz"          # node code -> the axis it splits (left: below value, right: above; measured on every leaf of C1_4)
def rects(r):
    """leaf index -> (x0,x1,z0,z1,y) in the room's own cm; a leaf is one box of the walkable floor."""
    out={}; sys.setrecursionlimit(10000); mn,rs=r["min"],r["res"]
    def go(n,b):
        if n==0: return
        if n<0:
            lf=r["leaves"][-n]; X=lambda v: mn[0]+v*rs[0]; Z=lambda v: mn[2]+v*rs[2]
            out.setdefault(-n,[]).append((X(b[0]),X(b[1]),Z(b[2]),Z(b[3]),mn[1]+lf[4]*rs[1])); return
        v,c,l,h=r["nodes"][n]
        if AXIS[c]=="x": go(l,(b[0],min(b[1],v),b[2],b[3])); go(h,(max(b[0],v),b[1],b[2],b[3]))
        else: go(l,(b[0],b[1],b[2],min(b[3],v))); go(h,(b[0],b[1],max(b[2],v),b[3]))
    W=(r["max"][0]-mn[0])/rs[0]; H=(r["max"][2]-mn[2])/rs[2]
    for root in r["layers"]: go(root,(0,W,0,H))
    return out
def parts(r):
    """connected components of the leaves: leaf -> number"""
    comp={}; k=0
    for s in range(2,len(r["leaves"])):
        if s in comp: continue
        k+=1; st=[s]; comp[s]=k
        while st:
            i=st.pop(); n,f=r["leaves"][i][:2]
            for j,_ in r["edges"][f:f+n]:
                if j not in comp: comp[j]=k; st.append(j)
    return comp
