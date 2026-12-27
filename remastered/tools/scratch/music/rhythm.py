import numpy as np
b=60/110; z=np.load('scratch/music/layers_F.npz'); sr=int(z['sr']); g=int(.01*sr); lay={k:z[k][int((52.36-43)*sr):int((52.36-43+16*b)*sr)].astype(np.float32).mean(1) for k in z.files if k!='sr'}
lay['all']=sum(lay.values())
def hits(y,lo,hi):
    f=np.fft.rfft(y); q=np.fft.rfftfreq(len(y),1/sr); f[(q<lo)|(q>hi)]=0; y=np.fft.irfft(f,len(y)); e=np.sqrt((y[:len(y)//g*g].reshape(-1,g)**2).mean(1)); o=[]
    for i in range(len(e)-6):
        before=e[max(0,i-5):i].mean() if i else 0; v=e[i:i+5].max()
        if v>1.6*before+1e-6 and v>.25*e.max() and (not o or i-o[-1][0]>16): o.append((i,v))
    return [(round(i*.01/b,2),round(20*np.log10(v/e.max()),0)) for i,v in o]
for k,y in lay.items():
    for lo,hi in((40,250),(250,2500),(2500,16000)):
        h=hits(y,lo,hi); fits=[]
        for i in range(len(h)-4):
            t=[a for a,_ in h[i:i+5]]; v=[a for _,a in h[i:i+5]]; d=np.diff(t)
            if d[2]>1.4*max(d[0],d[1]) and d[2]>1.4*d[3] and min(v[3:])>=max(v[:3])-1 : fits.append((t,v))
        if len(h)<34: print('%-6s %5d-%5d Hz '%(k,lo,hi),' '.join('%g(%d)'%a for a in h[:18]),'   <<< FITS '+str(fits[:3]) if fits else '')
