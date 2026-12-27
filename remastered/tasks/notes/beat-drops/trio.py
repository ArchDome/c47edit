"""Mix D taken apart: every layer alone (evened out in loudness), then D with one layer turned up. Raw layers: tools/scratch/music/fight_layers.py M|F."""
import subprocess,wave,numpy as np
from PIL import Image,ImageDraw,ImageFont
T="J:/GameDev/C47/tools/scratch/music/"; P="J:/GameDev/C47/music-preview/Romania/"; Z={k:np.load(T+"layers_%s.npz"%k) for k in "MF"}; R=int(Z["M"]["sr"]); A=43.0; bar=240/110; drop=52.36; I=lambda t:int(round((t-A)*R))
g={}
for k,f in(("M","Mellow Fighting"),("F","Fighting")):
    w=wave.open(P+f+".wav"); w.setpos(int(A*R)); x=np.frombuffer(w.readframes(20*R),np.int16).reshape(-1,2).astype(np.float32)/32768
    s=sum(Z[k][n][:20*R].astype(np.float32) for n in Z[k].files if n!="sr"); g[k]=float((x*s).sum()/(s*s).sum()); print(k,"gain %.2f, rest error %.4f"%(g[k],np.abs(x-g[k]*s).max()))
N=int(38*R); L={}
for k in "MF":
    for n in Z[k].files:
        if n=="sr": continue
        y=.72*g[k]*Z[k][n][:N].astype(np.float32)
        if k=="F": y[:I(drop)]=0            # before the drop only the mellow version plays
        else: y[:I(drop)]/=.72
        L[n[2:]]=L.get(n[2:],0)+y
D=sum(L.values()); db=lambda y:20*np.log10(np.sqrt((y**2).mean())+1e-9)
parts=[("3_120","1  Sharp hits in twos: bang-bang, bang-bang"),("6_60","2  A long rattling sting, once every 2 bars"),("4_84","3  One hit on every beat"),("4_96","4  The fast drum loop"),("4_48","5  The deep drum and bass hits"),("3_60","6  The high metal ticks"),("8_84","7  A short stab on the drop"),("7_84","8  The slow swelling sound"),("pad","9  The big wall of sound behind it all")]
L["pad"]=L["2_96"]+L["5_36"]; L["8_84"]=L["8_84"]+L["8_85"]
w=slice(I(drop),I(drop+4*bar))
for k,t in parts: print("%-46s in mix D %.0f dB under the whole"%(t,db(D[w])-db(L[k][w])))
def limit(x):
    p=np.abs(x).max(1); b=64; m=p[:len(p)//b*b].reshape(-1,b).max(1); need=np.minimum(1,.92/np.maximum(m,1e-6)); n2=np.array([need[max(0,i-2):i+3].min() for i in range(len(need))]); o=[]; c=1.
    for v in n2: c=v if v<c else c+(v-c)*.03; o.append(c)
    q=np.interp(np.arange(len(x)),np.arange(len(o))*b,o); return x*q[:,None]
clips=[]
def mix(k,dbs,t):
    z=D+(10**(dbs/20)-1)*L[k] if k else D.copy(); z=limit(z[I(drop-2*bar):I(drop+4*bar)]*.8); print("%-34s loudness after the drop %.1f dB"%(t,db(z[int(2*bar*R):]))); clips.append((t,"",z,2*bar))
L["trio"]=L["6_60"]+L["8_84"]      # 10 + 14 + 15
import sys; W=sys.argv[1]; tot=L["trio"][w]; print("trio under the whole mix: %.0f dB"%(db(D[w])-db(tot)))
if W=="alone": y=L["trio"][I(drop):I(drop+4*bar)].copy(); y*=.8/np.abs(y).max(); clips.append(("  Sounds 10, 14 and 15 together","alone",y,None))
else: mix("trio",float(W),"Mix D, your sting "+sys.argv[2])
np.savez(T+"mixD_parts.npz",g=[g["M"],g["F"]]); FT=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z); fps=25; out=[]
ff=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1080","-r",str(fps),"-i","-","-c:v","libx264","-pix_fmt","yuv420p","v_%s.mp4"%W],stdin=subprocess.PIPE)
for t,sub,y,lead in clips:
    n=int(len(y)/R*fps); y=y[:int(n/fps*R)]; f=int(.05*R); y[-f:]*=np.linspace(1,0,f)[:,None]; gap=int(.5*fps); out+=[y,np.zeros((int(gap/fps*R),2),np.float32)]
    env=np.array([np.abs(y[int(i*len(y)/180):int((i+1)*len(y)/180)]).max() for i in range(180)]); env/=env.max(); num,name=(t.split("  ",1)+[""])[:2] if "  " in t else ("",t)
    words=name.split(); rows=[""]
    for v in words:
        if len(rows[-1])+len(v)>24: rows.append("")
        rows[-1]+=(" " if rows[-1] else "")+v
    for i in range(n+gap):
        tt=min(i,n)/fps; im=Image.new("RGB",(1080,1080),(16,17,20)); d=ImageDraw.Draw(im)
        if num: d.text((70,50),num,font=FT(170),fill=(230,200,90))
        for j,r in enumerate(rows): d.text((70,280+j*78),r,font=FT(62),fill="white")
        if lead: d.text((70,480),"drop in %.1f s"%(lead-tt) if tt<lead else "THE DROP",font=FT(56),fill=(230,200,90) if tt<lead else (235,90,70))
        elif sub: d.text((70,480),sub,font=FT(44),fill=(150,155,165))
        for j,v in enumerate(env): d.rectangle([70+j*5.2,790-v*170,73+j*5.2,790+v*170],fill=(230,120,70) if j/180<=tt/(n/fps) else (75,80,90))
        ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); y=np.clip(np.concatenate(out),-1,1); w=wave.open("a_%s.wav"%W,"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((y*32767).astype(np.int16).tobytes()); w.close()
subprocess.run(["ffmpeg","-v","error","-y","-i","v_%s.mp4"%W,"-i","a_%s.wav"%W,"-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","trio-%s.mp4"%W],check=True)
