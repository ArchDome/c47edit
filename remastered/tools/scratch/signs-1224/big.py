import sys
from PIL import Image
S='J:/GameDev/C47/source-art/textures/original_all/'
def up(n,b=None,k=20,f=0):
    o=Image.open(S+n+'.png').convert('RGBA');g=Image.new('RGBA',o.size,(60,110,60,255));g.alpha_composite(o);g=g.convert('RGB')
    if b:g=g.crop(b)
    return g.resize((g.width*k,g.height*k),f)
def row(out,ims):
    W=sum(i.width+10 for i in ims);H=max(i.height for i in ims);s=Image.new('RGB',(W,H));x=0
    for i in ims:s.paste(i,(x,0));x+=i.width+10
    s.save(out)
row('b_sign04.png',[up('Sign_04',None,24),up('Sign_04',None,24,3)])
row('b_posters.png',[up('Posters_01',None,24),up('Posters_01',None,24,3)])
row('b_posters2.png',[up('Posters_02',None,24),up('Posters_02',None,24,3)])
row('b_misc.png',[up('Sign_06',None,24),up('Sign_06',None,24,3)])
row('b_misc2.png',[up('Sign_08',(28,0,128,32),14),])
row('b_misc3.png',[up('Sign_07',None,20),up('Sign_07',None,20,3)])
row('b_cal.png',[up('Calligraphy_01',(0,0,64,130),9,3),up('Calligraphy_01',(0,126,64,256),9,3)])
row('b_notice.png',[up('C3_SignNotice_04',None,12),up('C3_TrafficSign_03',None,16)])
