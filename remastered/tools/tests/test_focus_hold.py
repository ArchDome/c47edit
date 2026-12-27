"""Automated headless test: a brief focus loss does not reach the game (c47menu focus_hold.rs; playtest 006: a
Windows screenshot - Win+Shift+S / PrtScn - showed the pause menu).

C1_2 started the real way, c47menu (FocusGraceMs=1500 default). The focus change is posted as the messages Windows
sends (WM_ACTIVATEAPP / WM_ACTIVATE / WM_KILLFOCUS, then WM_ACTIVATEAPP(1) / WM_ACTIVATE(1) / WM_SETFOCUS):
1. back after 0.3 s: held, dropped, nothing delivered; no menu pointer.
2. away for 3 s (the harness window is never in front, so the worker sees the focus elsewhere): delivered to the game
   after the grace time (what the game then does is printed: informational).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_death_wait import ASI

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "FocusGraceMs", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
u32 = headless.u32

def main():
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[ASI])
    res = {}
    fs = lambda: g.plugin_call(ASI, "c47menu_focus")
    def run(secs):
        t = time.time()
        while time.time() - t < secs: g.step(2); time.sleep(0.02)
    def away():
        u32.PostMessageW(g.hwnd, 0x001C, 0, 0); u32.PostMessageW(g.hwnd, 0x0006, 0, 0); u32.PostMessageW(g.hwnd, 0x0008, 0, 0)
    def back():
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0007, 0, 0)
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
        f0 = fs()
        away(); run(0.3); back(); run(1.0)
        f1 = fs(); p1 = g.plugin_call(ASI, "c47menu_pointer")
        print("brief: focus %#x -> %#x, menu pointer %#x" % (f0, f1, p1))
        res["brief: held + dropped, none delivered"] = (f1 & 0xff) == (f0 & 0xff) + 1 and (f1 >> 8 & 0xff) == (f0 >> 8 & 0xff) + 1 \
            and (f1 >> 16 & 0xff) == (f0 >> 16 & 0xff)
        res["brief: no menu"] = p1 == 0
        away(); run(3.0)
        f2 = fs(); p2 = g.plugin_call(ASI, "c47menu_pointer")
        back(); run(1.0)
        print("long: focus %#x, menu pointer while away %#x (informational: the game's own reaction)" % (f2, p2))
        res["long: delivered"] = (f2 >> 16 & 0xff) == (f1 >> 16 & 0xff) + 1
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
