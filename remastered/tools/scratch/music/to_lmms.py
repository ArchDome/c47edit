# the owner's own game song as an LMMS project (stays on this PC): one track per sound, the composer's notes, his timing
import sys,os,wave,pickle; sys.path[:0]=['.','re']; import render_sgt as R, numpy as np
from xml.sax.saxutils import quoteattr as q
D='../Hitman Codename 47 GOG FRESH/Music/Main'; s=R.Segment(D+'/Main.sgt'); OUT='J:/Software/LMMS/projects/hitman_main_theme'; os.makedirs(OUT,exist_ok=True)
GR={5:'Drums',6:'Drums',7:'Drums',3:'Bass',4:'Bass',0:'Loop',1:'Loop',8:'Loop',10:'Loop',11:'Strings',2:'Theme'}; ORD=['Drums','Bass','Loop','Strings','Theme']
END=200.0; tr={}
for t,d,ch,n,v in s.events:
    t0=s.tick_to_sec(t); t1=s.tick_to_sec(t+d)
    if t0>=END: continue
    info=s.band[ch]; dls=R.load_dls(R.dls_path_for(D,info['dls'])); regs,art=dls.find(info['patch']>>8&0x7f,info['patch']&0x7f,False)
    k=next((i for i,r in enumerate(regs) if r.klo<=n<=r.khi and r.vlo<=v<=r.vhi),None)
    if k is None: continue
    if (ch,k) not in tr:
        w,rate,ws=dls.wave_for(regs[k]); un,fine,att,lp=regs[k].wsmp or ws; sp=abs(np.fft.rfft(w)); f=np.fft.rfftfreq(len(w),1/rate); cen=(sp*f).sum()/sp.sum()
        tr[ch,k]=dict(g=GR[ch],ch=ch,w=w,rate=rate,un=un,reg=regs[k],notes=[],cen=cen,peak=f[1+np.argmax(sp[1:])],gain=(info['vol']/127)**2*.5*(10**(-(att/65536)/20) if att else 1),call=(dls,regs,art,(info['vol']/127)**2*.5,info['pan']))
    tr[ch,k]['notes'].append((t0,t1,n,v))
L=sorted(tr.values(),key=lambda x:(ORD.index(x['g']),x['cen'],x['ch'])); cnt={}
for x in L:
    g=x['g']; cnt[g]=cnt.get(g,0)+1; kind=('low' if x['cen']<1500 else 'mid' if x['cen']<4000 else 'high') if g=='Drums' else ''
    x['name']=('%s %d %s'%(g,cnt[g],kind)).strip(); print(x['name'],'ch',x['ch'],'%.2fs'%(len(x['w'])/x['rate']),'centre %d Hz peak %.1f Hz'%(x['cen'],x['peak']),'unity',x['un'],'notes',len(x['notes']),'used',sorted({n[2] for n in x['notes']}),'gain %.3f'%x['gain'])
    x['file']=x['name'].replace(' ','_')+'.wav'; p=OUT+'/'+x['file']; w=wave.open(p,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(x['rate'])); w.writeframes((np.clip(x['w'],-1,1)*32767).astype('<i2').tobytes()); w.close()
TK=.0125; CUT=[0,4,11,22,30,31,47,63,67,77,84]; X=[]
for x in L:
    pats=''
    for a,b in zip(CUT,CUT[1:]):
        ns=[n for n in x['notes'] if a*2.4-1e-3<=n[0]<b*2.4-1e-3]
        if ns: pats+='<pattern type="1" muted="0" steps="16" name=%s pos="%d">%s</pattern>'%(q(x['name']),a*192,''.join('<note key="%d" vol="%d" pos="%d" len="%d" pan="0"/>'%(57+n-x['un'],round(100*(v/127)**2),round((t0-a*2.4)/TK),max(1,round((t1-t0)/TK))) for t0,t1,n,v in ns))
    X.append('<track type="0" name=%s muted="0" solo="0"><instrumenttrack vol="%.1f" pan="0" pitch="0" pitchrange="1" basenote="57" fxch="0" usemasterpitch="1"><instrument name="audiofileprocessor"><audiofileprocessor src=%s amp="100" reversed="0" looped="0" sframe="0" eframe="1" lframe="0" stutter="0" interp="1"/></instrument></instrumenttrack>%s</track>'%(q(x['name']),100*x['gain']*2.2,q(OUT+'/'+x['file']),pats))
open(OUT+'/Hitman main theme.mmp','w',encoding='utf-8').write('<?xml version="1.0"?>\n<!DOCTYPE lmms-project>\n<lmms-project version="1.0" type="song" creator="LMMS" creatorversion="1.2.2"><head bpm="100" mastervol="200" masterpitch="0" timesig_numerator="4" timesig_denominator="4"/><song><trackcontainer type="song" visible="1" x="5" y="5" width="1200" height="700">%s</trackcontainer></song></lmms-project>'%'\n'.join(X))
pickle.dump([{k:x[k] for k in ('g','ch','name','notes','un','cen')} for x in L],open('scratch/music/tracks.pkl','wb'))
mix={g:np.zeros((int((END+12)*R.SR),2),np.float32) for g in ORD}
for x in L:
    dls,regs,art,ga,pan=x['call']
    for t0,t1,n,v in x['notes']:
        r=R.render_note(dls,regs,art,n,v,max(.02,t1-t0),ga,pan)
        if r: y,p=r; a=int(t0*R.SR); mix[x['g']][a:a+len(y),0]+=y*np.cos(p*np.pi/2); mix[x['g']][a:a+len(y),1]+=y*np.sin(p*np.pi/2)
np.save('scratch/music/groups.npy',np.stack([mix[g] for g in ORD])); print('peak',abs(sum(mix.values())).max())
