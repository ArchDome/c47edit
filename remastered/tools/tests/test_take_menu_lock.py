"""Automated headless test: taking clothes picked from the context menu can't be skipped by moving (playtest 006: "the
T hotkey works, the menu pick is still interruptible"). c47menu + c47turn (DisguiseNoSkip / DisguiseFull).

C1_2, test_hold_context's set-up (nearest NPC killed, 47 70 cm from the body facing it). argv: `menu` (default) =
right click opens the context menu, the wheel steps to "Take clothes", a left click chooses it; `t` = the T hotkey; `held` = the menu pick with forward already held; `holde` = the menu opened by holding E.
Then forward is held: 47 must stand still through the held half of the change (< 20 cm after 1 s and 4 s; c47turn
DisguiseHold=50 lets a move end it from 4.76 s on - 007 notes) and the outfit changes.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_hold_context import ASI, setup, dress, cs, wall, wheel
u32 = headless.u32

RUN_ALONE = True
os.environ["C47_CRASHLOG"] = "0"          # c47turn's counters stay 0 with the crash debugger attached (HEADLESS.md)
TURN = os.path.join(os.path.dirname(ASI), "c47turn.asi")
headless.Game.KEYS.setdefault("t", (0x54, 0x14))

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "menu"
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI, TURN])
    ok = False
    try:
        wall(g, 1.5)
        setup(g); g.step(5)
        cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 120); g.step(4)
        d0 = dress(g); start = np.array(g.hero_pos())
        c = (240 << 16) | 320
        if mode == "t":
            g.key_down("t"); g.step(1); g.key_up("t"); wall(g, 1.2)
        elif mode == "holde":                                             # hold E = the menu (ctx_hold.rs), wheel, click
            g.key_down("action"); wall(g, 0.6)
            for _ in range(8):
                if cs(g, cui)["text"].lower().startswith("take clothes"): break
                wheel(g, 1)
            print("menu entry: %r (open %d)" % (cs(g, cui)["text"], cs(g, cui)["open"]))
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)
            g.key_up("action"); g.step(3)
        else:
            u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
            for _ in range(8):
                if cs(g, cui)["text"].lower().startswith("take clothes"): break
                wheel(g, 1)
            print("menu entry: %r" % cs(g, cui)["text"])
            if mode == "held": g.key_down("forward"); g.step(3)          # already walking when the pick is made
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(3)
        dist = lambda: float(np.linalg.norm((np.array(g.hero_pos()) - start)[[0, 2]]))
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        dis = g.remote.call(k, (g.plugin_handles[TURN], g.remote.alloc(b"c47turn_disguise\0")))
        trace = []
        for _ in range(6):
            trace.append((round(dist()), g.p.u32(dis), g.p.u32(dis + 8))); g.step(3)
        print("after the pick (cm moved, changes started, movement frames held):", trace)
        if os.environ.get("LOCK_RUN"): g.key_down("run")
        g.key_down("forward")
        g.advance(1.0); early = dist()
        g.advance(3.0); mid = dist()                                     # 4 s: inside the held half (DisguiseHold 50 = 4.76 s)
        g.key_up("forward"); g.step(2)
        if os.environ.get("LOCK_RUN"): g.key_up("run")
        g.advance(5.0); d1 = dress(g)
        print("%s: moved %.0f cm after 1 s, %.0f cm after 4 s; outfit %r -> %r; c47turn state %d" % (
            mode, early, mid, d0, d1, g.plugin_call(TURN, "c47turn_disguise_state")))
        ok = early < 20 and mid < 20 and d1 != d0 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
