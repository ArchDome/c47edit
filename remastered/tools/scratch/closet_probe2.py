"""Probe: where is the floor of C1_2's storage room behind Door2_01? 47 is put at candidate spots around the door
(+-x, +-z, 120 / 200 cm) and his y read 1.5 s later; Storage07 / Dooor2_01 groups printed with their box and matrix."""
import os, sys, struct, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
ASI = tc.ASI
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[ASI], cmds=["god 1", "invisible 1"])
call = lambda name, *a: g.plugin_call(ASI, name, a)
try:
    tc.to_mission(g); tc.wait_limo(g); tc.keep_alive(g)
    d = call("c47menu_sv_door", 0); o = g.p.u32(d + 0x91)
    for _ in range(4):
        print("%-24s local %s box %s mtx %s" % (g.p.cstr(g.p.u32(o + 0x34), 30), np.round(struct.unpack("<3f", g.p.read(o + 8, 12))),
              np.round(struct.unpack("<6f", g.p.read(o + 0x14, 24))), np.round(struct.unpack("<9f", g.p.read(o + 0x8c4, 36)) if False else 0, 2)))
        o = g.p.u32(o + 0x44)
    door = np.array([-490.0, 100.0, 2802.0])
    for dx, dz in ((0, 120), (0, -120), (0, 250), (0, -250), (120, 0), (-120, 0), (0, 400), (0, -400)):
        p = door + [dx, 15, dz]
        tc.move(g, g.hero(), tuple(float(v) for v in p)); g._hero = 0; tc.run(g, 1.5)
        q = np.array(g.hero_pos())
        print("47 put at %s -> %s" % (np.round(p), np.round(q)))
        if "--shots" in sys.argv: g.shot("J:/GameDev/C47-wt/solid/closet_%d_%d.png" % (dx, dz))
finally:
    g.close()
