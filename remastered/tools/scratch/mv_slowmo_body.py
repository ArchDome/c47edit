"""Playtest 004 "bodies shot in slow-mo freeze in mid-air": C1_2, nearest NPC, 47 placed 4 m away facing it, time
scale (ZSysInterface +0x398d) set to SCALE (env, default 0.1), the NPC killed (Die native), screenshots after
F frames (env FRAMES, default 10,30,90,300,900). Also counts game seconds. python tools/scratch/mv_slowmo_body.py"""
import os, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
scale = float(os.environ.get("SCALE", "0.1")); frames = [int(x) for x in os.environ.get("FRAMES", "10,30,90,300,900").split(",")]
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
plugins = [] if os.environ.get("NOPLUG") else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
try:
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    body = np.array(g.char_pos(npc))
    m = g.p.read(hero + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([400.0, 10.0, 0.0]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
    p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    def he():
        hp = np.array(g.hero_pos()); return (math.degrees(math.atan2(body[2] - hp[2], body[0] - hp[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(60):
        e = he()
        if abs(e) < 3: break
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(-e * 4, 0); g.step(4)
        if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
    si = g.sysinterface()
    g.p.write(si + 0x398d, struct.pack("<f", scale)); g.step(2)
    t0 = g.time()
    g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)
    done = 0
    for f in frames:
        g.step(f - done); done = f
        path = os.path.join(HERE, "sm_%s_%04d.png" % (os.environ.get("TAG", str(scale)), f))
        g.shot(path); print("frame %d game +%.2f s -> %s" % (f, g.time() - t0, path))
finally:
    g.close()
