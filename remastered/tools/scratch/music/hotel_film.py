"""The hotel song built up part by part (hotel-layers.mp4), and without its beat (hotel-calm.mp4)."""
import numpy as np,glob,subprocess,wave
from PIL import Image,ImageDraw,ImageFont
S={}
for f in glob.glob('hotel_*.npz'):
    z=np.load(f); sr=int(z['sr'])
    for k in z.files:
        if k!='sr': S[k]=z[k].astype(np.float32)
bar=240/187; I=lambda t:int(round(t*sr)); a,b=I(24*bar),I(32*bar); n=b-a
P=[("Deep notes",["7_36","6_36","4_96"],(90,150,230)),("Long airy tones",["0_24","0_120","1_12","1_60","1_84","1_108","5_12","8_17","8_20","8_24"],(120,210,190)),
   ("The low beat",["2_47"],(230,110,80)),("The hits on top of it",["2_0","2_12","2_60"],(235,160,80)),("Short hits in between",["4_12"],(210,190,90)),("Fine ticks up high",["2_24","5_85","6_12","10_48","3_36","5_48","7_12","7_18"],(200,140,220))]
G=[sum(S[k] for k in ks if k in S) for _,ks,_ in P]; full=sum(S.values()); print('left out:',set(S)-{k for _,ks,_ in P for k in ks}); g=.85/np.abs(full[:I(60)]).max()
F=lambda z,bd=True:ImageFont.truetype("C:/Windows/Fonts/segoeui%s.ttf"%("b" if bd else ""),z); fps=25
def write(name,y,frame):
    y=np.clip(y,-1,1); w=wave.open('t.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y*32767).astype(np.int16).tobytes()); w.close()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1080","-r",str(fps),"-i","-","-i","t.wav","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","../../../tasks/notes/clean-music/"+name],stdin=subprocess.PIPE)
    for i in range(int(len(y)/sr*fps)): p.stdin.write(frame(i/fps).tobytes())
    p.stdin.close(); p.wait()
E=[]
for x in G:
    e=np.abs(x[a:b]).max(1); e=e[:len(e)//200*200].reshape(200,-1).max(1); E.append(e/max(e.max(),1e-6))
out=[]
for s in range(6): out.append(g*sum(x[a:b] for x in G[:s+1]))
y=np.concatenate(out); y[-I(.3):]*=np.linspace(1,0,I(.3))[:,None]; L=n/sr
def fr(t):
    s=min(int(t/L),5); u=(t-s*L)/L; im=Image.new("RGB",(1080,1080),(16,17,20)); d=ImageDraw.Draw(im); d.text((60,36),"How the hotel song is built",font=F(48),fill="white")
    for i,(nm,_,c) in enumerate(P):
        y0=150+i*150; on=i<=s; d.text((60,y0),"%d  %s"%(i+1,nm),font=F(36),fill=c if on else (70,74,82))
        if i==s: d.text((1020,y0+4),"new",font=F(30),fill="white",anchor="ra")
        if on:
            for j,v in enumerate(E[i]): h=2+v*36; d.rectangle([60+j*4.8,y0+92-h,62.6+j*4.8,y0+92+h],fill=c if j/200<=u else tuple(q//3 for q in c))
    return im
write("hotel-layers.mp4",y,fr)
c=g*(G[0]+G[1]); m=np.concatenate([c[:I(48*bar)]]); m*=min(1.6,.85/np.abs(m).max()); m=m[:I(45)]; m[-I(4):]*=np.linspace(1,0,I(4))[:,None]; r=[np.sqrt((x[a:b]**2).mean()) for x in G]; print('levels dB',[round(20*np.log10(v/max(r))) for v in r],'calm sec',len(m)/sr)
ev=np.abs(m).max(1); ev=ev[:len(ev)//200*200].reshape(200,-1).max(1)/ev.max()
def fc(t):
    im=Image.new("RGB",(1080,1080),(16,17,20)); d=ImageDraw.Draw(im); d.text((60,200),"Clean mode, first try",font=F(64),fill="white"); d.text((60,300),"The hotel song without its beat",font=F(40,False),fill=(160,170,180)); u=t/(len(m)/sr)
    for j,v in enumerate(ev): d.rectangle([60+j*4.8,680-4-v*150,62.6+j*4.8,680+4+v*150],fill=(120,210,190) if j/200<=u else (50,75,75))
    return im
if 0: write("hotel-calm.mp4",m,fc)
