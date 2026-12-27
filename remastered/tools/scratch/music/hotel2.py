import sys; sys.path[:0]=['.','re','scratch/music']
import numpy as np,time
import hotel as H
R=H.R; b=H.b; ev=list(b.events); sr=R.SR; T=110; ch=[int(x) for x in sys.argv[1].split(',')]; out={}
for c,n in sorted({(e[2],e[3]) for e in ev if e[2] in ch}):
    E=[e for e in ev if e[2]==c and e[3]==n]; 
    if b.tick_to_sec(E[0][0])>T-5: print(c,n,'starts',round(b.tick_to_sec(E[0][0]))); continue
    b.events=E; x,_=R.render(b,max_seconds=T); x=np.asarray(x,np.float32)[:T*sr]
    if len(x)<T*sr: x=np.pad(x,((0,T*sr-len(x)),(0,0)))
    if np.abs(x).max()<1e-4: continue
    d=x.mean(1); e=[np.sqrt((d[i*5*sr:(i+1)*5*sr]**2).mean()) for i in range(T//5)]; m=d[np.argmax(e)*5*sr:][:5*sr]; f=np.abs(np.fft.rfft(m)); q=np.fft.rfftfreq(len(m),1/sr)
    print('%2d/%-3d first %5.1fs n%-4d dur %.1fs centre %5.0f Hz | per 5 s: %s'%(c,n,b.tick_to_sec(E[0][0]),len(E),b.tick_to_sec(E[0][1]),(f*q).sum()/f.sum(),' '.join('%3d'%max(-99,20*np.log10(v+1e-6)) for v in e)))
    out['%d_%d'%(c,n)]=x.astype(np.float16)
np.savez('scratch/music/hotel_%s.npz'%sys.argv[1].replace(',','-'),sr=sr,**out)
