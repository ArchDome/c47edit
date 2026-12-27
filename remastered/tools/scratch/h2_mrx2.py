import zipfile,struct,sys,glob,re,os
from PIL import Image
D,out=sys.argv[1:3]
def dxt1(d,w,h): 
    hdr=b'DDS '+struct.pack('<7I44x',124,0x1007,h,w,w*h//2,0,1)+struct.pack('<2I4s5I',32,4,b'DXT1',0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)
    import io; return Image.open(io.BytesIO(hdr+d[:w*h//2])).convert('RGB')
for f in glob.glob(D+'/*/*.ZIP'):
    b0=os.path.basename(f)
    if b0 not in('Eidos_IntroController.ZIP','C6-3_CUT_UNFindsNuke.ZIP'): continue
    z=zipfile.ZipFile(f); b=z.read([n for n in z.namelist() if n.upper().endswith('.TEX')][0]); o=struct.unpack_from('<I',b,0)[0]
    for t in struct.unpack_from('<2048I',b,o):
        if not t: continue
        h,w=struct.unpack_from('<HH',b,t+16); nm=b[t+36:t+90].split(b'\0')[0]; print(b0,b[t+4:t+8],w,h,nm.decode('latin1'))
        if b'MisterX' in nm:
            p=t+36+len(nm)+5; tag=b[t+4:t+8]
            im=Image.frombytes('RGBA',(w,h),b[p:p+w*h*4]).convert('RGB') if tag==b'ABGR' else dxt1(b[p:],w,h)
            im.resize((w*3,h*3)).save(out+'/mrx_clothes.png'); print('SAVED',im.size,tag)
