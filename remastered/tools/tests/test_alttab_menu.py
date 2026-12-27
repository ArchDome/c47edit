"""Automated headless test: alt-tab away from the MAIN MENU and back leaves the menu usable (playtest 007: "Alt-tab to the
game: blue loading wheel cursor, nothing clickable (main menu)"; c47menu focus_hold.rs / window.rs).

Game(None): boot to the level list. The focus change is posted as the messages Windows sends (see test_focus_hold):
away for 3 s (the harness window is never in front, so the worker delivers the deactivation after the grace time), then
back. While away, two more deactivations arrive (the game's own handling of the first sends them): they must pass straight through (not be
held again), and the activation on the way back must reach the game (c47menu_focus_pass). Afterwards a click on the level row +
Enter must start the briefing laptop (the screen changes a lot).
`--stock` = without the plugin.   exit 0 = pass
"""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

MUTATE = [("ini", "c47menu", "Menu", "FocusGraceMs", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
u32 = headless.u32

def main():
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[] if stock else [ASI])
    ok = False
    def run(secs):
        t = time.time()
        while time.time() - t < secs: g.step(2); time.sleep(0.02)
    def away():
        u32.PostMessageW(g.hwnd, 0x001C, 0, 0); u32.PostMessageW(g.hwnd, 0x0006, 0, 0); u32.PostMessageW(g.hwnd, 0x0008, 0, 0)
    def back():
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); u32.PostMessageW(g.hwnd, 0x0007, 0, 0)
    def pass_count():                  # 0 without the plugin (--stock, or mutate.py's no_plugin): the checks then fail
        return g.plugin_call(ASI, "c47menu_focus_pass") if ASI in g.plugin_handles else 0
    try:
        g.menu_level_list(); g.advance(2)
        a = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "alttab_0.png")).convert("L"), dtype=int)
        away(); run(3.0)
        u32.PostMessageW(g.hwnd, 0x001C, 0, 0); u32.PostMessageW(g.hwnd, 0x0008, 0, 0); run(0.5)     # what the game's own handling sends meanwhile
        mid = pass_count()
        back(); run(1.5)
        end = pass_count()
        print("focus_pass while away %#x, after back %#x" % (mid, end))
        b = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "alttab_1.png")).convert("L"), dtype=int)
        print("after alt-tab: screen change vs before %.1f" % np.abs(a - b).mean())
        row = g.LEVEL_ROWS.index("C1_2")
        g.menu_click(120, 190 + 18 * row); g.step(10); g.press("enter"); g.advance(10)
        c = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "alttab_2.png")).convert("L"), dtype=int)
        d = np.abs(b - c).mean()
        print("level click + Enter: screen change %.1f" % d)
        # judged the same with and without the plugin (batch 1 audit: --stock used to skip the focus_pass checks, so a
        # stock game that still reached the briefing passed on d > 8 alone)
        ok = g.alive() and d > 8 and (mid & 0xff) == 2 and mid >> 16 == 1 and (end >> 8 & 0xff) >= 1 and end >> 16 == 0
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
