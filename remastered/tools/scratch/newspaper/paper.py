from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps,ImageChops
import numpy as np, random
FD='C:/Windows/Fonts/'; F=lambda n,s:ImageFont.truetype(FD+n,s)
INK=(34,30,26); PAPER=(228,218,196); W,H=1000,1340
def sketch(box,out):                                              # pencil look: dodge + soft shading, white background
    im=Image.open('src.jpg').crop(box).resize((out[0]*2,out[1]*2),Image.LANCZOS); g=ImageOps.autocontrast(im.convert('L').filter(ImageFilter.GaussianBlur(1.6)),cutoff=1)
    a=np.asarray(g).astype(float); b=np.asarray(ImageOps.invert(g).filter(ImageFilter.GaussianBlur(11))).astype(float); d=np.clip(a*255/(256-b),0,255)
    rng=np.random.default_rng(4); n=rng.normal(0,1,a.shape); n=np.asarray(Image.fromarray(((n+3)*42).clip(0,255).astype('u1')).rotate(38).filter(ImageFilter.GaussianBlur(1.0))).astype(float)-126
    s=np.minimum(d,150+a*.55)+n*.55*(1-a/300); h,w=a.shape; y,x=np.mgrid[0:h,0:w]
    k=np.maximum(((x-w*.5)/(w*.122))**2+((y-h*.33)/(h*.285))**2, 0); body=((x-w*.5)/(w*.42))**2+((y-h*1.08)/(h*.47))**2
    m=np.clip((1.08-np.minimum(k,body))*9,0,1); s=s*m+250*(1-m); return Image.fromarray(s.clip(0,255).astype('u1')).resize(out,Image.LANCZOS)
def tint(g): return ImageOps.colorize(g,INK,PAPER)
def halftone(box,out):
    g=ImageOps.autocontrast(Image.open('src.jpg').convert('L').crop(box).resize(out),cutoff=2); a=np.asarray(g).astype(float); y,x=np.mgrid[0:out[1],0:out[0]]; t=(np.sin((x+y)*.9)+np.sin((x-y)*.9))*48
    return tint(Image.fromarray(((a*.75+45+t*.75)).clip(0,255).astype('u1')))
def wrap(d,t,f,w):
    L=[]
    for par in t.split('\n'):
        c=''
        for z in par.split():
            if d.textlength((c+' '+z).strip(),font=f)<=w: c=(c+' '+z).strip()
            else: L.append(c); c=z
        L.append(c)
    return L
def text(d,x,y,w,t,f,lh,center=False):
    for l in wrap(d,t,f,w): d.text((x+(w-d.textlength(l,font=f))/2 if center else x,y),l,font=f,fill=INK); y+=lh
    return y
def page(head,sub,pic,cap,cols,ads,side):
    im=Image.new('RGB',(W,H),PAPER); d=ImageDraw.Draw(im); M=46
    d.text((M,24),'No. 4,747',font=F('georgiai.ttf',18),fill=INK); d.text((W-M-150,24),'Price: 4 dollars 70',font=F('georgiai.ttf',18),fill=INK)
    t='THE HARBOUR LANTERN'; f=F('timesbd.ttf',66); d.text(((W-d.textlength(t,font=f))/2,36),t,font=f,fill=INK)
    d.line((M,118,W-M,118),fill=INK,width=3); d.line((M,146,W-M,146),fill=INK,width=1); t='Hong Kong  -  morning edition  -  rain later'; f=F('georgiai.ttf',17); d.text(((W-d.textlength(t,font=f))/2,121),t,font=f,fill=INK)
    s=96
    while max(d.textlength(l,font=F('timesbd.ttf',s)) for l in head)>W-2*M: s-=2
    y=156
    for l in head: f=F('timesbd.ttf',s); d.text(((W-d.textlength(l,font=f))/2,y),l,font=f,fill=INK); y+=int(s*1.0)
    y=text(d,M,y+10,W-2*M,sub,F('georgiai.ttf',26),32,True)+8; d.line((M,y,W-M,y),fill=INK,width=1); y+=16
    cw=(W-2*M-2*24)//3; px=M+cw+24; im.paste(pic,(px,y)); d.rectangle((px,y,px+pic.width-1,y+pic.height-1),outline=INK,width=2); yy=text(d,px,y+pic.height+8,pic.width,cap,F('georgiai.ttf',17),21)
    b=F('times.ttf',21); text(d,M,y,cw,cols[0],b,25); half=(pic.width-24)//2
    text(d,px,yy+10,half,cols[1],b,25); text(d,px+half+24,yy+10,half,cols[2],b,25)
    ay=H-222; d.line((M,ay-10,W-M,ay-10),fill=INK,width=3); aw=(W-2*M-2*20)//3
    for i,(a,c) in enumerate(ads):
        x=M+i*(aw+20); d.rectangle((x,ay,x+aw,H-40),outline=INK,width=3 if i!=1 else 1); yy=text(d,x+12,ay+14,aw-24,a,F('timesbd.ttf',31),34,True); text(d,x+16,yy+10,aw-32,c,F('georgia.ttf',18),24,True)
    rng=np.random.default_rng(1); a=np.asarray(im).astype(float)+rng.normal(0,5,(H,W,1)); yv,xv=np.mgrid[0:H,0:W]; e=np.minimum(np.minimum(xv,W-xv),np.minimum(yv,H-yv)); a*=(0.86+.14*np.clip(e/90,0,1))[...,None]
    return Image.fromarray(a.clip(0,255).astype('u1'))
PW=(W-92-48)//3*2+24
bad=page(['MADMAN LOOSE','AT FISH RESTAURANT'],'Eleven dead, 63 bullets counted, and not one apology to the chef',tint(sketch((500,205,762,400),(PW,500))),'Police drawing of the man, from three witnesses. "He was very bald," said one.',
 ['CHEUNG CHAU. Police closed the street last night after a man in a dark suit shot his way through a well known fish restaurant.\n \nOfficers found eleven bodies, six of them guards and two of them guests.\n \nThey also counted 63 bullet casings, all from the same Uzi. "He left them everywhere," said an inspector. "It took us until breakfast."',
  'Nine pools of blood, four broken windows and 41 bullet holes were noted. The aquarium did not make it.',
  'The gun matches one used in Kowloon last week. Anyone who knows this man should not ask him about it.'],
 [('BALD? SO WHAT.','Lucky Wong\'s hats. Hides everything, even bar codes.'),('CLEANERS WANTED','Fish restaurant, one night only. Bring your own mop. A big mop.'),('ROOM FREE','Quiet street. It was quiet until yesterday.')],None)
good=page(['TRIAD MAN MISSES','HIS OWN DINNER'],'Table for eight, seven came. Police: "Nothing happened here."',halftone((112,196,498,449),(PW,450)),'The street last night. Our photographer was asked what he wanted a picture of.',
 ['CHEUNG CHAU. A guest of honour did not turn up for dinner at a well known fish restaurant last night.\n \nHis car was still outside. His soup was served, and later eaten by someone else.\n \nPolice looked in the street, the kitchen and the yard. They found no body, no blood and no bullet. "The floor was cleaner than usual," the owner said.',
  'Friends say he may have gone on a trip. He took no bag, no passport and no shoes.',
  'Street workers report a smell from a sewer near the top road. The city will look at it in spring.'],
 [('LOST','One dinner guest. Red Dragon tie pin. No reward, please stop calling.'),('LUCKY WONG\'S','Hats for every head. New: mops.'),('SEWER COVERS','Heavy, silent, no questions. Since 1974.')],None)
bad.save('bad.png'); good.save('good.png'); bg=Image.new('RGB',(2160,1460),(24,22,20)); bg.paste(bad,(50,60)); bg.paste(good,(1110,60)); bg.save('both.jpg',quality=90)
