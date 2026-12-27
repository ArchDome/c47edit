"""Automated headless test: T = take clothes (c47menu ctx_hold.rs hc_take; playtest 005).

C1_2, lockstep, c47menu: test_hold_context's set-up (the nearest NPC killed, 47 70 cm from the body facing it, the
view tilted until the context menu has entries: "Pick up UZI / Take clothes / Cancel"). One T press (posted down, a
frame, up - a tap, not a fast-forward hold): the plugin opens the context menu, steps it to "Take clothes" and
chooses it -> 47 wears the guard's outfit, the menu is closed, the counter says one take chosen and no cancel.
Key hints (playtest 005): before that, the menu opened with a right click shows "Take clothes (T)" (the level locale
rewritten in place, hints.rs; "Drag (B)" too, and the "Mission failed" restart line since 69c6fbf: 3 texts rewritten).
Then T again at the same body (no clothes left to take): the menu closes again within 1 s (Cancel; review
2026-12-01: it used to step 13 notches first). The plugin runs from a copy with ThirdPersonMode=1 (the classic
centred view the set-up aims for: over the shoulder, the default since 007, the camera ray passes 35 cm to the right of
the body and the menu stays empty). `--stock`: no plugin (expected to FAIL: T is the stock game's nothing).
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_hold_context import ASI as SRC, setup, dress, cs, wall, wheel
u32 = headless.u32

RUN_ALONE = "timing"              # the plugin steps the menu on the wall clock (worker)
headless.Game.KEYS.setdefault("t", (0x54, 0x14))
PLUG = os.path.join(TOOLS, "test-results", "take_clothes_plugins")
ASI = os.path.join(PLUG, "c47menu.asi")
# tests/mutate.py: lib.rs:549 TakeClothesKey=0 (0 = off; a key at 0 also hides its native row, so Hitman.cfg can't bind it -
# lesson 29) and lib.rs:657 KeyHints=0 (no "Take clothes (T)" text). Its --stock exits FAIL before the checks (lesson 24).
MUTATE = [("ini", "c47menu", "Menu", "TakeClothesKey", "0"), ("ini", "c47menu", "Menu", "KeyHints", "0")]

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nThirdPersonMode=1\n")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        wall(g, 1.5)                                        # the key hints are written ~0.3 s after the CUI shows up
        # ... by a scan of the process memory on the worker thread; a body copies its "Take clothes" text when the man
        # dies, so the kill in setup() must come after the scan (a player can't kill anyone that early)
        t0 = time.time()
        while not stock and g.plugin_call(ASI, "c47menu_key_hints") & 0xffff < 2 and time.time() - t0 < 10: wall(g, 0.25)
        print("key hints written %.1f s after the first 1.5 s (texts %d)" % (time.time() - t0, g.plugin_call(ASI, "c47menu_key_hints") & 0xffff if not stock else 0))
        setup(g); g.step(5)
        cui = (g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff) if not stock else 0
        if not cui: raise SystemExit("no CUI (stock run): FAIL")
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 120); g.step(4)
        # key hints (hints.rs): the menu's entry reads "Take clothes (T)"; then the menu is put away again
        c = (240 << 16) | 320
        u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.3)
        texts = set()
        for st in (-1, 1, 1): wheel(g, st); texts.add(cs(g, cui)["text"])
        u32.PostMessageW(g.hwnd, 0x0204, 2, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0205, 0, c); wall(g, 0.5)
        hints = g.plugin_call(ASI, "c47menu_key_hints")
        print("menu entries seen %s; key hint texts rewritten %d (scans %d); menu open after: %d" % (
            sorted(texts), hints & 0xffff, hints >> 16, cs(g, cui)["open"]))
        for _ in range(12):                                 # re-aim: the crosshair may have slipped off the body
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 60); g.step(4)
        s0 = cs(g, cui); d0 = dress(g)
        g.key_down("t"); g.step(1); g.key_up("t")
        wall(g, 1.5); g.advance(4.0)
        s1 = cs(g, cui); d1 = dress(g); n = g.plugin_call(ASI, "c47menu_take")
        print("menu before %s, after %s; outfit %r -> %r; takes %d tries %d cancels %d" % (
            s0, s1, d0, d1, n & 0xff, (n >> 8) & 0xff, (n >> 16) & 0xff))
        # review 2026-12-01: T on a menu without "Take clothes" (this body after the take) cancels quickly
        for _ in range(12):
            if cs(g, cui)["count"] > 0: break
            g.turn(0, 60); g.step(4)
        g.key_down("t"); g.step(1); g.key_up("t"); wall(g, 1.0)
        n2 = g.plugin_call(ASI, "c47menu_take"); s2 = cs(g, cui)
        print("second T (no clothes left): takes %d tries %d cancels %d, menu open %d" % (n2 & 0xff, (n2 >> 8) & 0xff, (n2 >> 16) & 0xff, s2["open"]))
        quick_cancel = (n2 & 0xff) == 1 and ((n2 >> 8) & 0xff == 1 or (n2 >> 16) & 0xff == 1) and s2["open"] == 0
        ok = quick_cancel and "Take clothes (T)" in texts and (hints & 0xffff) == 3 and s0["count"] > 0 and d1 != d0 and s1["open"] == 0 and (n & 0xff) == 1 and (n >> 16) & 0xff == 0 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
