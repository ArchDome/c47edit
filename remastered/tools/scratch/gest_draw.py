"""Mannequin sheets of the owner's own games' guard gestures (local look only). gest_draw.py OUT row;row  row = title|game|clip|f1,f2,..(share of the clip 0..1)"""
import sys,re,math; sys.path.insert(0,"J:/GameDev/C47-wt/suspicion-gestures/tools/scratch/sg")
import sglib as L, chin as C, anm_decode as A
from PIL import Image, ImageDraw, ImageFont
B="J:/SteamLibrary/steamapps/common/"
P={"h2":B+"Hitman 2 Silent Assassin/Scenes/C2-1/C2-1__MAIN.ZIP","hc":B+"Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP","c47":"Hitman Codename 47 GOG FRESH/C1_HongKong/C1_4.zip"}
K={}
def pack(g):
    if g not in K: K[g]=L.load(g,P[g])
    return K[g]
def tracks(an,i,m):
    _,bo,r,p,_=A.decode(an,i,m); return {C.key(an.name_at(x[0])):(q,w) for x,q,w in zip(bo,r,p) if x[1] is not None}   # a joint the clip does not move keeps its place
PAR=dict(BIP="GROUND",PELVIS="BIP",SPINE="PELVIS",SPINE1="SPINE",NECK="SPINE1",HEAD="NECK")
for q in "LR": PAR.update({q+" CLAVICLE":"NECK",q+" UPPERARM":q+" CLAVICLE",q+" FOREARM":q+" UPPERARM",q+" HAND":q+" FOREARM",q+" THIGH":"PELVIS",q+" CALF":q+" THIGH",q+" FOOT":q+" CALF",q+" TOE":q+" FOOT"})
def par(k):
    m=re.match(r"([LR]) FINGER(\d)(\d?)$",k)
    if m: return m[1]+" HAND" if not m[3] else m[1]+" FINGER"+m[2]+(str(int(m[3])-1) if m[3]!="1" else "")
    return PAR.get(k)
mul,app=C.mul,C.app
T=lambda M:[list(x) for x in zip(*M)]
def glob(tr,f,k,c):
    """world rotation of bone k (only rotations; bones a game lacks are passed over)"""
    if k in c: return c[k]
    M=L.qm(tr[k][0][min(f,len(tr[k][0])-1)]); q=par(k)
    while q and q not in tr: q=par(q)
    if q: M=mul(glob(tr,f,q,c),M)
    c[k]=M; return M
b=pack("c47"); base=tracks(b,1,dict(b.records(1))["Stand_Relaxed"]); BG={}
for k in base: glob(base,0,k,BG)
REST={"c47":base}; COR={}
I3=[[1,0,0],[0,1,0],[0,0,1]]
def rest(g):
    if g not in REST:
        an=pack(g); REST[g]=tracks(an,1,dict(an.records(1))["Stand_Relaxed"])
    if g not in COR: COR[g]=None if g=="c47" else mul(T(glob(REST[g],0,"PELVIS",{})),BG["PELVIS"])
    return REST[g],COR[g]
def clip(g,n):
    an=pack(g); r={x.lower():m for x,m in an.records(1)}; r0,cor=rest(g); m=r[n.lower()]; u=tracks(an,1,m); nf=max(len(v[0]) for v in u.values())
    tr={k:(v[0][:1]*nf,v[1][:1]*nf) for k,v in r0.items()}; tr.update(u); return (tr,cor),nf,1
def pose(tc,f):
    """{bone: (world matrix, world place on C47's body)}; the joints' own turns are the same in the three games, only the hips' axes differ"""
    tr,cor=tc; X={"GROUND":(I3 if cor else L.qm(tr["GROUND"][0][f]),[0,0,0])}
    def go(k):
        if k in X: return X[k]
        q=par(k)
        if q not in base and q!="GROUND": q="NECK"
        PM,PP=go(q); at=[a+d for a,d in zip(PP,app(PM,base[k][1][0]))]
        if cor and k=="BIP": M=I3
        elif cor and k=="PELVIS": M=mul(glob(tr,f,k,{}),cor)
        elif k in tr: M=mul(PM,L.qm(tr[k][0][f]))
        elif k=="NECK": M=PM
        else: M=mul(PM,L.qm(base[k][0][0]))
        X[k]=(M,at); return X[k]
    for k in base: go(k)
    return X
F=lambda s:ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",s)
W,H,SS=300,430,2
def fig(tr,f,yaw=-28):
    im=Image.new("RGB",(W*SS,H*SS),(236,234,229)); d=ImageDraw.Draw(im); c={}; X=pose(tr,f)
    o=X["PELVIS"][1]; a=math.radians(yaw)
    def pr(v):
        x,y,z=[v[j]-o[j] for j in range(3)]; u=x*math.cos(a)+z*math.sin(a); w=-x*math.sin(a)+z*math.cos(a)
        return (W/2+u*2.15)*SS,(H*.50-y*2.15)*SS,w
    S=[]
    for q in X:
        pa=par(q)
        if not pa or pa not in X or q=="PELVIS" or q in("GROUND","BIP") or pa in("GROUND","BIP"): continue
        k=q.upper(); r=3.2 if "FINGER" in k else 5 if "HAND" in k else 6.4 if "FOREARM" in k or "ARM" in k else 7.5 if "CALF" in k or "FOOT" in k or "TOE" in k else 9 if "THIGH" in k else 13 if "SPINE" in k or "NECK" in k or "PELVIS" in k else 7
        if "HEAD" in k: r=6
        u,v=pr(X[pa][1]),pr(X[q][1]); side=q[:2]
        col=(196,92,58) if side=="L " else (52,96,150) if side=="R " else (92,92,98)
        if "FINGER" in k or "HAND" in k: col=tuple(min(255,int(t*1.25)) for t in col)
        S.append(((u[2]+v[2])/2,"l",u,v,r,col))
    M,O=X["HEAD"]; top=[O[j]+M[j][0]*9 for j in range(3)]; t=pr(top); S.append((t[2],"h",t,None,11,(214,176,150)))
    for z,k,u,v,r,col in sorted(S,key=lambda s:s[0]*SG):
        R=r*2.15*SS/1.9
        if k=="l":
            d.line([u[:2],v[:2]],fill=(40,40,44),width=int(2*R+4)); d.line([u[:2],v[:2]],fill=col,width=int(2*R))
            for e in(u,v): d.ellipse([e[0]-R,e[1]-R,e[0]+R,e[1]+R],fill=col)
        else: d.ellipse([u[0]-R,u[1]-R*1.25,u[0]+R,u[1]+R*1.25],fill=col,outline=(40,40,44),width=3); HD=u
    # nose: the face axis
    n=max(range(3),key=lambda e:FX[e]); s=[top[j]+M[j][n]*FS*13 for j in range(3)]; e=pr(s); d.line([HD[:2],e[:2]],fill=(120,40,30),width=6)
    return im.resize((W,H),Image.LANCZOS)
SG=1; FX=(0,1,0); FS=1
YAW=-28
if __name__=="__main__":
    if len(sys.argv)>3: YAW=float(sys.argv[3])
    out,rows=sys.argv[1],sys.argv[2].split(";"); O=[]
    for r in rows:
        t,g,n,fr=r.split("|"); tr,nf,i=clip(g,n); fs=[int(float(x)*(nf-1)) for x in fr.split(",")]
        im=Image.new("RGB",(W*len(fs),H+44),(28,28,30)); d=ImageDraw.Draw(im); d.text((12,8),"%s   (%s, %.1f s)"%(t,n,nf/25),font=F(20),fill="white")
        for k,f in enumerate(fs): im.paste(fig(tr,f,YAW),(W*k,44)); d.text((W*k+8,H+14),"%.1f s"%(f/25),font=F(16),fill=(60,60,60))
        O.append(im)
    w=max(i.width for i in O); S=Image.new("RGB",(w,sum(i.height for i in O)),(28,28,30)); y=0
    for i in O: S.paste(i,(0,y)); y+=i.height
    S.save(out); print(out,S.size)
