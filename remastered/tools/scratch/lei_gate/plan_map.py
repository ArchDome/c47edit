"""The plan picture: tasks/notes/lei-gate/plan.png (before | after), from the level's own solid faces (re/walkgrid.py)."""
import sys,os,math
T=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,T); sys.path.insert(0,T+"/re")
import walkgrid as W, levelmap as LM, numpy as np
from PIL import Image, ImageDraw
X0,X1,Z0,Z1=1900,7700,-1250,6050; S=6.0
STOCK=LM.FRESH+r"\C1_HongKong\C1_4.zip"; MOD=os.path.join(T,"test-results","lei_gate_C1_4.zip")
F=LM.font(26,True); f=LM.font(20); fs=LM.font(17)
WALK=(120,150,120); HIGHC=(150,140,190); FLOOR=(70,72,78); SOLID=(28,28,32)
POS=[(4926,3290),(4624,5024),(5202,4607),(5805,1580)]
def panel(z,after):
    skip=("IronFenceDoor_01","IronFenceDoor_02") if after else ()
    G=W.Grid(z,(X0,-180,Z0),(X1,620,Z1),20,skip); sm=G.sum
    img=Image.new("RGB",(int((X1-X0)/S),int((Z1-Z0)/S)),SOLID); d=ImageDraw.Draw(img,"RGBA")
    px=lambda x,q:((x-X0)/S,(Z1-q)/S)
    def cells(C,col):
        for a,b in C:
            x,_,q=G.spot((a,b,0)); p=px(x-5,q+5); d.rectangle([p[0],p[1],p[0]+10/S,p[1]+10/S],fill=col)
    cells({k for k,v in G.floors.items() if any(-60<h<240 and G.free(k[0],k[1],h) for h in v)},FLOOR)
    cells({(a,b) for a,b,_ in G.flood([(2750,-20,-150)])},WALK)
    if after:   # the way over the roof: another level
        H=W.Grid(z,(X0,640,Z0),(X1,1560,Z1),20); cells({(a,b) for a,b,_ in H.flood([(4150,705,4250),(3110,700,4250)])},HIGHC+(230,))
    # guards' view: 70 degrees either side of the way he walks, stopped by walls at eye height
    y0=int((150+180)/10); occ=G.sum[:,y0+2,:]>G.sum[:,y0-1,:]
    def cone(p,to,col):
        a0=math.atan2(to[0]-p[0],to[1]-p[1]); pts=[px(*p)]
        for k in range(-35,36):
            a=a0+math.radians(2*k); r=0
            while r<2500:
                r+=20; x,q=p[0]+r*math.sin(a),p[1]+r*math.cos(a)
                if not(X0<x<X1 and Z0<q<Z1): break
                if r>60 and occ[int((x-X0)/10),int((q-Z0)/10)]: break
            pts.append(px(p[0]+r*math.sin(a),p[1]+r*math.cos(a)))
        d.polygon(pts,fill=col)
    if after:
        cone(POS[2],POS[3],(255,140,40,60)); cone(POS[3],POS[0],(255,220,60,60))
    d.rectangle([px(3955,6050)[0],px(0,6050)[1],px(6355,0)[0],px(0,1263)[1]],outline=(220,60,60,255),width=3)
    d.text((px(6370,0)[0],px(0,5950)[1]),"red frame: forbidden\nzone (already there)",font=fs,fill=(240,120,120))
    L=[px(*p) for p in POS+POS[:1]]; d.line(L,fill=(255,170,60,255),width=3)
    for i,p in enumerate(POS):
        x,y=px(*p); d.ellipse([x-8,y-8,x+8,y+8],fill=(255,170,60)); d.text((x+11,y-12),str(i+1),font=f,fill=(255,200,120))
    # roadblock, gate, ladder
    dx=3000 if after else 0
    for a,b,c,e in ((3438,-124,3522,-7),(3324,-396,3374,-268),(3357,-253,3446,-138),(3324,-554,3374,-426),(3515,1,3623,104),(3610+(200 if after else 0),164,3660+(200 if after else 0),292)):
        p,q=px(a+dx,e),px(b*0+c+dx,b); d.rectangle([p[0],p[1],max(q[0],p[0]+4),q[1]],fill=(255,80,60))
    p,q=px(3600+dx,0),px(4000+dx,-400); d.rectangle([*p,*q],outline=(255,80,60),width=3); d.text((p[0]+6,p[1]+22),"hole",font=fs,fill=(255,120,100))
    p,q=px(3242+dx,290),px(4367+dx,-589); d.rectangle([*p,*q],outline=(90,160,255),width=2)
    if after: p,q=px(6302,640),px(7367,285); d.rectangle([*p,*q],outline=(90,160,255),width=2)
    gcol=(80,255,120) if after else (255,80,60)
    p,q=px(5506,1262),px(6092,1240); d.rectangle([p[0],p[1]-2,q[0],q[1]+2],fill=gcol)
    p=px(4225,4250); d.ellipse([p[0]-9,p[1]-9,p[0]+9,p[1]+9],outline=gcol,width=4); r=px(3130,4250); d.ellipse([r[0]-9,r[1]-9,r[0]+9,r[1]+9],outline=gcol,width=4)
    t=lambda x,q,s,c=(255,255,255),ff=f: d.text(px(x,q),s,font=ff,fill=c,stroke_width=3,stroke_fill=(0,0,0))
    t(3300+dx*0.97,-620,"roadblock"+(" (+30 m)" if after else " (shut here)"),(255,140,120)); t(5080,1130 if after else 1150,"gate: opens" if after else "gate: scenery",gcol)
    t(4290,4330,"ladder: up and down" if after else "ladder: down only",gcol); t(2150,-900,"47 starts south",(220,220,220)); t(3050,5700,"kitchen,\nfreezer",(200,200,200),fs)
    t(1950,4700 if after else 4300,"roof (7 m up)",(200,190,240),fs)
    if after:
        way=[(2750,-1200),(2750,-100),(5000,-100),(5750,300),(5790,1400),(5420,2700),(4700,3150),(4300,4250),(3130,4250),(2950,4250)]
        d.line([px(*w) for w in way],fill=(255,255,255,230),width=4)
        for i,(x,q,s) in enumerate(((3200,4500,"A"),(2200,5120,"B"),(4450,4100,"C"),(6300,420,"D"),(3700,60,"E"),(6720,140,"F"))):
            p=px(x,q); d.ellipse([p[0]-14,p[1]-14,p[0]+14,p[1]+14],fill=(200,40,200)); d.text((p[0]-7,p[1]-12),s,font=f,fill=(255,255,255))
    else:
        for x,q,s in ((3200,4500,"A"),(2200,5120,"B"),(4450,4100,"C")):
            p=px(x,q); d.ellipse([p[0]-14,p[1]-14,p[0]+14,p[1]+14],fill=(200,40,200)); d.text((p[0]-7,p[1]-12),s,font=f,fill=(255,255,255))
    b=px(2100,-1130); d.line([b,(b[0]+1000/S,b[1])],fill=(255,255,255),width=3); 
    d.text((b[0]+1000/S+6,b[1]-12),"10 m",font=fs,fill=(255,255,255)); d.text((8,6),"AFTER" if after else "BEFORE (original)",font=F,fill=(255,255,255),stroke_width=3,stroke_fill=(0,0,0))
    return img
a,b=panel(STOCK,0),panel(MOD,1)
leg=["green: where 47 can walk from his start.  violet: the way over the roof (another height).  dark: floor he cannot get to.  blue: invisible wall.  white: the new way.",
     "orange: the yard guard's round 1-2-3-4 (already there, gun drawn).  yellow / orange fans: what he sees (140 degrees) walking 4 to 1 and 3 to 4.",
     "A  a solid sheet nobody sees blocks the top of the stairs: taken out     B  roof edge, west end and stairs: camera spots where nothing is drawn: filled     C  the ladder ends 1.8 m up: extended",
     "D  60-80 cm slit behind the houses: closed     E  old place of the hole in the road (a trap once the street is open): plain road     F  gap in the sawhorses for Lei Ling to run through"]
out=Image.new("RGB",(a.width*2+20,a.height+130),(18,18,20)); out.paste(a,(0,0)); out.paste(b,(a.width+20,0)); d=ImageDraw.Draw(out)
for i,s in enumerate(leg): d.text((10,a.height+8+i*29),s,font=fs,fill=(225,225,225))
p=os.path.join(os.path.dirname(T),"tasks","notes","lei-gate","plan.png"); out.save(p); print(p,out.size)
