"""Second wind: hard drops from the hospital's Fighting alone (its own layers), beside the owner's pick of 12-27."""
import wave,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
Z=np.load("../music/layers_F.npz"); R=44100; A=43.0; bar=240/110; beat=bar/4; drop=52.36; I=lambda t:int(round((t-A)*R)); g=float(np.load("../music/mixD_parts.npz")["g"][1])
L={n[2:]:g*Z[n].astype(np.float32) for n in Z.files if n!="sr"}; N=len(L["6_60"]); s,d,e=I(drop-4*bar),I(drop),I(drop+4*bar); db=lambda y:20*np.log10(np.sqrt((y**2).mean())+1e-9); u=lambda x:10**(x/20)
STING=("6_60","8_84","8_85"); DRUM=("4_48","4_96","4_84")
print({k:round(float(db(v[d:e])),1) for k,v in L.items()}, {k:round(float(db(v[s:d])),1) for k,v in L.items()})
def limit(x):
    b=64; p=np.abs(x).max(1); m=p[:len(p)//b*b].reshape(-1,b).max(1); need=np.minimum(1,.92/np.maximum(m,1e-6)); c=1.; o=[]
    for i in range(len(need)):
        v=need[max(0,i-2):i+3].min(); c=v if v<c else c+(v-c)*.03; o.append(c)
    return np.clip(x*np.interp(np.arange(len(x)),np.arange(len(o))*b,o)[:,None],-.92,.92)
def env(pts):   # (bars from the drop, dB) steps, 10 ms ramps
    t=(np.arange(N)-d)/R/bar; y=np.zeros(N); 
    for b,v in pts: y[t>=b]=u(v) if v>-90 else 0
    k=int(.01*R); c=np.cumsum(np.concatenate([[0],y])); z=y.copy(); z[k:]=(c[k+1:]-c[1:-k])/k; return z[:,None].astype(np.float32)
def mix(f): return sum(L[k]*env(f(k)) for k in L)
one=mix(lambda k:[(-99,9 if k in STING else 0)])                                   # the hospital fight as it is, sting up
def b2(k,st=9,dr=3):
    if k in STING: return [(-99,-2),(-2,3),(-.25,-99),(0,st)]                        # sting alone early, then a beat of silence
    if k in DRUM:  return [(-99,-99),(-2,-8),(-1,-3),(-.25,-99),(0,dr)]              # no drums for two bars, then they rise
    if k in ("3_60","3_120"): return [(-99,-6),(-1,0),(-.25,-99),(0,2)]
    return [(-99,-3),(-1,0),(-.25,-99),(0,0)]
two=mix(b2); 
def b3(k):
    p=b2(k,13,6); return p
three=mix(b3)
w=wave.open("J:/GameDev/C47/music-preview/Romania/Second Wind.wav"); w.setpos(int((drop-4*bar)*R)); pick=np.frombuffer(w.readframes(e-s),np.int16).reshape(-1,2).astype(np.float32)/32768
C=[("0","Your pick from yesterday\n(mellow before the drop)",pick)]+[(n,t,limit(x[s:e]*.9)) for n,t,x in (("1","Hospital fight, full\npower all the way",one),("2","Hospital fight, build up,\none beat of silence, drop",two),("3","Same as 2, drums and\nbang bang even harder",three))]
b=int(bar*R); h=d-s
for n,t,x in C: print(n,"last 2 bars %.1f dB, drop %.1f dB, jump %+.1f, peak %.2f"%(db(x[h-2*b:h]),db(x[h:h+2*b]),db(x[h:h+2*b])-db(x[h-2*b:h]),np.abs(x).max()))
np.savez("mixes.npz",**{"m"+n:x for n,_,x in C})
FT=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z); fps=25; out=[]
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","720x720","-r",str(fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","v.mp4"],stdin=subprocess.PIPE)
for num,name,y in C:
    n=int(len(y)/R*fps); y=y[:int(n/fps*R)].copy(); f=int(.3*R); y[-f:]*=np.linspace(1,0,f)[:,None]; gap=int(.8*fps); out+=[y,np.zeros((int(gap/fps*R),2),np.float32)]
    ev=np.array([np.sqrt((y[int(i*len(y)/180):int((i+1)*len(y)/180)]**2).mean()) for i in range(180)])/.45; lead=4*bar
    for i in range(n+gap):
        tt=min(i,n)/fps; im=Image.new("RGB",(720,720),(16,17,20)); q=ImageDraw.Draw(im); q.text((46,30),num,font=FT(120),fill=(230,200,90)); q.multiline_text((46,185),name,font=FT(42),fill="white",spacing=8)
        q.text((46,330),"drop in %.1f s"%(lead-tt) if tt<lead else "THE DROP",font=FT(42),fill=(230,200,90) if tt<lead else (235,90,70))
        for j,v in enumerate(ev): v=min(v,1); q.rectangle([46+j*3.5,540-v*120,48+j*3.5,540+v*120],fill=(230,120,70) if j/180<=tt/(n/fps) else (75,80,90))
        ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); y=np.concatenate(out); w=wave.open("a.wav","wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(y,-1,1)*32767).astype(np.int16).tobytes()); w.close()
subprocess.run(["ffmpeg","-v","error","-y","-i","v.mp4","-i","a.wav","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","second-wind-hard-drops.mp4"],check=True)
