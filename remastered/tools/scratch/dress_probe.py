"""Scratch: checkpoint + disguise. Game 1: take the nearest guard's clothes (test_disguise_noskip's route) and read
47's dress (vfunc 0x508). Game 2: fresh, set it with vfunc 0x504(name, 0) (what the ChangeSuit native 0xfe01c70
calls), read it back, screenshot both."""
import os, sys, struct, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image
u32 = headless.u32
def dress(g):
    h = g.hero(); r = g.remote.call(g.p.u32(g.p.u32(h) + 0x508), (), this=h)
    return g.p.cstr(r, 80) if r else None
shots = []
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc); g.advance(3.0)
    body = np.array(g.char_pos(npc))
    bm = g.remote.alloc(g.p.read(hero + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([70.0, 10.0, 0.0]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
    p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    def he():
        hp = np.array(g.hero_pos()); return (math.degrees(math.atan2(body[2] - hp[2], body[0] - hp[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(60):
        e = he()
        if abs(e) < 3: break
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(-e * 4, 0); g.step(4)
        if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
    print("before:", dress(g))
    g.press("action"); g.advance(6)
    d = dress(g); print("after taking clothes:", d); shots.append(g.shot())
finally:
    g.close()
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(1.5)
    h = g.hero(); name = g.remote.alloc(d.encode() + b"\0")
    path = g.p.modules()["hitmandlc.dlc"] + (0x0fee4f04 - 0x0fcc0000)       # "AllLevels/HitmanDress.zip\HitmanDress"
    print("dress path string:", g.p.cstr(path, 60))
    rc = g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (name, path), this=h); g.advance(2)
    print("fresh game, vfunc 0x504(%r, path) -> %s; dress now %r" % (d, rc, dress(g))); shots.append(g.shot())
finally:
    g.close()
s = Image.new("RGB", (1280, 480))
for i, im in enumerate(shots): s.paste(im.resize((640, 480)), (640 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "dress_probe.png"))
