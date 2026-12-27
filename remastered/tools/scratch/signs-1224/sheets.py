import os,sys;sys.path[:0]=['tools',sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.abspath(__file__))]  # folder with cand.py: argument, else this script's own
import os,numpy as np,c47_tex_options as O,c47_tex_fringe as Q
from PIL import Image,ImageDraw,ImageFont
from cand import worst
OUT='J:/GameDev/C47/tools/test-results/owner-1224/round2/';os.makedirs(OUT,exist_ok=True)
F=lambda s:ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',s)
def rgb(im):
    im=im.convert('RGBA');b=Image.new('RGBA',im.size,(70,70,70,255));b.alpha_composite(im);return b.convert('RGB')
def sheet(name,cols,rows,W=420,H=420,lab=250):
    S=Image.new('RGB',(lab+len(cols)*(W+10),56+len(rows)*(H+10)),(25,25,25));d=ImageDraw.Draw(S)
    for i,c in enumerate(cols):d.text((lab+i*(W+10)+6,12),c,font=F(22),fill='white')
    for j,(t,ims) in enumerate(rows):
        y=56+j*(H+10);d.multiline_text((10,y+8),t,font=F(20),fill='white')
        for i,im in enumerate(ims):S.paste(im.resize((W,H),Image.BICUBIC),(lab+i*(W+10),y))
    S.save(OUT+name);print(OUT+name,S.size)
def crop(im,b,o):k=im.width/o.width;return rgb(im).crop([int(k*v) for v in b])
L=[('C3_SignNotice_04','Door notice',(6,27,54,51)),('C3_TrafficSign_03','Traffic sign',(14,14,62,38)),('Sign_04','Street sign\n(Hong Kong)',(4,2,28,14)),('Posters_01','Wall poster',(2,2,26,14)),('C1_Sign_02','Warning triangle\n(Hong Kong)',(6,14,30,26)),('Ship_Sign_01_galley','Ship sign, galley',None),('C5_Sign_01','Hospital sign',None),('C2_Sign_01b','Harbour sign',None),
('C3_AreaSign_01a','Pool women\n(your pick:\nthe middle one)',(20,12,68,36)),('C3_RoadSign_02','Street name\n(your pick:\nthe middle one)',(4,16,52,40)),('C3_Sign_01a','EXIT\n(your pick:\nthe middle one)',(2,8,30,22))]
rows=[]
for n,t,b in L:
    o=O.source(n)
    if not b:
        x=worst(o,O.smooth(o,False));h=(x[3]-x[1])//2;b=(x[0],x[1]+h//2,x[2],x[1]+h//2+h)
    rows.append((t+'\n\n'+n,[crop(o.resize((o.width*8,o.height*8),2),b,o),crop(O.smooth(o,False),b,o),crop(O.smooth(o),b,o)]))
sheet('fringe_signs_before_after.png',['Original game','Smooth version, before the fix','Fixed: no fringes'],rows,W=560,H=280)
P='J:/GameDev/C47/mod/assets/textures/';rows=[]
def held(o,p):
    im=o.convert('RGBA')
    if im.getextrema()[3][0]<128:im,_=O.U.dilate_rgba(im)
    lo,hi=Q.envelope(im,p.size);r=Image.fromarray((np.clip(np.asarray(p.convert('RGB')),lo,hi)+.5).astype(np.uint8)).convert('RGBA');r.putalpha(p.convert('RGBA').getchannel('A'));return r
for n in ['C0_MAPSymbol_05','C0_MAPSymbol_09','C3_Vacuum_01','Wrhs_Lamp_03','C3_Fridge_02c','C3_Wall_11c','Dresser_02','Bar_02','Floor_53a','C3_Metal_02']:
    o=O.source(n);p=Image.open(P+n+'.png')
    if not Q.measure(o,p):print('none',n);continue
    x=worst(o,p);h=(x[3]-x[1])//2;m=Q.measure(o,p);b=x
    rows.append((n+'\n%.0f %% of the edges'%m['light'],[crop(o.resize((o.width*8,o.height*8),2),b,o),crop(p,b,o),crop(held(o,p),b,o)]))
sheet('fringe_other_textures_before_after.png',['Original game','Now in the mod','Same, held to the original'],rows,W=330,H=330)
