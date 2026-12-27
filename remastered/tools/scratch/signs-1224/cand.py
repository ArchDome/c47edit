import sys,re; sys.path.insert(0,'tools')
import numpy as np, c47_tex_fringe as Q, c47_tex_upscale as U
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
P='J:/GameDev/C47/mod/assets/textures/'
def worst(o,p,win=24):
    lo,hi=Q.envelope(o,p.size);l=np.array([.299,.587,.114]);a=np.asarray(p.convert('RGB')).astype(float)@l
    x=((a-hi@l>Q.OVER)&(hi@l-lo@l>=Q.EDGE)).astype(float);k=p.width/o.width
    w=min(win,o.width,o.height);s=ndi.uniform_filter(x,int(w*k));y,xx=np.unravel_index(s.argmax(),s.shape)
    x0=int(np.clip(xx/k-w/2,0,o.width-w));y0=int(np.clip(y/k-w/2,0,o.height-w));return (x0,y0,x0+w,y0+w)
if __name__=='__main__':
    names=sys.argv[2:];C=230;c=4;r=(len(names)+c-1)//c;S=Image.new('RGB',(c*(2*C+14),r*(C+18)));d=ImageDraw.Draw(S)
    for i,n in enumerate(names):
        o=Image.open(U.SRC+'/'+n+'.png');p=Image.open(P+n+'.png');b=worst(o,p);k=p.width/o.width
        x,y=(i%c)*(2*C+14),(i//c)*(C+18);d.text((x,y+3),n,fill='white')
        S.paste(o.convert('RGB').crop(b).resize((C,C),0),(x,y+16));S.paste(p.convert('RGB').crop([int(k*v) for v in b]).resize((C,C),3),(x+C+4,y+16))
    S.save(sys.argv[1])
