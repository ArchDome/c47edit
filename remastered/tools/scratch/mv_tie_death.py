"""Tie clipping on death (playtest 004): C1_2, 47 killed the way a fatal hit ends him (health hero+0x3024 = 0, then
vfunc 0x920(1) - c47menu restart.rs), screenshots of him over the next seconds (the death camera).
python tools/scratch/mv_tie_death.py [--first]   (FPS env: lockstep frame rate, default 30)"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
fps = float(os.environ.get("FPS", "30"))
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["invisible 1"], res="1024x768")
try:
    g.advance(1.5); h = g.hero()
    g.p.write(g._vdt, struct.pack("<d", 1.0 / fps))
    scale = float(os.environ.get("SCALE", "1"))
    g.p.write(g.sysinterface() + 0x398d, struct.pack("<f", scale)); g.step(2)
    g.p.write(h + 0x3024, struct.pack("<i", 0))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x920), (1,), this=h)
    t0 = g.time()
    for t in [float(x) for x in os.environ.get("TIMES", "0.3,0.8,1.5,2.5,4.0").split(",")]:
        while g.time() - t0 < t: g.step(max(1, int(fps / 15)))
        path = os.path.join(HERE, "tie_%d_%.2f.png" % (fps, t)); g.shot(path); print(path)
finally:
    g.close()
