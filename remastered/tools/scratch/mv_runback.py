"""Sprint-backwards speed probe (playtest 004 "all 3 sprint-backwards animations play too slowly"). The crouch-ported
C1_4 of test_sprint_omni; prints the RR run clips' records, then for each combo the slot the picker plays (+0x945),
its cached data (+0x24 frames, +0x28 root, doubles +0x34 / +0x3c) and 47's speed.
python tools/scratch/mv_runback.py"""
import math, os, struct, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_sprint_omni as O
from mv_clip_info import rec_info, find

src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
def build(p):
    subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1), depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=O.PLUGINS)
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero(); anchor = g.p.u32(h + 0x1001)
    for n in ("RR_Run_Backward", "RR_Run_Back45_Left", "RR_Run_Back45_Right", "RR_Run_Strafe_Left", "Run_Backward", "Run"):
        a = find(g, anchor, n); print("%-22s %s" % (n, rec_info(g, a) if a else "-"))
    m0 = g.p.read(h + 0x8c4, 36); p_start = np.array(g.hero_pos())
    def home():
        bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(p_start + np.array([0, 10.0, 0]))) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
    for name in sys.argv[1:] or ["back+run", "back+left+run", "back", "forward+run", "left+run"]:
        home(); keys = name.split("+")
        for k in keys: g.key_down(k); g.step(1)
        g.step(12 - len(keys)); p0 = np.array(g.hero_pos())
        info = None
        for i in range(30):
            g.step(1); cur = g.p.u32(h + 0x945)
            if i == 5 and cur > 0x10000:
                s = g.p.read(cur, 0x44)
                info = (g.p.cstr(g.p.u32(cur), 30), struct.unpack_from("<I", s, 0x24)[0], struct.unpack_from("<3f", s, 0x28),
                        struct.unpack_from("<d", s, 0x34)[0], struct.unpack_from("<d", s, 0x3c)[0])
        p1 = np.array(g.hero_pos())
        for k in keys: g.key_up(k)
        g.step(10)
        sp = float(np.linalg.norm((p1 - p0)[[0, 2]])) * 30 / 30
        print("%-15s %4.0f cm/s  slot: %s frames %d root (%.1f, %.1f, %.1f) d34 %.2f d3c %.2f" % ((name, sp, info[0], info[1]) + info[2] + info[3:]))
finally:
    g.close()
