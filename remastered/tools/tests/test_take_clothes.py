"""Automated headless test: T = take clothes (c47menu ctx_hold.rs hc_take; playtest 005).

C1_2, lockstep, c47menu: test_hold_context's set-up (the nearest NPC killed, 47 70 cm from the body facing it, the
view tilted until the context menu has entries: "Pick up UZI / Take clothes / Cancel"). One T press (posted down, a
frame, up - a tap, not a fast-forward hold): the plugin opens the context menu, steps it to "Take clothes" and
chooses it -> 47 wears the guard's outfit, the menu is closed, the counter says one take chosen and no cancel.
Key hints (playtest 005): before that, the menu opened with a right click shows "Take clothes (T)" (the level locale
rewritten in place, hints.rs; "Drag (B)" too: 2 texts rewritten).
`--stock`: no plugin (expected to FAIL: T is the stock game's nothing).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_hold_context import ASI, setup, dress, cs, wall, wheel
u32 = headless.u32

RUN_ALONE = True                    # the plugin steps the menu on the wall clock (worker)
headless.Game.KEYS.setdefault("t", (0x54, 0x14))

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        wall(g, 1.5)                                        # the key hints are written ~0.3 s after the CUI shows up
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
        ok = "Take clothes (T)" in texts and (hints & 0xffff) == 2 and s0["count"] > 0 and d1 != d0 and s1["open"] == 0 and (n & 0xff) == 1 and (n >> 16) & 0xff == 0 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
