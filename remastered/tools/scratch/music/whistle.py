# our own detection whistle, built from nothing but maths, one ingredient after the other
import numpy as np,wave,subprocess,sys; sys.path[:0]=['.','re']; import playrec
from PIL import Image,ImageDraw,ImageFont
sr=44100; T=1.7; t=np.arange(int(sr*T))/sr; r=np.random.default_rng(47)
env=np.clip(t/.55,0,1)**1.6*np.clip((T-.15-t)/.35,0,1); vib=1+.012*np.sin(2*np.pi*5.5*t)*np.clip((t-.4)/.5,0,1)
fr=(620+520*np.clip(t/1.1,0,1)**1.4)*vib; ph=2*np.pi*np.cumsum(fr)/sr
tone=np.sin(ph)*env; 
n=np.fft.rfft(r.standard_normal(len(t))); fq=np.fft.rfftfreq(len(t),1/sr); br=np.fft.irfft(n*np.exp(-((fq-1500)/700)**2),len(t)); br=br/abs(br).max()*env*.35
over=(.22*np.sin(2*ph)+.10*np.sin(3.01*ph))*env
def rev(x):
    m=int(sr*1.6); ir=r.standard_normal(m)*np.exp(-np.arange(m)/sr*3.2); y=np.fft.irfft(np.fft.rfft(x,len(x)+m)*np.fft.rfft(ir,len(x)+m)); return y/abs(y).max()*.45
s1,s2,s3=tone,tone+over,tone+over+br; n4=len(t)+int(sr*1.6); s4=np.zeros(n4); s4[:len(t)]=s3; s4+=rev(s3)[:n4]
parts=[("1. A pure tone (sine wave) that slides up",s1),("2. + quieter tones above it: gives it body",s2),("3. + filtered noise: the breath in the whistle",s3),("4. + echo of a room: the finished sound",s4)]
tr=[]; seg=[]; at=0
for l,x in parts:
    y=np.concatenate([x/abs(x).max()*.75,np.zeros(int(sr*(3.4*1.0)-0)-len(x) if len(x)<sr*3.4 else 0)]); seg.append((at/sr,l,x)); tr.append(y); at+=len(y)
a=np.concatenate(tr)
def wr(p,x):
    w=wave.open(p,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
o='scratch/music'; wr(o+'/w.wav',a); wr(o+'/own_whistle.wav',s4/abs(s4).max()*.75)
W,H=1280,720; F=ImageFont.truetype('arialbd.ttf',34); f=ImageFont.truetype('arialbd.ttf',24); g=ImageFont.truetype('arial.ttf',20); FPS=20
def spec(x):
    N=2048; h=512; k=max(1,(len(x)-N)//h); S=np.array([abs(np.fft.rfft(x[i*h:i*h+N]*np.hanning(N)))[:190] for i in range(k)]).T; S=20*np.log10(S/S.max()+1e-4); return np.clip((S+62)/62,0,1)[::-1]
base=[]
for _,l,x in seg:
    im=Image.new('RGB',(W,H),(14,16,20)); d=ImageDraw.Draw(im); d.text((30,20),"How a detection whistle is made",font=F,fill=(255,255,255)); d.text((30,75),l,font=f,fill=(255,214,90)); w=int((W-60)*len(x)/(sr*3.4))
    d.text((30,125),"the wave (loudness over time)",font=g,fill=(170,175,185)); 
    q=np.array_split(x/abs(x).max(),w)
    for i,z in enumerate(q): d.line((30+i,235-80*z.max(),30+i,235-80*z.min()),fill=(80,180,255))
    d.text((30,340),"its pitches (low at the bottom, high at the top)",font=g,fill=(170,175,185)); S=spec(x); p=np.stack([S*255,S**1.6*190,S**3*120],2).astype('uint8'); im.paste(Image.fromarray(p).resize((w,320)),(30,372)); base.append(im)
p=subprocess.Popen([playrec.FFMPEG,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r',str(FPS),'-i','-','-i',o+'/w.wav','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',o+'/how_a_whistle_is_made.mp4'],stdin=subprocess.PIPE)
for k in range(int(len(a)/sr*FPS)):
    t=k/FPS; i=max(j for j in range(4) if seg[j][0]<=t); im=base[i].copy(); x=30+(t-seg[i][0])/3.4*(W-60); ImageDraw.Draw(im).line((x,150,x,692),fill=(255,255,255),width=2); p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); base[3].save(o+'/w_last.png'); print(len(a)/sr,'s')
