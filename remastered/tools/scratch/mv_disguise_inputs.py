"""Probe (playtest 004 "putting on a disguise still finishes instantly if you move during the animation"): the
test_disguise_noskip set-up (C1_2, nearest NPC killed, 47 70 cm from the body facing it) with the owner's plugin set
(c47turn + c47menu), and a chosen input during the change. Prints 47's travel, the animation playing, the c47turn
disguise counters, every few frames.
python tools/scratch/mv_disguise_inputs.py <scenario> [--stock]
scenarios: walk_in (W held before the action key), strafe, back, sprint (run+W), mouse, crouch (Ctrl), sneak,
           holster, item3, fire, wheel, turnkeys"""
import os, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
os.environ.setdefault("C47_CRASHLOG", "0")
import numpy as np
from pe_util import Bin
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
TURN = os.path.join(PL, "c47turn.asi"); MENU = os.path.join(PL, "c47menu.asi")
u32 = headless.u32

def anim_name(g, hero):
    a = g.p.u32(g.p.u32(hero + 0x1f6) + 0x28)
    if not a or not g.p.read(a + 0x88, 1)[0]: return ""
    return g.p.read(g.p.u32(a + 0x7c) + 0x7c, 40).split(b"\0")[0].decode("latin-1")

def main():
    sc = sys.argv[1]; stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[MENU] if stock else [TURN, MENU])
    b = Bin(TURN); exp = b.exports["c47turn_disguise"] - b.base
    cnt = lambda: (0,) * 6 if stock else struct.unpack("<6I", g.p.read(g.p.modules()["c47turn.asi"] + exp, 24))
    try:
        g.advance(1.5)
        hero = g.hero(); h = np.array(g.hero_pos())
        npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)   # Die native
        g.advance(3.0)
        body = np.array(g.char_pos(npc))
        dist0 = 160.0 if sc == "walk_in" else 70.0
        m = g.p.read(hero + 0x8c4, 36)
        bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([dist0, 10.0, 0.0]))) + bytes(4))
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
        print("body %.0f cm away, facing error %.1f deg" % (np.linalg.norm((body - np.array(g.hero_pos()))[[0, 2]]), he()))
        start = np.array(g.hero_pos())
        dist = lambda: float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        rep = lambda k: u32.PostMessageW(g.hwnd, 0x0100, headless.Game.KEYS[k][0], 1 | (headless.Game.KEYS[k][1] << 16) | (1 << 30))
        if sc == "walk_in":                      # walk at the body, action once within 75 cm
            g.key_down("forward")
            for k in range(60):
                g.step(1)
                if k % 3 == 2: rep("forward")
                if np.linalg.norm((body - np.array(g.hero_pos()))[[0, 2]]) < 75: break
            start = np.array(g.hero_pos())
        g.key_down("action"); g.step(5); g.key_up("action"); g.step(1)
        held = {"strafe": ["left"], "back": ["back"], "sprint": ["run", "forward"], "turnkeys": ["turnleft"],
                "walk_in": ["forward"]}.get(sc, [])
        for k in held: g.key_down(k)
        out = []
        for f in range(0, 420):
            if sc == "mouse" and f % 2 == 0 and f < 300:
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); g.turn(60 if (f // 40) % 2 else -60, 0, steps=1)
            if sc == "crouch" and f in (10, 100, 200): g.key_down("ctrl")
            if sc == "crouch" and f in (60, 150, 260): g.key_up("ctrl")
            if sc == "sneak" and f in (10, 100): g.press("sneak")
            if sc == "holster" and f in (10, 100): g.press("holster")
            if sc == "item3" and f in (10, 100): g.press("3")
            if sc == "fire" and f in (10, 100):
                u32.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, 0)
            if sc == "wheel" and f in (10, 14, 18, 100):
                u32.PostMessageW(g.hwnd, 0x020A, (-120 & 0xffff) << 16, 0)
            if f % 3 == 2:
                for k in held: rep(k)
            g.step(1)
            if f % 15 == 0: out.append((f, round(dist()), anim_name(g, hero), cnt()[:5]))
        for k in held: g.key_up(k)
        for r in out: print("  f%3d moved %4d cm  anim %-22s counters %s" % r)
    finally:
        g.close()

if __name__ == "__main__":
    main()
