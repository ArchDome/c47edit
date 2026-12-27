from view import *
import numpy as np
from PIL import ImageFont
o=np.asarray(src('Sign_04').convert('L')).astype(float)
import glob
FT=[f for f in (r"C:\Windows\Fonts\YuGothB.ttc",r"C:\Windows\Fonts\msgothic.ttc",r"C:\Windows\Fonts\msyhbd.ttc",r"C:\Windows\Fonts\msyh.ttc") if os.path.exists(f)]
def g(c,f,cache={}):
    if (c,f) not in cache:
        i=Image.new("L",(500,560)); ImageDraw.Draw(i).text((50,60),c,font=ImageFont.truetype(f,380),fill=255); cache[c,f]=i.crop(i.getbbox()) if i.getbbox() else None
    return cache[c,f]
def cell(c,f,h,y0=0.0,full=True):
    return np.asarray(g(c,f).resize((14*8,int(h*8)),3))
def score(c,i,f):
    """best correlation of a character with slot i over small shifts/heights"""
    best=-1; p=5.45; y=4+p*i
    for h in (4.6,5,5.4,5.8):
        for dy in (-1,-.75,-.5,-.25,0,.25,.5,.75,1):
            for x0,x1 in ((9,23),(9.5,22.5),(8.7,23.3)) if c!='り' else ((11.5,21),(12,20.5),(11,21)):
                can=Image.new("L",(32*8,72*8)); G=g(c,f)
                if G is None: return -1
                can.paste(G.resize((int((x1-x0)*8),int(h*8)),3),(int(x0*8),int((y+dy)*8))); a=np.asarray(can.resize((32,72),Image.BOX)).astype(float)
                r0=int(y+dy); s=slice(r0,r0+6); A=-a[s,8:24]; B=o[s,8:24]
                if B.shape!=A.shape or A.std()<1: continue
                best=max(best,np.corrcoef(A.ravel(),B.ravel())[0,1])
    return best
W="綾瀬幼稚園通り商店会"
if __name__=="__main__":
    # all JIS level-1 kanji + kana as rivals
    R=[]
    for a in range(0x88,0x99):
        for b in range(0x40,0xfd):
            try: c=bytes((a if a<0x98 else 0x98,b)).decode("cp932")
            except Exception: continue
            if len(c)==1 and '\u4e00'<=c<='\u9fff' and not(a==0x98 and b>0x72): R.append(c)
    R=sorted(set(R)|set(W)|set("りのしいつうけ")); print(len(R),FT)
    f=FT[0]
    for i,w in enumerate(W):
        s=sorted(((score(c,i,f),c) for c in R),reverse=True); rk=[c for _,c in s].index(w)+1
        print(i+1,w,"rank",rk,"%.2f"%dict((c,v) for v,c in s)[w],"top:"," ".join("%s%.2f"%(c,v) for v,c in s[:12]),flush=True)
