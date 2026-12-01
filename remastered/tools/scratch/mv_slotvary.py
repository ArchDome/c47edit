"""Which cached slot field sets the run-back speed? back+run in the crouch-ported C1_4 with c47turn; after the plugin
wrote RR_Run_Backward into slot +0x1a41, one field is scaled (variant), then 47's speed over 30 frames.
python tools/scratch/mv_slotvary.py"""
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
SLOT = 0x1a41
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    m0 = g.p.read(h + 0x8c4, 36); p_start = np.array(g.hero_pos())
    def home():
        bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(p_start + np.array([0, 10.0, 0]))) + bytes(4))
        g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
    def scale(off, kind, k):
        a = h + SLOT + off
        if kind == "d": g.p.write(a, struct.pack("<d", struct.unpack("<d", g.p.read(a, 8))[0] * k))
        elif kind == "f3": g.p.write(a, struct.pack("<3f", *[x * k for x in struct.unpack("<3f", g.p.read(a, 12))]))
        elif kind == "i": g.p.write(a, struct.pack("<I", int(struct.unpack("<I", g.p.read(a, 4))[0] * k)))
    variants = [("as is", []), ("d1c=13.4 held", [(0x1c, "set", 214.8 / 16)]), ("d1c=11.7 held", [(0x1c, "set", 11.7)]), ("d1c x2", [(0x1c, "d", 2)]), ("d34+d3c x2", [(0x34, "d", 2), (0x3c, "d", 2)]),
                ("root x2", [(0x28, "f3", 2)]), ("frames x0.5", [(0x24, "i", 0.5)]), ("d14 x2", [(0x14, "d", 2)]),
                ("d0c x2", [(0x0c, "d", 2)]), ("d04 x2", [(0x04, "d", 2)])]
    print("slot before:", g.p.read(h + SLOT, 0x44).hex())
    for name, ch in variants:
        home()
        for k in ("back", "run"): g.key_down(k); g.step(1)
        g.step(3)
        s = g.p.read(h + SLOT, 0x44)
        for off, kind, k in ch:
            if kind != "set": scale(off, kind, k)
        hold = [c for c in ch if c[1] == "set"]
        for _ in range(int(os.environ.get('PRE', '8'))):
            for off, kind, v in hold: g.p.write(h + SLOT + off, struct.pack("<d", v))
            g.step(1)
        p0 = np.array(g.hero_pos())
        for _ in range(int(os.environ.get('MEAS', '30'))):
            for off, kind, v in hold: g.p.write(h + SLOT + off, struct.pack("<d", v))
            g.step(1)
        p1 = np.array(g.hero_pos())
        for k in ("back", "run"): g.key_up(k)
        g.p.write(h + SLOT, s); g.step(10)
        print("%-12s %4.0f cm/s   slot doubles @4,c,14,1c: %s" % (name, float(np.linalg.norm((p1 - p0)[[0, 2]])) * 30 / int(os.environ.get('MEAS', '30')),
              [round(struct.unpack_from("<d", s, o)[0], 3) for o in (4, 0xc, 0x14, 0x1c)]))
finally:
    g.close()
