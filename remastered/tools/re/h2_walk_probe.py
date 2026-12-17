"""H2 walker save/load probe (h2-ragdoll lane, re-h2-walkers.md). Snippets for `h2_repl.py run`, in order:
1) H = h2lib.H2(p, GAME, shots) and the actor list (w2), 2) SAVE while guards walk (w6), 3) LOAD and track (w9), 4) the
actor path object at +0x5ad (wa). Each block is a string; send one with: python h2_repl.py run "$(python -c ...)" or paste."""

w2 = r'''
import h2lib, time, math
H = h2lib.H2(p, GAME, r"J:\GameDev\C47-wt\h2-ragdoll\tasks\notes\re-h2-ragdoll-shots\walk")
globals()["H"]=H
A=H.actors(); p0={a:H.wpos(a) for a in A}
time.sleep(4)
for a in A:
    q=H.wpos(a); d=math.dist(p0[a],q)
    print(hex(a), H.name(a), [round(x) for x in q], "moved %.0f"%d)
print("hero", [round(x) for x in H.wpos(H.hero())])
'''

w6 = r'''
import time, math, json
WK=[0x57d5d40,0x57d6560,0x57d4280,0x578f4a0]
def track(ws, secs, step=1.0):
    out={hex(w):[] for w in ws}
    t0=time.time()
    while time.time()-t0<secs:
        for w in ws: out[hex(w)].append([round(x) for x in H.wpos(w)])
        time.sleep(step)
    return out
pre=track(WK,3)
print("pre", json.dumps(pre))
H.shot("w00_before_save.png")
spos={hex(w):[round(x) for x in H.wpos(w)] for w in WK}
r=H.save(78); print("save ->", r, "at", spos)
time.sleep(0.5)
post=track(WK,8)
print("after save (keep walking)", {k:v[-1] for k,v in post.items()})
globals().update(WK=WK, track=track, spos=spos)
'''

w9 = r'''
import time, math
old=set(H.actors())
t0=time.time(); H.load(78)
while time.time()-t0<60:
    try:
        A=H.actors()
        if len(A)>=20 and not (set(A)&old): break
    except Exception: pass
    time.sleep(0.2)
tA=time.time()-t0
snap={a:H.wpos(a) for a in A}
print("new actors after %.1fs: %d"%(tA,len(A)))
NW={}
for k,sp in spos.items():
    b=min(A,key=lambda a: math.dist(snap[a],sp)); NW[k]=b
    print(k,"saved",sp,"-> loaded",hex(b),[round(x) for x in snap[b]],"d=%.0f"%math.dist(snap[b],sp))
tl=time.time(); shots=set(); trk={k:[] for k in NW}
while time.time()-tl<11:
    t=time.time()-tl
    for k,b in NW.items(): trk[k].append((round(t,1),[round(x) for x in H.wpos(b)]))
    for s in (0,5,10):
        if s not in shots and t>=s: H.shot("w3%02d_after_load_%ds.png"%(s,s)); shots.add(s)
    time.sleep(0.4)
for k,v in trk.items():
    print(k, " ".join("%s:%s"%(t,p) for t,p in v[::5]), "| moved %.0f"%math.dist(v[0][1],v[-1][1]))
globals().update(NW=NW)
'''

wa = r'''
import struct, math
def path(a):
    po=p.u32(a+0x5ad)
    if not po: return None
    n=p.u32(po+8); cur=p.u32(po+4)
    if n>500: return ("bad",n)
    pts=[struct.unpack("<4f",p.read(p.u32(po+0xc)+16*i,16)) for i in range(n)]
    inf=[p.u32(p.u32(po+0x10)+4*i) for i in range(n)]
    return n,cur,[[round(x) for x in q[:3]]+[round(q[3],2)] for q in pts],inf
globals()["path"]=path
for k,a in NW.items():
    print(k, hex(a), "pos",[round(x) for x in H.wpos(a)])
    print("   path", path(a))
    print("   5b1", p.read(a+0x5b1,1)[0], "5b2", [round(x) for x in struct.unpack("<3f",p.read(a+0x5b2,12))], "5be",[round(x) for x in struct.unpack("<3f",p.read(a+0x5be,12))], "5ca/5ce", p.u32(a+0x5ca), p.u32(a+0x5ce), "513", hex(p.u32(a+0x513)))
'''
