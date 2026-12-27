"""Plan drawing: rocks all over under Lee Hong's mansion + the dock guard's walk (owner, 2026-12-25). Numbers in cm."""
import math
from PIL import Image, ImageDraw, ImageFont
LEGS=[(x,z) for z in (11000,13000) for x in (-800,-400,0,400,800)]+[(x,z) for x in (-800,800) for z in (11400,11800,12200,12600)]+[(x,z) for x in (-200,200) for z in (11600,12400)]
R={ # name: x, z, radius. 1-5 = already built (outlines in rr_garden_route.py), 4 without its thin post
"1":(-820,10675,95),"2":(-770,10995,130),"3":(-770,11365,138),"4":(-733,11643,75),"5":(-770,11880,120),
"6":(400,10310,110),"7":(400,10620,110),"8":(400,10975,150),"9":(0,10985,150),"10":(-400,11000,150),
"11":(320,11315,105),"12":(200,11620,145),"13":(-200,11620,145),"14":(-505,11540,95),
"15":(200,11965,110),"16":(200,12320,150),"17":(-200,12360,150),"18":(-480,12225,85),"19":(-770,12210,125),
"20":(660,11225,95),"21":(790,11510,130),"22":(790,11860,130),"23":(520,12070,115)}
WEB=[("6","7"),("7","8"),("8","9"),("9","10"),("10","2"),("8","11"),("11","12"),("12","13"),("13","14"),("14","3"),("14","4"),("12","15"),
("15","16"),("16","17"),("17","18"),("18","19"),("19","5"),("8","20"),("20","21"),("21","22"),("22","23"),("23","15"),("1","2"),("2","3"),("3","4"),("4","5")]
for a,b in WEB:
    A,B=R[a],R[b]; g=math.dist(A[:2],B[:2])-A[2]-B[2]
    if not 70<=g<=110: print("gap",a,b,round(g))
S=.42; X0,Z1=-2050,13250; W,H=1900,1500
def p(x,z): return ((x-X0)*S,(Z1-z)*S)
im=Image.new("RGB",(W,H),(38,72,88)); d=ImageDraw.Draw(im)
F=lambda n:ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",n)
def box(x0,z0,x1,z1,**k): a=p(x0,z1); b=p(x1,z0); d.rectangle([*a,*b],**k)
def txt(x,z,s,c=(255,255,255),n=22,an="mm"): d.text(p(x,z),s,font=F(n),fill=c,anchor=an,stroke_width=3,stroke_fill=(10,20,25))
box(-1000,10800,1000,13200,fill=(52,60,74),outline=(130,140,150))
box(-1200,10900,-1000,12300,fill=(150,112,70)); box(-1600,11500,-1200,11700,fill=(150,112,70)); box(-1200,12110,-1000,12300,fill=(95,95,100))
land=[(-2050,9680),(-1470,9750),(-1310,9975),(-990,10390),(-835,10485),(-725,10470),(-625,10395),(-400,10275),(-100,10075),(280,10045),(300,9850),(550,9525),(800,9400),(800,9000),(-2050,9000)]
d.polygon([p(*q) for q in land],fill=(96,88,72)); d.polygon([p(*q) for q in [(280,10045),(300,9850),(430,9690),(500,9800),(440,10010),(400,10110),(330,10130)]],fill=(214,190,128))
d.polygon([p(*q) for q in [(-1470,9750),(-1310,9975),(-990,10390),(-835,10485),(-725,10470),(-700,10300),(-1040,10095),(-1200,9700)]],fill=(214,190,128))
for n,(x,z,r) in R.items():
    pts=[p(x+r*(1+.06*math.sin(k*2.3+x))*math.cos(k*math.tau/11),z+r*(1+.06*math.sin(k*1.7+z))*math.sin(k*math.tau/11)) for k in range(11)]
    d.polygon(pts,fill=(128,126,118),outline=(215,212,200))
def ln(ps,c,w=5): d.line([p(*q) for q in ps],fill=c,width=w,joint="curve")
C=lambda *n:[R[k][:2] for k in n]
Y=(90,205,255); O=(255,170,60)
ln([(-800,10440)]+C("1","2","3","4","5")+[(-1000,11930)],Y)
ln([(390,10090)]+C("6","7","8","11","12","13","14","4"),O); ln(C("12","15","16","17","18","19")+[(-1010,12190)],O); ln(C("8","9","10","2"),O,3); ln(C("8","20","21","22","23","15"),O,3)
for x,z in LEGS: box(x-30,z-30,x+30,z+30,fill=(58,36,22),outline=(240,215,150))
for n,(x,z,r) in R.items(): txt(x+r*.6,z-r*.6,n,n=17)
G=(255,85,75); ln([(-1100,10980),(-1100,12060)],G,6)
ctr=p(-1100,11600); rr=700*S; d.arc([ctr[0]-rr,ctr[1]-rr,ctr[0]+rr,ctr[1]+rr],-35,35,fill=G,width=3)
for a in (-35,35): d.line([ctr,(ctr[0]+rr*math.cos(math.radians(a)),ctr[1]+rr*math.sin(math.radians(a)))],fill=G,width=2)
for k,(z,l) in enumerate([(11600,"1"),(10980,"2"),(12060,"3")]):
    c=p(-1100,z); d.ellipse([c[0]-15,c[1]-15,c[0]+15,c[1]+15],fill=G,outline="white",width=2); d.text(c,l,font=F(20),fill="white",anchor="mm")
txt(-1100,12245,"lift",n=20); txt(-1410,11600,"dock",n=20); txt(0,13110,"under Lee Hong's mansion",n=24); txt(-1000,9820,"from the drain",Y); txt(560,9900,"from the right",O,22,"lm"); txt(-150,9850,"cliff, front door",n=20)
L=[("Rocks all over + the dock guard's walk",(255,255,255),30),("blue: from the drain (built, not yet tested whole)",Y,22),("orange: new, from the right side",O,22),("dark squares: the mansion's own thick legs",(240,215,150),22),("hide from the dock on their right-hand side",(240,215,150),22),
("",0,14),("THE GUARD (80 seconds, then again)",G,24),("1  centre: looks under the mansion, 14 s",G,22),("2  near end: looks out to sea, 16 s",G,22),("1  centre again: looks under, 14 s",G,22),("3  by the lift: looks out to sea, 17 s",G,22),("",0,14),("While he goes to 2: slip up by the lift, 21 s",(130,235,130),22),("While he goes to 3: climb up at the near end, 21 s",(130,235,130),22),("",0,14),("A plan drawn from the level's numbers,",(190,200,205),19),("not a picture from the game.",(190,200,205),19)]
y=40
for s,c,n in L:
    if s: d.text((1325,y),s,font=F(n),fill=c,stroke_width=2,stroke_fill=(10,20,25))
    y+=n+16
im.save("5-rocks-all-over.png"); print("ok")
