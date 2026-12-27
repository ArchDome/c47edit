"""Automated headless test: switching away from the game sticks (scripts\\c47gfx.asi, plugins/c47gfx/src/focus.rs).

Playtest 004: "the game pulls focus back, you can't click your browser". RenderOpenGL re-centres the real cursor on
every mouse move while its clip flag is on (also when the game is behind another program and the cursor only
crosses its window), clips the cursor and SetFocus()es on activation, SetCapture()s on button presses, and calls
SetForegroundWindow at window setup. c47gfx gates those five imports: they reach Windows only while a window of the
game is the foreground window; on switching away the cursor clip is released and held keys/buttons are let go; mouse
and key presses that arrive while the game is behind are dropped (WM_NULL).

The game runs on the harness's hidden test desktop (its own desktop and windows - never the owner's): there it is
never the foreground window, so the test also uses the plugin's export c47gfx_focus_force to play "in front".
Lockstep, C1_2, c47gfx injected; the harness's own user32 no-ops stay in (nothing reaches the real cursor).
  A  in front: activation + mouse moves + a click   -> the calls pass (SetCursorPos > 0), 47 turns
  B  switched away (forced behind): the same input, plus the activation messages that make the renderer SetFocus +
     clip  -> 0 calls pass (SetFocus / ClipCursor blocked), 47 does not turn, the clip was released once
  C  ask Windows (hidden desktop = behind): the same -> 0 calls pass, 47 does not turn
`--stock`: the gates off (env C47GFX_FOCUS_FIX=0: counted, all passed) - expected to FAIL in B and C.
"""
import ctypes, os, sys
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

RUN_ALONE = False
MUTATE = [("env", "C47GFX_FOCUS_FIX", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
u32 = ctypes.windll.user32
NAMES = ("SetForegroundWindow", "SetFocus", "SetCapture", "ClipCursor", "SetCursorPos")

def counts(g):
    c = [g.plugin_call(GFX, "c47gfx_focus_count", (i,)) for i in range(13)]
    return {"passed": c[0:5], "blocked": c[5:10], "releases": c[10], "dropped": c[11], "ups": c[12]}

def poke(g, sign):
    """What a player's mouse does to a window: activation (A only matters), 12 moves of 40 px, a click."""
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    for _ in range(12):
        x = cx + 40 * sign
        u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (x & 0xFFFF)); g.step(1)
    u32.PostMessageW(g.hwnd, 0x0201, 1, (cy << 16) | cx); g.step(2)
    u32.PostMessageW(g.hwnd, 0x0202, 0, (cy << 16) | cx); g.step(2)
    g.step(4)

def yaw_delta(a, b):
    return (b - a + 180) % 360 - 180

def main():
    stock = "--stock" in sys.argv
    os.environ.pop("C47GFX_ASSUME_FOCUS", None)
    if stock: os.environ["C47GFX_FOCUS_FIX"] = "0"
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[GFX])
    ok = False
    try:
        st = g.plugin_call(GFX, "c47gfx_focus_state")
        print("c47gfx focus state 0x%x (1 render gates, 2 message filter, 8 fix on)" % st)
        res = {}
        for phase, force in (("A in front", 1), ("B switched away", 2), ("C ask Windows", 0)):
            g.plugin_call(GFX, "c47gfx_focus_force", (force,))
            g.step(3)                                   # the watcher (10 ms) sees the switch
            if force == 1:
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(3)
            before = counts(g); y0 = g.hero_yaw()
            if force != 1:      # the renderer's own activation path while behind (SetFocus + ClipCursor): gated
                u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(3)
            poke(g, 1 if force == 1 else -1)
            after = counts(g); y1 = g.hero_yaw()
            passed = [b - a for a, b in zip(before["passed"], after["passed"])]
            blocked = [b - a for a, b in zip(before["blocked"], after["blocked"])]
            res[force] = (passed, yaw_delta(y0, y1), after, blocked)
            print("%-16s passed %s  blocked %s  dropped +%d  47 turned %+.1f deg  (clip releases %d, ups posted %d)" % (
                phase, dict(zip(NAMES, passed)), dict(zip(NAMES, blocked)), after["dropped"] - before["dropped"],
                yaw_delta(y0, y1), after["releases"], after["ups"]))
        pa, ya, _, _ = res[1]; pb, yb, ab, _ = res[2]; pc, yc, _, _ = res[0]
        checks = [("A: the game re-centres the cursor while in front", pa[4] > 0),
                  ("A: 47 turns while in front", abs(ya) > 2),
                  ("B: no focus/cursor call reaches Windows after switching away", sum(pb) == 0),
                  ("B: 47 does not turn while behind", abs(yb) < 0.5),
                  ("B: the renderer's re-activation (SetFocus / ClipCursor) was held back", sum(res[2][3]) > 0),
                  ("B: the cursor clip was released on switching away", ab["releases"] >= 1),
                  ("C: hidden desktop (real check) counts as behind: no call passes", sum(pc) == 0),
                  ("C: 47 does not turn", abs(yc) < 0.5),
                  ("game alive", g.alive())]
        for name, c in checks: print("  %-66s %s" % (name, "ok" if c else "FAIL"))
        ok = all(c for _, c in checks)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
