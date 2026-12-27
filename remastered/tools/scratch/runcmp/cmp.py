import sys,os,zipfile,glob,math
sys.path.insert(0,'.')
import anm_decode as A, anm_bvh as B, walk_gifs as G
from PIL import Image,ImageDraw
def lv(root):
    for r,_,fs in os.walk(root):
        for f in fs:
            if f.lower()=='c1_4.zip': return os.path.join(r,f)
out='scratch/runcmp'
z=zipfile.ZipFile(lv(glob.glob('../playtests/045*')[0])); a=A.Anm(z.read([n for n in z.namelist() if n.lower()=='pack.anm'][0])); R=dict(a.records(0))
S={}
for nm in ('C47_Run','Run'):
    B.export_clip(a,0,nm,R[nm],out); S[nm]=G.clip_seq(os.path.join(out,nm+'.bvh'))
s=S['Run']; print(s.names)
def v(p,q): return [q[i]-p[i] for i in range(3)]
def ln(x): return math.sqrt(sum(c*c for c in x))
import itertools
for nm,s in S.items():
    n=int(s.n); P=[s.at(i) for i in range(n)]; I=s.idx
    def col(f): xs=[f(p) for p in P]; return "%.1f..%.1f mean %.1f"%(min(xs),max(xs),sum(xs)/n)
    print(nm,n,'frames')
    print('  shoulder width (upper arm joints) cm',col(lambda p:ln(v(p[I('LUpperArm')],p[I('RUpperArm')]))))
    print('  shoulder height above neck L',col(lambda p:p[I('LUpperArm')][1]-p[I('Neck')][1]),'R',col(lambda p:p[I('RUpperArm')][1]-p[I('Neck')][1]))
    print('  elbow out sideways from shoulder L',col(lambda p:abs(p[I('LLowerArm')][0]-p[I('LUpperArm')][0])),'R',col(lambda p:abs(p[I('RLowerArm')][0]-p[I('RUpperArm')][0])))
    def yaw(p):
        d=v(p[I('RUpperArm')],p[I('LUpperArm')]); return math.degrees(math.atan2(d[2],d[0]))
    print('  shoulder line turn deg',col(yaw))
    def roll(p):
        d=v(p[I('RUpperArm')],p[I('LUpperArm')]); return math.degrees(math.atan2(d[1],abs(d[0])))
    print('  shoulder line tilt deg',col(roll))
W,H=250,330; sc=1.6; fr=[0,3,6,9,12,15]
im=Image.new('RGB',(W*len(fr),H*4+60),(18,20,24)); d=ImageDraw.Draw(im)
for row,(nm,view,lab) in enumerate([('C47_Run','front','ORIGINAL (040-044)  front'),('Run','front','045 (Contracts)  front'),('C47_Run','side','ORIGINAL  side'),('Run','side','045 (Contracts)  side')]):
    s=S[nm]; I=s.idx
    for c,f in enumerate(fr):
        p=s.at(f); h=p[I('Bip01')]; x0,y0=c*W,row*(H+15)
        def pr(q): 
            u=(q[0]-h[0]) if view=='front' else -(q[2]-h[2])
            return (x0+W/2+u*sc,y0+H-14-(q[1]-s.floor)*sc)
        for k,j in enumerate(s.joints):
            if j['parent'] is None or (j['end'] and 'Head' not in j['name']): continue
            nn=s.joints[j['parent']]['name'] if j['end'] else j['name']
            d.line((*pr(p[j['parent']]),*pr(p[k])),fill=G.colour(nn),width=4)
        q=pr(p[I('Head')]); d.ellipse((q[0]-9,q[1]-18,q[0]+9,q[1]+4),outline=(230,230,230),width=2)
    d.text((6,row*(H+15)+2),lab,fill=(255,230,120),font=G.font(18))
im.save(out+'/cmp.png'); print(im.size)
