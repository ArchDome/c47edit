"""Second wind: four beat drops to compare by ear. Fighting and Mellow Fighting: same length, 110 BPM, both drop at 0:52.36."""
import subprocess,wave,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=44100; D="J:/GameDev/C47/music-preview/Romania/"
def rd(p):
    w=wave.open(p); assert w.getframerate()==R; return np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels()).astype(float)/32768
M=rd(D+"Mellow Fighting.wav"); F=rd(D+"Fighting.wav"); n=min(len(M),len(F)); M=M[:n]; F=F[:n]
a=M[int(60*R):int(66*R)].mean(1); b=F[int(60*R):int(66*R)].mean(1); X=np.fft.irfft(np.fft.rfft(a,2**20)*np.conj(np.fft.rfft(b,2**20))); k=int(np.argmax(np.abs(X))); k=k-2**20 if k>2**19 else k
print("offset of the two versions (samples, ms):",k,round(k/R*1000,1),"strength %.2f"%(np.abs(X).max()/np.sqrt((a**2).sum()*(b**2).sum())))
bar=240/110; drop=52.36; d=int(drop*R); s=int((drop-4*bar)*R); e=int((drop+4*bar)*R); L=d-s
f=int(.004*R); ramp=np.linspace(0,1,f)[:,None]
def join(x,y):  # x up to the drop, y from it, 4 ms crossover
    z=np.concatenate([x[s:d],y[d:e]]); z[L-f:L]=x[d-f:d]*(1-ramp)+y[d-f:d]*ramp; return z
both=.72*M+.72*F
O=[("A  Today: the mellow version",M[s:e]),("B  The combat version, as it is",F[s:e]),("C  Mellow build, combat drop",join(M,F)),("D  Mellow build, both at once",join(M,both))]
rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); B=int(bar*R)
for t,x in O:
    q=np.fft.rfftfreq(B,1/R); f1=lambda y:20*np.log10(np.sqrt((np.abs(np.fft.rfft(y.mean(1))/B)[(q>30)&(q<120)]**2).sum())+1e-9)
    print("%-34s last bar %.1f -> drop %.1f dB, jump %+.1f; bass jump %+.1f; peak %.2f"%(t,rms(x[L-B:L]),rms(x[L:L+B]),rms(x[L:L+B])-rms(x[L-B:L]),f1(x[L:L+B])-f1(x[L-B:L]),np.abs(x).max()))
P=max(np.abs(x).max() for _,x in O); fps=25; FT=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z); out=[]
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","960x540","-r",str(fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","v.mp4"],stdin=subprocess.PIPE)
for t,x in O:
    nf=int(len(x)/R*fps); y=np.concatenate([x[:int(nf/fps*R)]/P*.85,np.zeros((R,2))]); fo=int(.4*R); y[int(nf/fps*R)-fo:int(nf/fps*R)]*=np.linspace(1,0,fo)[:,None]; out.append(y)
    env=[np.sqrt((y[int(i*len(x)/200):int((i+1)*len(x)/200)]**2).mean()) for i in range(200)]
    for i in range(nf+fps):
        tt=min(i,nf)/fps; hot=0<=tt-4*bar<.35; im=Image.new("RGB",(960,540),(110,28,24) if hot else (16,17,20)); g=ImageDraw.Draw(im); g.text((50,45),t,font=FT(44),fill="white")
        r=4*bar-tt; g.text((50,125),"drop in %.1f s"%r if r>0 else "THE DROP",font=FT(36),fill=(230,200,90) if r>0 else (255,255,255))
        for j,v in enumerate(env):
            h=min(120,v*420); c=(90,95,105) if j/200>tt/(len(x)/R) else ((230,200,90) if j<100 else (230,80,60)); g.rectangle([50+j*4.3,360-h,52.6+j*4.3,360+h],fill=c)
        ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); y=np.concatenate(out); w=wave.open("a.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((y*32767).astype(np.int16).tobytes()); w.close()
subprocess.run(["ffmpeg","-v","error","-y","-i","v.mp4","-i","a.wav","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","beat-drops.mp4"],check=True)
