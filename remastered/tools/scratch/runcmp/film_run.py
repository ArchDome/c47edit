"""47 running, filmed from behind and from the front; only the Run clip differs. film_run.py stock|port_run OUTDIR"""
import sys,os,struct,math,shutil,subprocess
T='J:/GameDev/C47-wt/guards-045/tools'; sys.path[:0]=[T,T+'/re',T+'/tests']; os.chdir(T)
import headless, test_contracts_walk_compare as C
var,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
path,rel=headless.private_level("C1_HongKong"); src=os.path.join(headless.GAME,"C1_HongKong","C1_2.zip")
if var=='stock': shutil.copy2(src,path)
else:
    r=subprocess.run([sys.executable,os.path.join(T,"anm_walk_port.py"),src,path,"--clips","Run"],capture_output=True,text=True)
    if r.returncode: print(r.stdout[-1500:],r.stderr[-800:]); sys.exit(1)
g=headless.Game(rel.replace("\\","/"),lock=True,deterministic=1/30,cmds=["god 1","invisible 1"],plugins=[],res="1280x720")
try:
    dlc=[v for k,v in g.p.modules().items() if "hitmandlc" in k.lower()][0]; site=dlc+0x0fce7eb1-0x0fcc0000; orig=bytes.fromhex("ff9260010000")
    assert g.p.read(site,6)==orig
    c=cell=g.remote.alloc(bytes(128)); P=lambda v: struct.pack("<I",v)
    cp=lambda s,d,n: b"\x8d\xb5"+struct.pack("<i",s)+b"\xbf"+P(d)+b"\xb9"+P(n)+b"\xf3\xa5"
    bk=lambda s,d,n: b"\xbe"+P(s)+b"\x8d\xbd"+struct.pack("<i",d)+b"\xb9"+P(n)+b"\xf3\xa5"
    mine=bk(c+16,-0x104,9)+bk(c+52,-0x68,3)
    code=b"\x9c\x60\xfc"+cp(-0x104,c+64,9)+cp(-0x68,c+100,3)+b"\x83\x3d"+P(c)+b"\x00\x74"+bytes([len(mine)])+mine+b"\x61\x9d"+orig
    stub=g.remote.alloc(code+bytes(5)); e=stub+len(code)
    g.patch_memory(e,b"\xe9"+struct.pack("<i",site+6-(e+5))); g.patch_memory(site,b"\xe9"+struct.pack("<i",stub-(site+5))+b"\x90")
    try: g.p.write(g.sysinterface()+0xa75,bytes(4))
    except Exception as x: print('hud',x)
    g.advance(2); g.press("esc"); g.advance(1.5); g.step(3)
    n3=lambda v: tuple(q/math.sqrt(sum(w*w for w in v)) for q in v); dot=lambda a,b: sum(x*y for x,y in zip(a,b)); cr=lambda a,b:(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    own=struct.unpack("<12f",g.p.read(cell+64,48)); m=[own[k:k+3] for k in (0,3,6)]; h=g.hero_pos()
    ahead=n3((h[0]-own[9],0,h[2]-own[11])); up=max(range(3),key=lambda k:abs(m[k][1])); fw=max((k for k in range(3) if k!=up),key=lambda k:abs(dot(m[k],ahead))); sd=3-up-fw
    sg=lambda v:1 if v>0 else -1; v0=tuple(q*sg(dot(m[fw],ahead)) for q in m[fw]); u0=tuple(q*sg(m[up][1]) for q in m[up]); hand=sg(dot(m[sd],cr(u0,v0))); sf,su=sg(dot(m[fw],ahead)),sg(m[up][1])
    def view(at,to):
        v=n3(tuple(b-a for a,b in zip(at,to))); u=n3(tuple(q-v[1]*w for q,w in zip((0,1,0),v))); new=[None]*3
        new[fw]=tuple(q*sf for q in v); new[up]=tuple(q*su for q in u); new[sd]=tuple(q*hand for q in cr(u,v))
        g.p.write(cell+16,struct.pack("<9f",*[q for w in new for q in w])+struct.pack("<3f",*at)); g.p.write(cell,struct.pack("<I",1))
    rs=g.p.u32(g.hero()+0x1855); print(var,'run slot',g.p.cstr(rs,40))
    g.key_down("run"); g.step(10); a=g.hero_pos(); g.step(6); b=g.hero_pos(); d=n3((b[0]-a[0],0,b[2]-a[2])); s=(d[2],0,-d[0]); print('speed cm/s',math.dist(a,b)*5)
    prev=b; k=0
    for i in range(108):
        h=g.hero_pos(); step=tuple(h[j]-prev[j] for j in range(3)); prev=h
        nx=tuple(h[j]+(b[j]-a[j])/6 for j in range(3)); chest=(nx[0],nx[1]+130,nx[2])
        along,side,up_=(-230,20,20) if i<54 else (230,45,10)
        view((chest[0]+d[0]*along+s[0]*side,chest[1]+up_,chest[2]+d[2]*along+s[2]*side),chest)
        g.step(1); g.shot().convert("RGB").save("%s/%04d.jpg"%(out,k),quality=92); k+=1
    print('end moved',math.dist(prev,b),'last step',math.dist(step,(0,0,0)))
    g.key_up("run")
finally:
    g.close()
    try: os.remove(path)
    except OSError: pass
