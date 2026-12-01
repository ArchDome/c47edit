"""Scratch: 47's start spot / facing and the guard's position in test_escort's level (to teleport there later)."""
import os, sys, math, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, place_near_guard
GUARD, BOX = "RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2"
def build(p): place_near_guard.run(GUARD, BOX, dst=p)
path, rel = headless.cached_level("C1_HongKong", build, key=("escort", GUARD, BOX),
    depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "re", "place_near_guard.py"),
             os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
try:
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True)
    try:
        g.advance(0.1); h = g.hero_pos(); print("47", [round(v) for v in h], "yaw", round(g.hero_yaw()))
        nm = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        for t in g.characters():
            p = g.char_pos(t); d = math.dist(p, h)
            if d < 1500: print(nm(t), [round(v) for v in p], round(d), "view", [round(v, 2) for v in struct.unpack("<3f", g.p.read(g.p.u32(t + 4), 12))])
    finally: g.close()
finally:
    if os.path.exists(path): os.remove(path)
