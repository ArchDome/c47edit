# Knife throw: old flight (throw_any.rs: speed_for, 1620 cm/s2, LiftDeg 12, camera level) against the new proposal. Draws old-new.png.
import math
from PIL import Image, ImageDraw, ImageFont
H=140.0; G0=1620.0; L0=math.radians(12)
def old_speed(rng):
    s,c=math.sin(L0),math.cos(L0); lo,hi=10,20000
    for _ in range(40):
        v=(lo+hi)/2
        if v*c/G0*(v*s+math.sqrt(v*v*s*s+2*G0*H))<rng: lo=v
        else: hi=v
    return v
V,G,ZERO=2000.0,981.0,800.0            # 20 m/s, real gravity, crosses the aim point at 8 m
sin2=G*ZERO/(V*V); EL=math.asin(sin2)/2
def new(x): t=x/(V*math.cos(EL)); return V*math.sin(EL)*t-G/2*t*t, t
v0=old_speed(750-40)
def old(x): t=x/(v0*math.cos(L0)); return v0*math.sin(L0)*t-G0/2*t*t, t
if __name__=="__main__":
    print("old full charge %.1f m/s; new lift %.1f deg"%(v0/100,math.degrees(EL)))
    for x in (200,400,600,800,1000,1200,1500): print(x/100,"m new %+4.0f cm %.2f s"%new(x),"| old %+4.0f cm %.2f s"%old(x))
    assert abs(new(800)[0])<1
    W,Ht=1280,980; im=Image.new("RGB",(W,Ht),(24,26,30)); d=ImageDraw.Draw(im)
    F=lambda n:ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",n)
    INK,DIM,OLD,NEW=(235,235,235),(150,155,162),(232,140,70),(90,185,240)
    d.text((50,28),"Knife throw: from button to hit",font=F(36),fill=INK)
    d.text((50,76),"Guard 6 metres away. Time in seconds.",font=F(22),fill=DIM)
    X=lambda t:230+t*480
    def bar(y,name,col,parts):
        d.text((50,y+10),name,font=F(26),fill=INK); t=0
        for i,(s,txt) in enumerate(parts):
            d.rectangle((X(t)+1,y,X(t+s)-1,y+52),fill=tuple(int(c*(1-.12*i)) for c in col)); 
            w=d.textlength(txt,font=F(18)); 
            if w<s*480-6: d.text((X(t)+(s*480-w)/2,y+14),txt,font=F(18),fill=(15,15,18))
            t+=s
        d.text((X(t)+10,y+10),"%.1f s"%t,font=F(26),fill=INK)
    bar(120,"Today",OLD,[(.2,"wait"),(.6,"wind up for full power"),(.43,"let go of knife"),(old(600)[1],"flight")])
    bar(190,"New",NEW,[(.15,"arm"),(new(600)[1],"flight")])
    d.text((50,300),"Flight, seen from the side",font=F(36),fill=INK)
    d.text((50,348),"Dashed line = where you aim. New: on target up to 8 m, then you aim higher.",font=F(22),fill=DIM)
    S=72; gx=90; gy=760; P=lambda x,y:(gx+x/100*S,gy-(H+y)/100*S*1.9)
    d.line((gx-30,gy,W-40,gy),fill=DIM,width=2)
    for m in range(0,16,2): d.text((gx+m*S-12,gy+10),"%d m"%m,font=F(20),fill=DIM)
    for x in range(0,1500,40): d.line((P(x,0),P(x+20,0)),fill=(110,115,122),width=2)
    for m in (4,8,12,15):                                  # people 180 cm tall
        x=gx+m*S; top=gy-1.8*S*1.9; d.rounded_rectangle((x-13,top+44,x+13,gy),8,fill=(62,66,74)); d.ellipse((x-14,top,x+14,top+38),fill=(62,66,74))
    for fn,col in ((old,OLD),(new,NEW)):
        pts=[P(x,fn(x)[0]) for x in range(0,1501,10) if fn(x)[0]>-H]; d.line(pts,fill=col,width=5)
    d.text((330,gy-60),"today",font=F(24),fill=OLD); d.text(P(1010,40),"new",font=F(24),fill=NEW)
    y=830
    for ln in ("Up to 8 m: it lands within about 20 cm of where you aim.","12 m: it drops about %d cm, aim at the head.   15 m: %.1f m, aim above him."%(-new(1200)[0],-new(1500)[0]/100),"Always the same speed, so the drop is always the same and you can learn it."):
        d.text((50,y),ln,font=F(24),fill=INK); y+=40
    im.save("old-new.png")
