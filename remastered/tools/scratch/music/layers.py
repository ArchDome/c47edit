import sys,wave,pickle,subprocess; sys.path[:0]=['.','re']; import numpy as np, playrec
from PIL import Image,ImageDraw,ImageFont
G=['Drums','Bass','Loop','Strings','Theme']; SR=44100; g=np.load('scratch/music/groups.npy'); T=pickle.load(open('scratch/music/tracks.pkl','rb'))
w=wave.open('J:/Software/LMMS/projects/hitman_main_theme/export.wav'); e=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(np.float32)/32768; print('export',w.getframerate(),len(e)/w.getframerate(),abs(e).max())
m=g.sum(0); a=m[int(70*SR):int(90*SR)].sum(1); b=e[int(70*SR):int(90*SR)].sum(1); n=1<<21; c=np.fft.irfft(np.fft.rfft(a,n)*np.conj(np.fft.rfft(b,n))); print('match %.3f'%(c.max()/np.sqrt((a*a).sum()*(b*b).sum())),'shift s',((np.argmax(c)+n//2)%n-n//2)/SR)
A,B=74.4,84.0; LEN=B-A; seg=g[:,int(A*SR):int(B*SR)+1]; n=int(LEN*SR); cum=np.cumsum(seg[:,:n],0); k=.9/abs(cum[-1]).max(); out=np.concatenate([cum[i]*k for i in range(5)]+[cum[-1]*k])
f=int(.4*SR); out[-f:]*=np.linspace(1,0,f)[:,None]; o='scratch/music'
w=wave.open(o+'/layers.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out,-1,1)*32767).astype('<i2').tobytes()); w.close()
for i in range(5): print(G[i],'%.1f dB'%(20*np.log10(np.sqrt((cum[i]**2).mean())*k)))
rows=[]
for gi,x in enumerate(G):
    for t in T:
        if t['g']==x:
            ns=[(q[0]-A,q[1]-A,q[2]-t['un']) for q in t['notes'] if A-.01<=q[0]<B-.01]
            if ns: rows.append((gi,t['name'],ns))
print(len(rows)); C=[(255,130,80),(255,210,80),(110,200,140),(90,170,255),(215,120,255)]
SAY=['1. DRUMS: single hits. A low thump on every beat, brighter hits just before beats 2 and 4.','2. + BASS: only a few notes. Two bars on the home note, then two bars lower down.','3. + LOOPS: short recorded rhythms that repeat every bar. They fill the gaps.','4. + STRINGS: long chords, one per bar. This is where the mood comes from.','5. + THEME: one long recording on top. Everything below it is there to carry it.','ALL TOGETHER']
W,H,FPS=1280,720,20; F=ImageFont.truetype('arialbd.ttf',28); f1=ImageFont.truetype('arialbd.ttf',15); f2=ImageFont.truetype('arial.ttf',22); X0,X1=170,1260; Y0,Y1=120,690; rh=(Y1-Y0)/len(rows); px=(X1-X0)/LEN
base=[]
for layer in range(6):
    im=Image.new('RGB',(W,H),(14,16,20)); d=ImageDraw.Draw(im); d.text((20,14),'Hitman: Codename 47 main theme, layer by layer',font=F,fill=(255,255,255)); d.text((20,58),SAY[layer],font=f2,fill=C[layer] if layer<5 else (255,255,255)); d.text((X0,96),'4 bars, 100 beats per minute',font=f1,fill=(130,135,145))
    for s in range(65): d.line((X0+s*.15*px,Y0,X0+s*.15*px,Y1),fill=(70,76,88) if s%16==0 else (40,44,52) if s%4==0 else (24,27,33))
    for r,(gi,nm,ns) in enumerate(rows):
        on=gi<=layer; y=Y0+r*rh; col=C[gi] if on else (52,56,64); d.text((14,y+rh/2-9),nm.replace('Loop','Loop'),font=f1,fill=col)
        lo=min(q[2] for q in ns); hi=max(q[2] for q in ns)
        for a0,a1,p in ns:
            yy=y+3+(rh-9)*(1-(p-lo)/(hi-lo)) if hi>lo else y+3; hh=6 if hi>lo else rh-6; x0=X0+a0*px
            d.rectangle((x0,yy,min(X1,max(x0+5,X0+(a0+(min(a1-a0,.16) if gi==0 else a1-a0))*px-2)),yy+hh),fill=col if on else (38,41,48))
    base.append(im)
p=subprocess.Popen([playrec.FFMPEG,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-','-i',o+'/layers.wav','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',o+'/main_theme_layers.mp4'],stdin=subprocess.PIPE)
for k in range(int(6*LEN*FPS)):
    t=k/FPS; l=min(5,int(t/LEN)); im=base[l].copy(); d=ImageDraw.Draw(im); x=X0+(t-l*LEN)*px; d.line((x,Y0-6,x,Y1),fill=(255,255,255),width=2); p.stdin.write(im.tobytes())
    if k==int(4.5*LEN*FPS): im.save(o+'/layers.png')
p.stdin.close(); p.wait()
