"""Automated headless test: the disguise change can't be skipped by moving until about halfway (c47turn DisguiseNoSkip
+ DisguiseFull + DisguiseHold=50; playtest 003: "any movement still skips it"; 007 notes: "skippable about halfway
with movement").

C1_2: the nearest NPC is killed (the scripts' Die native), 47 is placed 70 cm from the body facing it, the action key
takes the clothes, and forward is held right away. Stock: the input handler stops "Change_Clothes" as soon as a
movement bit is set - 47 walks off at once. Fixed: 47 stands still through the first half of the Change_Clothes clip
(238 frames at 25 fps = 9.5 s; suit swap at frame 60 = 2.4 s; DisguiseHold 50 = 4.76 s - before 007 the whole 9.5 s
was held) and walks off after it. Prints 47's travel at 1 s, 4 s and 8 s.
`--stock`: without the plugin (expected to FAIL).
"""
import os, struct, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
RUN_ALONE = "timing"  # timing-sensitive under the full suite's load (2026-11-30): runs after the parallel batch
os.environ["C47_CRASHLOG"] = "0"   # with the crash-catching debugger attached c47turn's counters stay 0 (2026-11-30, cause open: HEADLESS.md)
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47turn.asi")
u32 = headless.u32
# DisguiseNoSkip=0 (c47turn CL_ON): movement ends Change_Clothes as stock. ([Move], not [Movement]; DisguiseHold=0 would
# still hold 47 until the suit swap at 2.4 s)
MUTATE = [("ini", "c47turn", "Move", "DisguiseNoSkip", "0")]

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
        dist = lambda: float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        g.advance(1.0); early = dist()
        g.advance(3.0); mid = dist()                      # 4 s: inside the held half (DisguiseHold 50 = 4.76 s)
        g.advance(4.0); late = dist()                     # 8 s: moving ended the change after the half
        g.key_up("forward"); g.step(2)
        st = 0 if stock else g.plugin_call(ASI, "c47turn_disguise_state")
        print("forward held from the start: moved %.0f cm after 1 s, %.0f cm after 4 s, %.0f cm after 8 s; plugin state %d (3 = hooks in + suit swapped)" % (early, mid, late, st))
        ok = early < 20 and mid < 20 and late > 100 and st == 3
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
