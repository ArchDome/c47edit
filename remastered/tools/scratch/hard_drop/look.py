import wave,numpy as np,subprocess
def rd(p,ar=11025):
    r=subprocess.run(["ffmpeg","-v","error","-i",p,"-ac","1","-ar",str(ar),"-f","f32le","-"],capture_output=True).stdout; return np.frombuffer(r,np.float32).copy()
P="J:/GameDev/C47/music-preview/Romania/"; R=11025
S={n:rd(P+n+".wav") for n in ("Second Wind","Fighting","Mellow Fighting")}
rep=rd("rep.wav")
def corr(a,b):
    n=1<<int(np.ceil(np.log2(len(a)+len(b)))); c=np.fft.irfft(np.fft.rfft(b,n)*np.conj(np.fft.rfft(a,n)),n)[:len(b)-len(a)+1]
    e=np.sqrt(np.maximum((lambda k:k[len(a):]-k[:-len(a)])(np.concatenate([[0],np.cumsum(b.astype(float)**2)])),1e-9)*(a**2).sum()); q=c[:len(e)]/e; i=int(np.argmax(np.abs(q))); return i/R,q[i]
print("report clip %.1f s"%(len(rep)/R))
for t in range(0,int(len(rep)/R)-2,3):
    a=rep[t*R:(t+3)*R]; print(t,"rms %.3f"%np.sqrt((a**2).mean()),{n:"%.1f s %.2f"%corr(a,s) for n,s in S.items()})
bar=240/110
for n,s in list(S.items())[1:]:
    print(n,"%.1f s"%(len(s)/R)); L=[]
    for k in range(int(len(s)/R/bar)):
        x=s[int(k*bar*R):int((k+1)*bar*R)]; f=np.abs(np.fft.rfft(x))**2; q=np.fft.rfftfreq(len(x),1/R); L.append((10*np.log10((x**2).mean()+1e-9),10*np.log10(f[q<150].sum()/len(x)**2+1e-12),10*np.log10(f[q>2000].sum()/len(x)**2+1e-12)))
    print(" ".join("%.0fs:%.0f/%.0f/%.0f"%(k*bar,*v) for k,v in enumerate(L)))
