import zipfile,struct,sys,numpy as np
from PIL import Image
D,out=sys.argv[1:3]; z=zipfile.ZipFile(D+'/C0-1/C0-1__MAIN.ZIP'); b=z.read([i for i in z.namelist() if i.upper().endswith('.TEX')][0])
o=struct.unpack_from('<I',b,0)[0]; tab=struct.unpack_from('<2048I',b,o); L=[]
for e in tab:
    if not e or e>=len(b): continue
    size=struct.unpack_from('<I',b,e)[0]; tag=b[e+4:e+8]; h=b[e:e+44]; 
    n=b[e+8:e+300]; L.append((e,size,tag,b[e+8:e+60]))
print(len(L)); 
for e,s,t,h in L:
    if b'Hero_Gard' in b[e:e+120] or b'Hero_01a' in b[e:e+120]: print(hex(e),s,t,h.hex(' '),b[e:e+120])
def grab(name):
    for e,s,t,h in L:
        i=b.find(name+b'\0',e,e+90)
        if i<0: continue
        h_,w=struct.unpack_from('<HH',b,e+16) if 0 else (256,512)
        p=i+len(name)+1+4
        return Image.frombytes('RGBA',(w,h_),b[p:p+w*h_*4]).convert('RGB')
a,g=grab(b'H2_Hero_01a'),grab(b'H2_Hero_Gardener_01a')
im=Image.new('RGB',(1024,1040),(20,20,20)); im.paste(a.resize((1024,512)),(0,0)); im.paste(g.resize((1024,512)),(0,528)); im.save(out+'/suit_and_gardener.png')
