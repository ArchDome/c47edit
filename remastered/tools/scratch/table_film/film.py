import sys,os,math,struct,shutil
T=r"J:/GameDev/C47-wt/join-11e/tools"; OUT=r"J:/GameDev/C47/tools/scratch/table_film"
sys.path[:0]=[T+"/tests",T+"/re",T]
import headless, test_air_speed as TA, clip_jump_air as CJ, playrec
from side_camera import SideCam
fp=TA.fp; import test_fp_jitter as TJ; TJ.PL=r"J:/GameDev/C47/build/Hitman Codename 47 TEST/scripts"
plugins,tmp=TA.plugin_set(None); CJ.turn_ini(tmp)
g=headless.Game("C3_BudapestHotel/C3_1.zip",lock=True,cmds=["invisible 1","god 1"],plugins=plugins); rec=None
try:
    g.advance(3); g.press("esc"); g.advance(1); g.press("esc"); g.advance(1); h=g.hero()
    g.p.write(g._vdt,struct.pack("<d",1/30.))
    geo=lambda: struct.unpack("<3f",g.p.read(g.p.u32(h+0x44)+8,12))
    secs=lambda s: g.step(max(1,round(s*30)))
    def place(p,y):
        for q in (y+120.0,y): fp.place(g,h,(p[0],p[1]+8,p[2]),q); secs(0.6)
    def run(t,keys=("forward",)):
        pts=[]
        for k in keys: g.key_down(k)
        for _ in range(round(t*30)): g.step(1); pts.append(geo())
        for k in keys: g.key_up(k)
        return pts
    print("home",geo(),flush=True); f0=geo()[1]-0
    # which yaw runs towards +x (the desk)
    base=(-1750.0,1050.0,4750.0); place(base,0.0); a=geo(); p=run(0.6); b=p[-1]; print("floor",a,"moved",b,flush=True)
    print("heading of yaw 0: %.0f deg"%math.degrees(math.atan2(b[2]-a[2],b[0]-a[0])),flush=True); H0=math.degrees(math.atan2(b[2]-a[2],b[0]-a[0]))
    place(base,90.0); a=geo(); p=run(0.6); b=p[-1]; H9=math.degrees(math.atan2(b[2]-a[2],b[0]-a[0])); sg=1 if ((H9-H0+540)%360-180)>0 else -1
    yaw=lambda head:(head-H0)*sg
    good=None
    for st,head in (((-1280,4545),0),((-1260,4560),0),((-1240,4530),0),((-1330,4460),0),((-1330,4440),0),((-1290,4500),0),((-1150,4740),-90),((-1140,4800),-90),((-1400,4560),0),((-1300,4540),0)):
        place((st[0],1050.0,st[1]),yaw(head)); a=geo(); p=run(5.0); up=max(q[1] for q in p)-a[1]; b=p[-1]
        print("start",st,head,"at",[round(v) for v in a],"rise %.0f end"%up,[round(v) for v in b],flush=True)
        if up>50 and good is None: good=(st,head)
        if good: break
    im=g.shot().convert("RGB"); im.save(OUT+"/after.jpg")
    if good:
        st,head=good; cam=SideCam(g); g.step(2)
        rec=playrec.Recorder(g,OUT+"/table_climb.mp4",every=1,fps=30,size=(800,600)); say=["Budapest hotel, dentist's office","47 walks at the desk: the game climbs it by itself"]; rec.info=lambda:say
        rec.on=False
        best=None
        tops=[(st[0],1200.0,float(st[1])),(-1150.0,1290.0,float(st[1])),(-1065.0,1300.0,float(st[1]))]
        for c in [(x,y,z) for y in (1230.0,1290.0) for x in (-1500.0,-1420.0,-1340.0,-1260.0,-1180.0) for z in (4900.0,4820.0,4760.0,4700.0,4660.0)]:
            bad=0
            for q in tops:
                r=CJ.sight(g,c,q); bad+=bool(CJ.wall_in(r))
            far=math.dist(c,tops[1])
            if far<170: continue
            k=(bad,-min(far,330))
            if best is None or k<best[0]: best=(k,c)
        print("camera",best,flush=True)
        for shot,at in enumerate((best[1],None)):
            place((st[0],1050.0,st[1]),yaw(head))
            say[0]="From the side" if at else "The way you see it when you play"
            def aim():
                if at: q=geo(); cam.view(at,(q[0],q[1]+15,q[2]))
            if at: aim()
            else: cam.off()
            g.step(3); rec.on=True
            for k in range(20): g.step(1)
            g.key_down("forward")
            for k in range(150): aim(); g.step(1)
            g.key_up("forward")
            for k in range(20): g.step(1)
            rec.on=False; print("shot",shot,"end",geo(),flush=True)
        rec.n and CJ.sheet(rec,OUT+"/sheet.jpg"); print(CJ.encode(rec),flush=True)
finally:
    g.close(); shutil.rmtree(tmp,ignore_errors=True)
