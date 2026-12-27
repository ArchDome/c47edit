# piano roll film of one of the game's own songs (owner's files, stays local)
import sys,os,struct,subprocess
sys.path[:0]=['.','re']; import render_sgt as R, numpy as np, playrec
from PIL import Image,ImageDraw,ImageFont
SG='../Hitman Codename 47 GOG FRESH/Music/Main/Main.sgt'; S0,DUR,FPS=float(sys.argv[1]),30.0,20
o='scratch/music'; s=R.Segment(SG); a,miss=R.render(s,max_seconds=S0+DUR+1)
sr=R.SR; a=a[int(S0*sr):int((S0+DUR)*sr)]; a=a/max(1e-9,abs(a).max())*0.9
import wave; w=wave.open(o+'/roll.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a*32767).astype('<i2').tobytes()); w.close()
ev=[(s.tick_to_sec(t),s.tick_to_sec(t+d),c,n,v) for t,d,c,n,v in s.events]; ev=[e for e in ev if e[1]>S0-6 and e[0]<S0+DUR+6]
chs=sorted({e[2] for e in ev if e[1]>S0 and e[0]<S0+DUR}); print('parts',len(chs),'notes in cut',len(ev),'sr',sr)
N=['Loop A','Loop B','Themes','Bass A','Bass B','Drums A','Drums B','Drums C','Loop C','Loop D','Strings','"Scary"']
lab={c:N[s.band[c]['patch']&0x7f] for c in chs}
print({c:(hex(s.band[c]['patch']),lab[c]) for c in chs})
cols=[(255,99,88),(255,166,77),(255,222,89),(140,220,100),(80,200,170),(80,180,255),(130,140,255),(200,120,255),(255,120,200),(200,200,200)]
W,H=1280,720; f=ImageFont.truetype('arialbd.ttf',17); F=ImageFont.truetype('arialbd.ttf',28); f2=ImageFont.truetype('arial.ttf',18)
L=230; top=70; rh=(H-top-20)/len(chs); PX=130
rng={c:(min(e[3] for e in ev if e[2]==c),max(e[3] for e in ev if e[2]==c)) for c in chs}
p=subprocess.Popen([playrec.FFMPEG,'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,H),'-r',str(FPS),'-i','-','-i',o+'/roll.wav','-c:v','libx264','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',o+'/main_theme_notes.mp4'],stdin=subprocess.PIPE)
now_x=L+260
for k in range(int(DUR*FPS)):
    t=S0+k/FPS; im=Image.new('RGB',(W,H),(14,16,20)); d=ImageDraw.Draw(im); d.text((14,10),"Hitman: Codename 47 - main theme",font=F,fill=(255,255,255)); d.text((14,44),"each row = one of Jesper Kyd's instruments, each bar = one key held down, each key plays a recorded sound",font=f2,fill=(170,175,185))
    for i,c in enumerate(chs):
        y0=top+i*rh; col=cols[i%len(cols)]; d.rectangle((L,y0+1,W,y0+rh-2),fill=(22,25,31)); lo,hi=rng[c]; on=False
        for a0,a1,cc,n,v in ev:
            if cc!=c: continue
            x0=now_x+(a0-t)*PX; x1=now_x+(min(a1,a0+4)-t)*PX
            if x1<L or x0>W: continue
            yy=y0+rh-6-(rh-12)*((n-lo)/(hi-lo) if hi>lo else .5); act=a0<=t<a1 and t-a0<1.0; on|=act; q=1.0 if act else .5
            d.rectangle((max(L,x0),yy-2,max(L+2,x1-1),yy+2),fill=tuple(int(z*q) for z in col))
        d.text((12,y0+rh/2-10),str(lab[c])[:22],font=f,fill=col if on else tuple(z//2+20 for z in col))
    d.line((now_x,top,now_x,H-18),fill=(255,255,255),width=2); p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print(os.path.getsize(o+'/main_theme_notes.mp4')//1024,'KB'); im.save(o+'/roll_last.png')
