from ocr import *
def bank(fs,w,h,bold=(0,7),pad=0.0):
    k=6;out=[];lab=[]
    for f in fs:
        for bd in bold:
            for c in chars:
                g=glyph(f,c)
                if g is None:continue
                gg=g.filter(ImageFilter.MaxFilter(bd)) if bd else g
                C=Image.new('L',(w*k,h*k));p=int(pad*k);C.paste(gg.resize((w*k-2*p,h*k-2*p),Image.BILINEAR),(p,p))
                a=np.asarray(C.resize((w,h),Image.BOX)).astype(np.float32).ravel();a-=a.mean();out.append(a/(np.linalg.norm(a)+1e-6));lab.append(c)
    return np.array(out),lab
def rank(B,t,top=10):
    M,lab=B;v=t.astype(np.float32).ravel();v=v-v.mean();v/=np.linalg.norm(v)+1e-6;s=M@v;d={}
    for i in np.argsort(-s)[:400]:
        if lab[i] not in d:d[lab[i]]=float(s[i])
    return list(d.items())[:top]
