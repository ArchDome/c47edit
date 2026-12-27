from ocr import *
import cv2
o=np.asarray(Image.open(S+'Posters_01.png').convert('RGBA')).astype(np.float32)
w=np.minimum(o[...,1],o[...,2]);t=w[30:55,8:28].copy();t[:9,:9]=0      # the strip covers the top left corner
v=np.ones_like(t,bool);v[:9,:9]=False
T=t[v];T=(T-T.mean())/np.linalg.norm(T-T.mean())
ys,xs=np.nonzero((t>90)&v);print('design x%d-%d y%d-%d'%(xs.min()+8,xs.max()+8,ys.min()+30,ys.max()+30))
R=[]
for f in('kai','wk'):
    for c in chars:
        g=glyph(f,c)
        if g is None:continue
        g=g.filter(ImageFilter.MaxFilter(9)).resize((80,92))
        for a in(0,10,20,30):
            for shear in(0,):
                r=g.rotate(-a,expand=True);b=r.getbbox();r=r.crop(b)
                for box in((0,0,20,25),(0,2,17,22),(1,1,18,24)):
                    C=np.zeros((25,20),np.float32);q=np.asarray(r.resize((box[2]-box[0],box[3]-box[1]),Image.BOX));C[box[1]:box[3],box[0]:box[2]]=q
                    q=C[v];q=q-q.mean();s=float(q@T/(np.linalg.norm(q)+1e-6));R.append((s,c,a,f))
R.sort(reverse=True);seen={}
for s,c,a,f in R:
    if c not in seen:seen[c]=(round(s,2),a)
L=list(seen.items());print(L[:25]);print({c:(i+1,)+x for i,(c,x) in enumerate(L) if c in '福酒龍喜春茶財佛鳳壽'})
