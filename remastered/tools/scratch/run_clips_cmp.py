import sys,os,zipfile,glob
sys.path.insert(0,'.')
import anm_decode as A
def lv(root):
    for r,_,fs in os.walk(root):
        for f in fs:
            if f.lower()=='c1_4.zip': return os.path.join(r,f)
src={'stock':'../Hitman Codename 47 GOG FRESH'}
for d in sorted(glob.glob('../playtests/0*')): src[os.path.basename(d)[:3]]=d
ref={}
for k,r in src.items():
    z=zipfile.ZipFile(lv(r)); ns=[n for n in z.namelist() if n.lower().endswith('.anm')]
    got={}
    for n in ns:
        try:
            a=A.Anm(z.read(n))
            for nm,rec in a.records(0):
                if 'run' in nm.lower(): got[nm]=(n,repr(rec)[:0]+str(hash(str([getattr(rec,x,None) for x in ('frames','dur','flags')] if not isinstance(rec,(tuple,list,dict)) else rec))))
        except Exception as e: print(k,n,type(e).__name__,e)
    print(k,ns,sorted(got))
