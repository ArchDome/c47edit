"""Find the animation play position: during a combo, dump 47's current-animation struct ([[hero+0x1f6]+0x28]) every
frame and print the float / double fields that change. python tools/scratch/mv_animrate.py back+run"""
import os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_sprint_omni as O
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
def build(p):
    subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1), depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=O.PLUGINS)
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    keys = (sys.argv[1] if len(sys.argv) > 1 else "back+run").split("+")
    for k in keys: g.key_down(k); g.step(1)
    g.step(10)
    dumps = []
    for i in range(12):
        g.step(1); a = g.p.u32(g.p.u32(h + 0x1f6) + 0x28)
        dumps.append((a, g.p.read(a, 0x100), g.p.cstr(g.p.u32(a + 0x7c) + 0x7c, 30)))
    print("anim structs:", sorted({hex(d[0]) for d in dumps}), "clips:", sorted({d[2] for d in dumps}))
    base = dumps[-1][1]
    for off in range(0, 0x100 - 4, 4):
        fs = [struct.unpack_from("<f", d[1], off)[0] for d in dumps]
        if len(set(fs)) > 3 and all(abs(x) < 1e6 for x in fs):
            print("+%#04x f32 %s" % (off, " ".join("%.3f" % x for x in fs)))
    for off in range(0, 0x100 - 8, 2):
        ds = [struct.unpack_from("<d", d[1], off)[0] for d in dumps]
        if len(set(ds)) > 3 and all(1e-6 < abs(x) < 1e6 for x in ds):
            print("+%#04x f64 %s" % (off, " ".join("%.3f" % x for x in ds)))
finally:
    g.close()
