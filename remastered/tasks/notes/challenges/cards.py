"""Example of the challenge cards: locked (black and white, blurred) above, unlocked below. python cards.py -> cards.jpg"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps
import os
R="J:/GameDev/C47/tools/test-results/"; H=os.path.dirname(os.path.abspath(__file__)); W="C:/Windows/Fonts/"
T=ImageFont.truetype(W+"segoeuib.ttf",30); D=ImageFont.truetype(W+"segoeui.ttf",22); S=ImageFont.truetype(W+"segoeuib.ttf",24)
C=[("C1_2_ingame.png",(0,0,1,1),"Company Driver","Plant the bomb dressed as\nthe chauffeur.",None,"Dec 27  -  Professional"),
   ("C4_2_ingame.png",(.0,.0,1,1),"Lost in the Green","Cross the whole jungle without\nalarming one soldier.",None,"Dec 27  -  Normal"),
   ("C2_2_ingame.png",(0,.12,1,1),"Dry Feet","Reach the ship from buoy to buoy\nwithout touching the water.",("Secret","A true gentleman never\nruins his shoes."),"Dec 27  -  Easy")]
cw,ch,pw,ph=500,440,460,259; o=Image.new('RGB',(3*cw+20,2*ch+110),(6,16,12)); d=ImageDraw.Draw(o)
for r,(lab,y) in enumerate((("Locked",10),("Unlocked",ch+60))):
    d.text((30,y),lab,font=S,fill=(120,220,150))
    for i,(f,b,n,t,sec,when) in enumerate(C):
        a=Image.open(R+f).convert('RGB'); w,h=a.size; a=a.crop((int(b[0]*w),int(b[1]*h),int(b[2]*w),int(b[3]*h))); a=ImageOps.fit(a,(pw,ph)); a=ImageOps.autocontrast(a,cutoff=(1,.3)) 
        x0,y0=20+i*cw,y+40; d.rectangle((x0,y0,x0+cw-20,y0+ch-60),fill=(10,34,24),outline=(45,110,75) if r==0 else (110,240,150),width=2)
        if r==0: a=ImageOps.grayscale(a.filter(ImageFilter.GaussianBlur(11))).point(lambda v:int(v*.75)).convert('RGB')
        o.paste(a,(x0+10,y0+10)); nm,tx=(sec if r==0 and sec else (n,t)); ink=(150,170,158) if r==0 else (235,250,240)
        d.text((x0+14,y0+ph+16),nm,font=T,fill=ink); d.multiline_text((x0+14,y0+ph+54),tx,font=D,fill=(130,150,138) if r==0 else (190,215,200),spacing=2)
        if r: d.text((x0+cw-34,y0+ph+24),when,font=ImageFont.truetype(W+"segoeui.ttf",17),fill=(110,240,150),anchor='ra')
o.save(H+'/cards.jpg',quality=92)
