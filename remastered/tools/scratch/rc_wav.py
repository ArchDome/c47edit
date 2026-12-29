import sys,os,struct,wave; sys.path.insert(0,'tools')
import numpy as np
import rr_extra_sounds as X, rr_sd_sounds as R, rr_voice as V
F='Hitman Codename 47 GOG FRESH'; out='tools/test-results/gatepw/mo12'; os.makedirs(out,exist_ok=True)
lv,types,sndr,wav,snds,_,_=X._open(F+'/C2_RotterdamHarbor/C2_2.zip',F)
ids=[w for w,_,_ in R.parse(types['WAVC'],0)]
for sid,n,m in snds:
    if not n.startswith(('EuropeanGAtt','EuropeanGSk','Russian_','ShipCMember')): continue
    d=wav.subchunks[ids.index(struct.unpack('<I',m[0])[0])].maindata
    p=12; fmt=dat=None
    while p+8<=len(d):
        t,k=d[p:p+4],struct.unpack_from('<I',d,p+4)[0]
        if t==b'fmt ': fmt=struct.unpack_from('<HHIIHH',d,p+8)
        if t==b'data': dat=d[p+8:p+8+k]
        p+=8+k+(k&1)
    x=V.adpcm_decode(dat) if fmt[0]==17 and fmt[4]==512 else None
    if x is None: print(n,'format',fmt); continue
    x=np.array(x,float); y=np.interp(np.arange(int(len(x)*16000/fmt[2]))*fmt[2]/16000,np.arange(len(x)),x)
    y=np.concatenate([np.zeros(8000),y,np.zeros(8000)])
    w=wave.open(out+'/'+n+'.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(y.astype('<i2').tobytes()); w.close()
    print(n,fmt[2],'%.2f'%(len(x)/fmt[2]))
