import wave,numpy as np,glob,os
Z=np.load("../music/layers_F.npz"); print({n:(Z[n].shape if n!="sr" else int(Z[n])) for n in Z.files})
for p in sorted(glob.glob("J:/GameDev/C47/music-preview/Romania/*.wav")):
    w=wave.open(p); R=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels()).mean(1)/32768
    h=R//10; e=np.array([(x[i*h:(i+1)*h]**2).mean() for i in range(len(x)//h)])+1e-9; sp=np.abs(np.fft.rfft(x[:len(e)*h].reshape(-1,h),axis=1))**2; bass=sp[:,1:15].sum(1)/h**2+1e-10
    r=[]
    for i in range(20,len(e)-20):
        a,b=e[i-20:i].mean(),e[i:i+20].mean(); a2,b2=bass[i-20:i].mean(),bass[i:i+20].mean(); r.append((10*np.log10(b/a)+10*np.log10(b2/a2)*.5+10*np.log10(b)*.5,i/10,10*np.log10(b/a),10*np.log10(b2/a2),10*np.log10(b)))
    r.sort(reverse=True); o=[]
    for q in r:
        if all(abs(q[1]-z[1])>4 for z in o): o.append(q)
        if len(o)==3: break
    print("%-20s %5.1f s "%(os.path.basename(p)[:-4],len(x)/R)," | ".join("%.1fs jump %+.0f bass %+.0f after %.0f dB"%z[1:] for z in o))
