import sys; sys.path[:0]=['.','re']
import numpy as np,types,wave,subprocess,os
src=open('render_sgt.py',encoding='utf-8').read(); R=types.ModuleType('rr'); R.__file__='render_sgt.py'; exec(compile(src.replace('mix *= 0.89 / pk','pass'),'rr','exec'),R.__dict__)
from PIL import Image,ImageDraw,ImageFont
G='../Hitman Codename 47 GOG FRESH/Music/Romania/'; S={'combat':'Fighting.sgt','mellow':'Mellow Fighting.sgt'}; O='../tasks/notes/beat-drops/sounds/'; os.makedirs(O,exist_ok=True); sr=R.SR; bar=240/110; seen={}
for k,f in S.items():
    s=R.Segment(G+f); ev=list(s.events)
    for c in sorted({e[2] for e in ev}):
        for n in sorted({e[3] for e in ev if e[2]==c}):
            t=[(s.tick_to_sec(e[0]),e[4]) for e in ev if e[2]==c and e[3]==n]; seen.setdefault((c,n),{})[k]=(s,ev,t)
F=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z); num=0
for (c,n),d in sorted(seen.items()):
    k='combat' if 'combat' in d and len(d['combat'][2])>=len(d.get('mellow',(0,0,[]))[2]) else ('mellow' if 'mellow' in d else 'combat'); s,ev,t=d[k]
    s.events=[e for e in ev if e[2]==c and e[3]==n]; x,_=R.render(s,max_seconds=90); s.events=ev; x=np.asarray(x,np.float32)
    if np.abs(x).max()<1e-5: print('ch%d note%d silent in %s'%(c,n,k)); continue
    # the 4 bars with the most starts, on the bar grid of the drop
    g0=[52.36+i*bar for i in range(-24,13)]; best=max(g0,key=lambda a:(sum(a-.05<=q<a+4*bar-.3 for q,_ in t),-abs(min(t,key=lambda q:q[0])[0]-a) if len(t)<3 else -abs(a-52.36))); a=max(0,best); y=x[int(a*sr):int((a+4*bar)*sr)].copy()
    y=np.vstack([y,np.zeros((max(0,int(4*bar*sr)-len(y)),2),np.float32)])
    num+=1; p=np.abs(y).max(); r=np.sqrt((y**2).mean()); y*=min(.9/p,.16/r); m=int(.03*sr); y[-m:]*=np.linspace(1,0,m)[:,None]; name='%02d'%num
    w=wave.open(O+name+'.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y*32767).astype(np.int16).tobytes()); w.close()
    im=Image.new('RGB',(720,720),(16,17,20)); dr=ImageDraw.Draw(im); dr.text((360,230),str(num),font=F(300),fill=(230,200,90),anchor='mm'); e=[np.abs(y[int(i*len(y)/220):int((i+1)*len(y)/220)]).max() for i in range(220)]
    for i,v in enumerate(e): dr.rectangle([30+i*3,540-v*140,32+i*3,540+v*140],fill=(230,120,70))
    im.save(O+name+'.png'); L=len(y)/sr
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate','10','-i',O+name+'.png','-i',O+name+'.wav','-c:v','libx264','-tune','stillimage','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t','%.2f'%L,'-movflags','+faststart',O+'sound-'+name+'.mp4'],check=True); os.remove(O+name+'.wav')
    print('%s = ch%d note%d, %s, from %.1f s, starts in it %d, whole song: %s'%(name,c,n,k,a,sum(a-.05<=q<a+4*bar for q,_ in t),{q:len(v[2]) for q,v in d.items()}))
