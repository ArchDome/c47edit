import numpy as np,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.stdout.reconfigure(encoding='utf-8')
S='J:/GameDev/C47/source-art/textures/original_all/';FD='J:/GameDev/C47/tools/test-results/owner-1224/fonts/'
chars=[]
for a in range(0xA4,0xC7):
    for b in list(range(0x40,0x7F))+list(range(0xA1,0xFF)):
        try:c=bytes([a,b]).decode('big5')
        except:continue
        if '\u4e00'<=c<='\u9fff':chars.append(c)
fonts={'kai':FD+'kai/TW-Kai-98_1.ttf','wk':FD+'LXGWWenKaiTC-Medium.ttf','hei':'C:/Windows/Fonts/msyhbd.ttc','song':'C:/Windows/Fonts/simsun.ttc'}
_g={}
def glyph(f,c):
    if (f,c) in _g:return _g[f,c]
    F=_g.setdefault(f,ImageFont.truetype(fonts[f],96));im=Image.new('L',(140,140));ImageDraw.Draw(im).text((20,14),c,font=F,fill=255);b=im.getbbox()
    _g[f,c]=im.crop(b) if b else None;return _g[f,c]
def cell(n,b):
    o=Image.open(S+n+'.png').convert('RGBA');g=np.asarray(o.convert('L')).astype(float)[b[1]:b[3],b[0]:b[2]]
    return np.percentile(g,90)-g
def norm(a):a=a-a.mean();return a/(np.linalg.norm(a)+1e-6)
def match(t,fs,cs=chars,bold=(0,5),top=12):
    h,w=t.shape;T=norm(t);R=[]
    for c in cs:
        best=-1
        for f in fs:
            g=glyph(f,c)
            if g is None:continue
            for bd in bold:
                gg=g.filter(ImageFilter.MaxFilter(bd)) if bd else g
                for (x0,y0,x1,y1) in ((0,0,w,h),(.5,.5,w-.5,h-.5),(1,0,w,h),(0,0,w-1,h),(0,1,w,h),(0,0,w,h-1)):
                    k=4;C=Image.new('L',(w*k,h*k));C.paste(gg.resize((max(1,int((x1-x0)*k)),max(1,int((y1-y0)*k))),Image.BILINEAR),(int(x0*k),int(y0*k)))
                    s=float((norm(np.asarray(C.resize((w,h),Image.BOX)).astype(float))*T).sum());best=max(best,s)
        R.append((best,c))
    R.sort(reverse=True);return R[:top],R
def show(t,top):print(t,' '.join('%s%.2f'%(c,s) for s,c in top),flush=True)
