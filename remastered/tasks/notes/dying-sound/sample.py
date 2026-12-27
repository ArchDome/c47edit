"""Listening sample: the last seconds of second wind (Normal, 10.9 s). Game sound = our own clip first_shot.mp4; song = the installed FightMusic.wav. Not from the game: mixed here."""
import subprocess,wave,numpy as np
from scipy.signal import butter,sosfilt
from PIL import Image,ImageDraw,ImageFont
R=44100; W="J:/GameDev/C47-wt/"
def rd(p,ss,t):
    b=subprocess.run(["ffmpeg","-v","error","-ss",str(ss),"-t",str(t),"-i",p,"-f","f32le","-ac","2","-ar",str(R),"-"],capture_output=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2).astype(float)
bar=240/110; lead=5*bar; tail=4.4; N=int((lead+tail)*R)
song=rd(W+"camera-045/build/Hitman Codename 47 TEST/Sounds/FightMusic.wav",52.36-lead,lead+tail)[:N]
s=rd(W+"first-shot/tools/test-results/clips/first_shot.mp4",0,12); s=np.concatenate([s]*3)[:N]
rms=lambda x:np.sqrt((x**2).mean())
song=song*(.10/rms(song[:int(lead*R)])); s=s*(.075/rms(s))
t=np.arange(N)/R; a=np.clip(t/lead,0,1)**1.6; alive=t<lead
def lp(x,f): return sosfilt(butter(2,f/(R/2),output='sos'),x,axis=0)
def distort(x,a):
    """game sound: drive + coarse samples + darker, level held the same"""
    A=a[:,None]; hold=(1+np.floor(a*11)).astype(int); i=np.arange(len(x)); c=x[(i//hold)*hold]
    d=np.tanh(c*(1+A*26)*2.2)/2.2; q=2.0**(11-7*A); d=np.round(d*q)/q
    d=(1-A)*d+A*lp(d,2300)
    wob=(1-.45*A*(.5+.5*np.sin(2*np.pi*(2+5*A)*t[:,None])))
    env=lambda y:np.sqrt(sosfilt(butter(1,2/(R/2),output='sos'),(y**2).mean(1))+1e-7)
    g=np.clip(env(x)/env(d),0,4)[:,None]; return ((1-np.minimum(1,A*3))*x+np.minimum(1,A*3)*d*g)*wob
def grit(x,a):
    """song: bass untouched, only the top gets warm drive, at most 45 % of it"""
    A=a[:,None]; low=lp(x,180); top=x-low; d=np.tanh(top*(1+7*A)*2)/2; d*=rms(top)/max(rms(d),1e-6); return low+(1-.45*A)*top+.45*A*d
def show(name,mode):
    g=s.copy(); m=song.copy()
    if mode:
        g=distort(s,a); m=grit(song,a)
        k=~alive; g[k]=s[k]; m[k]=song[k]
        if mode=="miss": g[k]=0; m[k]=0
    return g*.8+m
F=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z)
parts=[("1  Today: no distortion",show("",None),0),("2  New: you hit the drop",show("","hit"),1),("3  New: you miss it",show("","miss"),2)]
fps=20; out=[]; ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","960x540","-r",str(fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","v.mp4"],stdin=subprocess.PIPE)
for name,y,k in parts:
    n=int(N/R*fps); n=n if k<2 else int((lead+1.6)*fps); y=y[:int(n/fps*R)]; out+= [y,np.zeros((int(.8*R),2))]
    for f in range(n+int(.8*fps)):
        tt=min(f,n)/fps; q=min(1,tt/lead)**1.6 if k else 0; im=Image.new("RGB",(960,540),(16,17,20)); d=ImageDraw.Draw(im); d.text((50,50),name,font=F(44),fill="white")
        dead=tt>=lead; d.text((50,190),("The drop" if k<2 else "47 dies, silence") if dead else "The drop in %.1f s"%(lead-tt),font=F(34),fill=(230,200,90) if not dead else ((120,220,140) if k<2 else (230,80,70)))
        d.rectangle([50,300,910,350],outline=(120,125,135),width=3); d.rectangle([53,303,53+int(854*(0 if dead else q)),347],fill=(200,60,50)); d.text((50,365),"Distortion of the game's sounds",font=F(26),fill=(180,185,195))
        ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
y=np.concatenate(out); y*=.8/np.abs(y).max(); w=wave.open("a.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((y*32767).astype(np.int16).tobytes()); w.close()
subprocess.run(["ffmpeg","-v","error","-y","-i","v.mp4","-i","a.wav","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","dying-sound-sample.mp4"],check=True)
for nm,z in(("game before",s),("game distorted",distort(s,a)),("song before",song),("song gritty",grit(song,a))):
    print(nm,[round(20*np.log10(rms(z[int(p*R):int((p+2)*R)])+1e-9),1) for p in (0,3,6,8.8)],"peak %.2f"%np.abs(z[:int(lead*R)]).max())
