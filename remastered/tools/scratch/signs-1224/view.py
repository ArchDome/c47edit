import sys,os
W=r"J:/GameDev/C47/.claude/worktrees/agent-a284ac88656a8bbe8/tools"; sys.path.insert(0,W)
import c47_tex_upscale as U
from PIL import Image,ImageDraw
OUT=W+"/../mod/assets/textures_redraw/"; S=os.path.dirname(os.path.abspath(__file__))
def comp(im):
    b=Image.new("RGBA",im.size,(120,120,110,255)); return Image.alpha_composite(b,im.convert("RGBA")).convert("RGB")
def src(n): return comp(Image.open(os.path.join(U.SRC,n+".png")))
def new(n): return comp(Image.open(OUT+n+".png"))
def row(rows,h,out):
    ims=[]
    for o,ns in rows:
        a=src(o); print(o,a.size); L=[a.resize((round(a.width*h/a.height),h),Image.NEAREST)]+[(lambda b:b.resize((round(b.width*h/b.height),h),Image.LANCZOS))(new(n)) for n in ns]
        ims.append(L)
    w=max(sum(i.width+10 for i in L) for L in ims); s=Image.new("RGB",(w,(h+10)*len(ims)),(255,0,255)); y=0
    for L in ims:
        x=0
        for i in L: s.paste(i,(x,y)); x+=i.width+10
        y+=h+10
    s.save(S+"/"+out); print(out,s.size)
if __name__=="__main__":
    row([(n,[n]) for n in('C1_Sign_01','C1_Sign_01a','C1_Sign_01b','C1_Sign_01c')],420,'board.png')
    row([('C3_SignNotice_04',['C3_SignNotice_04'])],480,'notice.png'); row([('C3_TrafficSign_03',['C3_TrafficSign_03'])],760,'lorry.png')
    row([('Sign_04',['Sign_04','Sign_04_b','Sign_04_c'])],1000,'street.png')
    row([('Posters_01',['Posters_01','Posters_01_b','Posters_01_c'])],1000,'p1.png'); row([('Posters_02',['Posters_02','Posters_02_b','Posters_02_c'])],1000,'p2.png')
    row([('Calligraphy_01',['Calligraphy_01'])],1600,'ban.png')
