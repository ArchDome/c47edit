import sys; sys.path[:0]=['.','re']; import render_sgt as R, numpy as np
from concurrent.futures import ProcessPoolExecutor
SG='../Hitman Codename 47 GOG FRESH/Music/Main/Main.sgt'
def stem(ch):
    s=R.Segment(SG); s.events=[e for e in s.events if e[2]==ch]; a,m=R.render(s,max_seconds=200); a=np.asarray(a,np.float32); n=200*R.SR
    b=np.zeros((n,2),np.float32); b[:min(n,len(a))]=a[:n]; return b
if __name__=='__main__':
    C=[0,1,2,3,4,5,6,7,8,10,11]
    with ProcessPoolExecutor(6) as ex: st=np.stack(list(ex.map(stem,C)))
    np.save('scratch/music/stems.npy',st); bar=int(2.4*R.SR)
    s=R.Segment(SG); full,_=R.render(s,max_seconds=200); print('sum vs full',abs(st.sum(0)[:len(full)][:190*R.SR]-full[:190*R.SR]).max(),abs(full).max())
    for k in range(83):
        r=[np.sqrt((x[k*bar:(k+1)*bar]**2).mean()) for x in st]; print('%5.1f'%(k*2.4),' '.join('%4.0f'%(20*np.log10(max(v,1e-5))) for v in r),sum(v>0.004 for v in r))
