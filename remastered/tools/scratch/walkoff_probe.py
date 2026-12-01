"""Scratch: put 47 at x,y,z facing `deg` (world angle in x/z, 0 = +x, 90 = +z) in a test copy of the built level with
rr_water_walls applied (or stock), walk / run forward; prints position every 0.25 s.
usage: python walkoff_probe.py <chapter> <tag> open|stock|nobg|nonowalk x,y,z deg [run]"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, c47spk as S, rr_water_walls
import numpy as np
CH, TAG, VAR = sys.argv[1:4]; POS = [float(v) for v in sys.argv[4].split(",")]; DEG = float(sys.argv[5]); RUN = "run" in sys.argv[6:]
SRC = os.path.join(headless.GAME, CH, TAG + ".zip")
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
def build(p):
    lv = S.Level(SRC)
    if VAR == "open": print("changed", rr_water_walls.apply(lv, TAG))
    if VAR.startswith("sunk:"):              # walls kept, moved down so their top is at the given height
        import struct as st, c47_handmade_split as H, c47mesh as M, testcopy
        W = testcopy.world_positions(lv); top = float(VAR[5:])
        for o in lv.objects:
            if o.classname == "ZSTDOBJ" and rr_water_walls.targets(TAG, o) and ("Garden" in o.path[-1] or os.environ.get("ALL")):
                v = np.frombuffer(M.mesh_raw(lv, o)["verts"], dtype="<f4").reshape(-1, 3)
                hi = (np.c_[v, np.ones(len(v))] @ W[o.id])[:, 1].max()
                pos = st.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(o.hoff)[4])
                H._set_place(lv, o, pos=(pos[0], pos[1] - (hi - top), pos[2])); print("sunk", o.name, "by", round(float(hi - top)))
    if VAR in ("nobg", "nonowalk"):           # walls kept, one flag cleared
        n = 0
        for o in lv.objects:
            if o.classname == "ZSTDOBJ" and rr_water_walls.targets(TAG, o): o.set("Background" if VAR == "nobg" else "NoWalk", 0); n += 1
        print(VAR, n)
    lv.dirty.add(lv.objects[0]); lv.save(p)
def place(g, pos, yaw):
    h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)
path, rel = headless.cached_level(CH, build, key=("walkoff_probe", TAG, VAR, os.environ.get("ALL")), depends=[SRC, os.path.join(TOOLS, "rr_water_walls.py")])
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, plugins=[ASI], timeout=180)
    try:
        g.advance(float(os.environ.get("WAIT", "3")))
        # forward at yaw t is world angle 180 + t (test_water_walls calibration, same in every level)
        place(g, POS, math.radians(DEG - 180.0)); g.advance(1.0)
        hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        print("settled at", [round(v) for v in g.hero_pos()], "health", hp())
        if RUN: g.key_down("run")
        g.key_down("forward"); tr = []
        for i in range(24):
            g.advance(0.25); tr.append([round(v) for v in g.hero_pos()])
            if i % 3 == 2: g.key_down("forward")
        g.key_up("forward"); g.key_up("run"); g.advance(1.5)
        print("trace", tr); print("end", [round(v) for v in g.hero_pos()], "health", hp(), "drown dbg %#x" % g.plugin_call(ASI, "c47menu_drown"))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
