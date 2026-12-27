# the low health song with its drop marked, and the planned second wind cut (owner's own game music, stays local)
import wave,glob,subprocess,sys,numpy as np; sys.path[:0]=['tools','tools/re']; import playrec
from PIL import Image,ImageDraw,ImageFont
w=wave.open(glob.glob('playtests/045*/Sounds/FightMusic.wav')[0]); r=w.getframerate(); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(float)/32768; w.close()
B=60/110; DROP=96*B; UP=95*B; ST=DROP-10; END=DROP+32*B; print('drop %.2f lead-up %.2f start %.2f end %.2f'%(DROP,UP,ST,END))
t0,t1=ST-4,END+1; x=a[int(t0*r):int(t1*r)].copy(); t=t0+np.arange(len(x))/r
g=np.where(t<ST,.25,1.0); f=np.clip((END-t)/(END-DROP-16*B),0,1); g=g*f; x*=g[:,None]*.8
o='tools/scratch/music/'; q=wave.open(o+'d.wav','wb'); q.setnchannels(x.shape[1]); q.setsampwidth(2); q.setframerate(r); q.writeframes((x*32767).astype('<i2').tobytes()); q.close()
W,H=1280,720; F=ImageFont.truetype('arialbd.ttf',34); G=ImageFont.truetype('arialbd.ttf',22); g2=ImageFont.truetype('arial.ttf',20)
im=Image.new('RGB',(W,H),(14,16,20)); d=ImageDraw.Draw(im); d.text((30,16),'Second wind: shoot on the beat',font=F,fill=(255,255,255))
def strip(y,h,s,e,amp,col):
    m=abs(amp).max(1) if amp.ndim>1 else abs(amp)
    for i,z in enumerate(np.array_split(m,W-60)): k=np.sqrt((z**2).mean())*2.4*h; d.line((30+i,y+h/2-k/2,30+i,y+h/2+k/2+1),fill=col)
    return lambda T:30+(T-s)/(e-s)*(W-60)
d.text((30,72),'the whole song, 87 seconds',font=g2,fill=(170,175,185)); X=strip(100,110,0,len(a)/r,a,(70,90,120))
for T,l,c in((32*B,'drums join 0:17',(140,220,100)),(DROP,'THE DROP 0:52',(255,99,88))): d.line((X(T),96,X(T),214),fill=c,width=3); d.text((X(T)+8,216),l,font=G,fill=c)
d.text((30,285),'how second wind could use it',font=g2,fill=(170,175,185)); Y=strip(330,230,t0,t1,x,(80,180,255))
d.rectangle((Y(UP-.25),322,Y(UP+.25),568),outline=(255,222,89),width=3)
for T,l,c,yy in((ST,'you go down: 10 seconds',(200,200,210),572),(UP,'3rd headshot here = full health',(255,222,89),600),(DROP,'drop: you are back',(255,99,88),628),(DROP+16*B,'fades out',(140,220,100),572)):
    d.line((Y(T),326,Y(T),yy+4),fill=c,width=2); an=Y(T)+6 if T!=UP else Y(T)-330; d.text((an,yy),l,font=G,fill=c)
im.save(o+'d.png'); FPS=30
p=subprocess.Popen([playrec.FFMPEG,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r',str(FPS),'-i','-','-i',o+'d.wav','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',o+'second_wind_drop.mp4'],stdin=subprocess.PIPE)
for k in range(int((t1-t0)*FPS)):
    T=t0+k/FPS; j=im.copy(); e=ImageDraw.Draw(j); e.line((Y(T),326,Y(T),566),fill=(255,255,255),width=3); e.line((X(T),98,X(T),212),fill=(255,255,255),width=2)
    if ST<=T<DROP: e.text((1060,20),'%.1f'%(DROP-T),font=F,fill=(255,222,89)); 
    if ST<=T<DROP and (T/B)%1<.25: e.ellipse((1000,24,1030,54),fill=(255,222,89))
    if DROP<=T<DROP+.35: e.rectangle((0,0,W-1,H-1),outline=(255,99,88),width=10)
    p.stdin.write(j.tobytes())
p.stdin.close(); p.wait()
