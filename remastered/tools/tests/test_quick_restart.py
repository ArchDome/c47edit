"""Automated headless test: F10 twice in a mission restarts it (c47menu QuickRestart; part of quick_items' plugin).

Real route (menu -> level list -> C1_2 -> laptop -> power), walk 47 forward, then F10 once (only a hint), F10 again
(posted the way Windows sends F10: WM_SYSKEYDOWN / WM_SYSKEYUP; default key since playtest 004, was F9):
the plugin ends 47 the way a fatal hit does, presses through the death screen (Enter), the briefing laptop's power
button (Esc) and the restart OK (Enter). Expected: the level is pushed again via its pre-scene (the scene log shows
"Prescene push C1_HongKong\\C1_2") and the briefing laptop comes back up; one F10 alone does nothing.
`--wide`: with the widescreen fix at 1280x720. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route + wall-clock key presses by the plugin
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def f10(g):
    """F10 the way Windows delivers it (a system key: WM_SYSKEYDOWN / WM_SYSKEYUP, scan code 0x44)."""
    import ctypes
    u = ctypes.windll.user32
    u.PostMessageW(g.hwnd, 0x0104, 0x79, 1 | (0x44 << 16)); g.step(5)
    u.PostMessageW(g.hwnd, 0x0105, 0x79, 1 | (0x44 << 16) | (3 << 30)); g.step(1)

def main():
    stock = "--stock" in sys.argv
    plugins, extra = ([] if stock else [ASI]), {}
    if "--wide" in sys.argv or os.environ.get("C47_WIDE") == "1":   # + the widescreen fix at 1280x720 (the player's setup)
        import test_menu_keys as T
        plugins = T.wide_plugins() + plugins; extra = {"res": "1280x720"}
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins, **extra)
    ok = False
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l or "cene push" in l]
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.press("esc"); g.advance(10); log()
        g.hold("forward", 2.0); g.advance(0.5)
        p0 = [round(v) for v in g.hero_pos()]
        f10(g); g.advance(1.0); one = log()
        alive_after_one = g.p.u32(g.hero() + 0x3024)
        f10(g)
        seen = []
        for _ in range(160):                         # the plugin times its presses on the wall clock (death screen ~20 s)
            g.advance(0.25); time.sleep(0.25); seen += log()
            if any("Prescene push C1_HongKong\\C1_2" in s for s in seen) and any(s.endswith("C1_2_Laptop") for s in seen[-2:]): break
        g.advance(2); seen += log()
        print("47 walked to %s; one F10: scenes %s, health %d" % (p0, one, alive_after_one))
        print("F10 F10: scenes %s" % seen)
        restarted = any("Prescene push C1_HongKong\\C1_2" in s for s in seen) and any(s.endswith("C1_2_Laptop") for s in seen)
        ok = not one and alive_after_one > 0 and restarted
        print("one press harmless %s, mission restarted %s" % (not one and alive_after_one > 0, restarted))
        if not ok and not stock:
            try: print("debug: plugin state %#x, restart %#x" % (g.plugin_call(ASI, "c47menu_state") & 0xffffffff, g.plugin_call(ASI, "c47menu_rs") & 0xffffffff))
            except Exception as e: print("debug:", e)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
