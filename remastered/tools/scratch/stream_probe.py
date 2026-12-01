"""Scratch (also the fountain basin: give its spot): C1_4 garden stream without its walls - 47 walked in from (-3100,-600,5600) going west; from where he ends
(the bed), try walking in 8 directions (3 s each, from the same spot) and print where he gets to.
usage: python stream_probe.py [x,y,z]"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, c47spk as S, rr_water_walls
import numpy as np
SRC = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
def build(p):
    lv = S.Level(SRC); rr_water_walls.apply(lv, "C1_4"); lv.dirty.add(lv.objects[0]); lv.save(p)
def place(g, pos, deg):
    yaw = math.radians(deg - 180.0); h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)
path, rel = headless.cached_level("C1_HongKong", build, key=("stream_probe",), depends=[SRC, os.path.join(TOOLS, "rr_water_walls.py")])
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, timeout=180)
    try:
        g.advance(3.0)
        spot = [float(v) for v in sys.argv[1].split(",")] if len(sys.argv) > 1 else [-3822.0, -1100.0, 5397.0]
        for deg in ([float(v) for v in os.environ["DEGS"].split(",")] if os.environ.get("DEGS") else range(0, 360, 45)):
            place(g, spot, deg); g.advance(0.6); a = np.array(g.hero_pos())
            g.key_down("forward")
            tr = []
            for i in range(int(float(os.environ.get("SECS", "3")) / 0.25)):
                g.advance(0.25)
                if i % 3 == 2: g.key_down("forward")
                if i % 8 == 7: tr.append([round(v) for v in g.hero_pos()])
            g.key_up("forward"); b = np.array(g.hero_pos())
            if os.environ.get("SECS"): print("   trace every 2 s:", tr)
            print("deg %3d: from %s -> %s (moved %.0f cm)" % (deg, [round(float(v)) for v in a], [round(float(v)) for v in b], np.linalg.norm((b - a)[[0, 2]])))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
