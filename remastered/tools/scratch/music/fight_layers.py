import sys; sys.path[:0]=['.','re']
import numpy as np
src=open('render_sgt.py',encoding='utf-8').read(); a='mix *= 0.89 / pk'; assert src.count(a)==1
import types; R=types.ModuleType('render_raw'); R.__file__='render_sgt.py'; exec(compile(src.replace(a,'pass'),'render_raw','exec'),R.__dict__)   # raw levels: the true balance
G='../Hitman Codename 47 GOG FRESH/Music/Romania/'; S={'M':'Mellow Fighting.sgt','F':'Fighting.sgt'}; A,B=43.0,88.0
import os; out={}
if __name__=='__main__':
    k=sys.argv[1]; base=R.Segment(G+S[k]); ev=list(base.events); sr=R.SR; db=lambda y:20*np.log10(np.sqrt((y**2).mean())+1e-6)
    full,_=R.render(base,max_seconds=90); full=np.asarray(full,np.float32)[int(A*sr):int(B*sr)]; tot=np.zeros_like(full)
    for c,n in sorted({(e[2],e[3]) for e in ev}):
        base.events=[e for e in ev if e[2]==c and e[3]==n]; x,_=R.render(base,max_seconds=90); x=np.asarray(x,np.float32)[int(A*sr):int(B*sr)]; y=np.zeros_like(full); m=min(len(x),len(y)); y[:m]=x[:m]; tot+=y
        if np.abs(y).max()<1e-4: continue
        out['%s_%d_%d'%(k,c,n)]=y.astype(np.float16)
        d=y[int((52.36-A)*sr):int((61.09-A)*sr)].mean(1); f=np.abs(np.fft.rfft(d)); q=np.fft.rfftfreq(len(d),1/sr); cen=(f*q).sum()/max(f.sum(),1e-9)
        h=256; e=np.sqrt((d[:len(d)//h*h].reshape(-1,h)**2).mean(1)); hf=np.abs(np.diff(d,prepend=0)); hh=np.sqrt((hf[:len(d)//h*h].reshape(-1,h)**2).mean(1)); on=[]
        for i in range(6,len(hh)-2):
            if hh[i]>2.0*np.mean(hh[i-6:i])+1e-4 and hh[i]>.25*hh.max() and (not on or i*h/sr-on[-1]>.09): on.append(i*h/sr)
        print('%s ch%d note%-3d build %4.0f  drop %6.1f dB  peak %.2f  centre %5.0f Hz  hits(beat): %s'%(k,c,n,db(y[int(.6*sr):int(9.2*sr)]),db(d),np.abs(d).max(),cen,' '.join('%.2f'%(o/(60/110)) for o in on[:26])))
    print(k,'layers sum error %.4f of %.2f'%(np.abs(tot-full).max(),np.abs(full).max())); np.savez('scratch/music/layers_%s.npz'%k,sr=sr,**out)
