"""Scratch: C2_1 snapshot 014 (47 walks on water). Hold-places 47 at x,y,z every 0.2 s for HOLD s (until collision
has streamed in), releases, then walks him toward world angle DEG and logs positions, health and screenshots.
usage: python water014_probe.py x,y,z deg [hold_s] [shotdir]   (C47_GAME env = test install to use)"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
POS = [float(v) for v in sys.argv[1].split(",")]; DEG = float(sys.argv[2])
HOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0
SHOTS = sys.argv[4] if len(sys.argv) > 4 else None
ASI = os.environ.get("C47_ASI", os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi"))
CH, TAG = "C2_RotterdamHarbor", os.environ.get("C47_TAG", "C2_1")

def place(g, pos, deg):
    yaw = math.radians(deg - 180.0); h = g.hero(); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, -s, 0, c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

src = os.environ.get("C47_LEVEL") or os.path.join(headless.GAME, CH, TAG + ".zip")
path, rel = headless.private_level(CH); shutil.copy2(src, path)
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, plugins=[ASI] if os.path.exists(ASI) else [], timeout=180)
    try:
        g.advance(float(os.environ.get("WAIT", "3.0")))
        print("start", [round(v) for v in g.hero_pos()]); g.advance(4.0); print("start +4 s", [round(v) for v in g.hero_pos()])
        hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        if os.environ.get("LADDERS"):      # stand in front of each ladder (x -8504, facing -x), walk at it, tap action at 3 s
            for zz in (-4799.0, 4810.0):
                place(g, (-8504.0, 459.5, zz), 180.0); g.advance(1.0); print("placed", [round(v) for v in g.hero_pos()]); ys = []
                g.key_down("forward")
                for i in range(24):
                    g.advance(0.25); ys.append([round(v) for v in g.hero_pos()])
                    if i % 3 == 2: g.key_down("forward")
                    if i == 12: g.press("action")
                g.key_up("forward"); g.advance(1.0); ys.append([round(v) for v in g.hero_pos()]); print("ladder z", zz, "trace", ys)
                if SHOTS: os.makedirs(SHOTS, exist_ok=True); g.shot(os.path.join(SHOTS, "ladder_%d.png" % zz))
        for i in range(int(HOLD / 0.2)):
            place(g, POS, DEG); g.advance(0.2)
            if i % 10 == 0: print("hold", i, [round(v) for v in g.hero_pos()])
        print("after hold", [round(v) for v in g.hero_pos()], "health", hp())
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); g.shot(os.path.join(SHOTS, "held.png"))
        g.advance(2.0); print("released, 2 s later", [round(v) for v in g.hero_pos()], "health", hp())
        g.key_down("forward"); tr = []
        for i in range(32):
            g.advance(0.25); tr.append([round(v) for v in g.hero_pos()])
            if i % 3 == 2: g.key_down("forward")
        g.key_up("forward"); g.advance(1.5)
        print("trace", tr); print("end", [round(v) for v in g.hero_pos()], "health", hp())
        if SHOTS: g.shot(os.path.join(SHOTS, "end.png"))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
