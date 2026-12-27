import sys; sys.path[:0]=['.','re']
import render_sgt as R, numpy as np
from concurrent.futures import ProcessPoolExecutor
G='../Hitman Codename 47 GOG FRESH/Music/Romania/'; S={'M':'Mellow Fighting.sgt','F':'Fighting.sgt'}
def job(a):
    k,ch,nt=a; s=R.Segment(G+S[k]); s.events=[e for e in s.events if e[2]==ch and (nt is None or e[3]==nt)]; x,_=R.render(s,max_seconds=90); x=np.asarray(x,np.float32); b=np.zeros((int(88*R.SR),2),np.float32); b[:min(len(b),len(x))]=x[:len(b)]; return b
if __name__=='__main__':
    jobs=[]
    for k in S:
        s=R.Segment(G+S[k]); print(k,'len %.2f'%s.tick_to_sec(s.length),'parts',{c:(hex(s.band[c]['patch']),{a:b for a,b in s.band[c].items() if a!='patch'}) for c in sorted({e[2] for e in s.events})})
        for c in sorted({e[2] for e in s.events}):
            ev=[(round((s.tick_to_sec(t)-52.36)/(60/110),2),n,v,round(s.tick_to_sec(t+d)-s.tick_to_sec(t),2)) for t,d,cc,n,v in s.events if cc==c]
            ns=sorted({e[1] for e in ev}); inw=[e for e in ev if -.05<=e[0]<8]
            print(' ch',c,'notes used',ns,'count',len(ev),'\n    8 beats from the drop (beat,note,vel,s):',inw[:26])
            jobs.append((k,c,None))
    with ProcessPoolExecutor(7) as ex: st=list(ex.map(job,jobs))
    np.savez('scratch/music/fight_stems.npz',st=np.stack(st),jobs=np.array([(a,b) for a,b,_ in jobs]))
    for k in S:
        s=R.Segment(G+S[k]); full,_=R.render(s,max_seconds=90); t=sum(x for x,j in zip(st,jobs) if j[0]==k); n=min(len(t),len(full)); print(k,'stems add up to the song, error',float(np.abs(t[:n]-np.asarray(full)[:n]).max()),'of',float(np.abs(full).max()))
    db=lambda y:20*np.log10(np.sqrt((y**2).mean())+1e-6); q=lambda x,a,b:db(x[int(a*R.SR):int(b*R.SR)])
    for x,j in zip(st,jobs): print(j[0],'ch',j[1],'build %.0f  last bar %.0f  drop %.1f dB'%(q(x,43.6,50.2),q(x,50.2,52.3),q(x,52.36,61.1)))
