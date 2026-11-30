"""Automated headless test: the disguise change can't be skipped by moving - first half forced (c47turn
DisguiseNoSkip, part of steady_turn's plugin).

C1_2: the nearest NPC is killed (the scripts' Die native), 47 is placed 70 cm from the body facing it, the action key
takes the clothes, and forward is held right away. Stock: the input handler stops "Change_Clothes" as soon as a
movement bit is set - 47 walks off at once. Fixed: 47 stands still until the frame-60 suit swap (c47turn's swap flag
gets set) and walks afterwards (the pat-down half stays skippable). Prints 47's travel in the first 1.0 s and after.
`--stock`: without the plugin (expected to FAIL).
"""
import os, struct, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47turn.asi")
u32 = headless.u32

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(1.5)
        hero = g.hero(); h = np.array(g.hero_pos())
        npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
        g.remote.call(g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000), (), this=npc)   # Die native
        g.advance(3.0)
        body = np.array(g.char_pos(npc))
        # 47 70 cm from the body, then turn him to face it (measured heading: walk back a moment)
        m = g.p.read(hero + 0x8c4, 36)
        bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(body + np.array([70.0, 10.0, 0.0]))) + bytes(4))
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
        g.press("action"); g.step(3)
        g.key_down("forward")
        g.advance(1.0); early = float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        g.advance(3.0); late = float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        g.key_up("forward"); g.step(2)
        st = 0 if stock else g.plugin_call(ASI, "c47turn_disguise_state")
        print("forward held from the start: moved %.0f cm in the first 1.0 s, %.0f cm after 4 s; plugin state %d (3 = hooks in + suit swapped)" % (early, late, st))
        ok = early < 20 and late > 100 and st == 3
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
