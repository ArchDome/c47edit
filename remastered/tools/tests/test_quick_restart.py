"""Automated headless test: F11 twice in a mission restarts it (c47menu QuickRestart; part of quick_items' plugin).

Real route (menu -> level list -> C1_2 -> laptop -> power), walk 47 forward, then F11 once (only a hint), F11 again
(default key since playtest 006 - was F10, F9 before that):
the plugin ends 47 the way a fatal hit does, presses through the death screen (Enter), the briefing laptop's power
button (Esc) and the restart OK (Enter). Expected: the level is pushed again via its pre-scene (the scene log shows
"Prescene push C1_HongKong\\C1_2") and the briefing laptop comes back up; one F11 alone does nothing.
`--wide`: with the widescreen fix at 1280x720. `--stock`: without the plugin (expected to FAIL).
`--level C2_1`: another mission (level-list order; playtest 030: F11 F11 in C2_1 crashed in System.dll).
Q55: the restart must take the QuitLevel route with no fallback to the kill. The plugin's test hook c47menu_ql_same_tick(1)
makes the start stamp an even tick and runs the worker's check in that same tick: the case where the old `now | 1`
stamp read one ms in the future (u32::MAX elapsed) and fell back to the slow kill + death screen about every second
restart. `--any-tick`: without the hook. Env C47_Q55_OLD_STAMP=1 (mutate.py): the hook stamps the old way (expected FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route + wall-clock key presses by the plugin
MUTATE = [("ini", "c47menu", "Menu", "QuickRestartKey", "0"),   # tests/mutate.py (lib.rs:640, 0 = off; audit batch 9)
          ("env", "C47_Q55_OLD_STAMP", "1")]                  # the QuitLevel start stamped now | 1 (Q55): falls back to the kill
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def f10(g):
    """F11 (a normal key: WM_KEYDOWN / WM_KEYUP, scan code 0x57)."""
    import ctypes
    u = ctypes.windll.user32
    u.PostMessageW(g.hwnd, 0x0100, 0x7a, 1 | (0x57 << 16)); g.step(5)
    u.PostMessageW(g.hwnd, 0x0101, 0x7a, 1 | (0x57 << 16) | (3 << 30)); g.step(1)

ORDER = ["C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C4_1", "C4_2", "C4_3", "C3_1", "C2_1", "C2_2", "C5_1", "C5_2"]

def main():
    stock = "--stock" in sys.argv
    lv = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
    if lv not in ORDER: sys.exit("--level: one of " + " ".join(ORDER))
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
        for k in ["arrowdown"] * (ORDER.index(lv) + 1) + ["enter", "enter"]: g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10); log()
        g.hold("forward", 2.0); g.advance(0.5)
        hook = 0 if stock or "--any-tick" in sys.argv else (2 if os.environ.get("C47_Q55_OLD_STAMP") == "1" else 1)
        if hook: g.plugin_call(ASI, "c47menu_ql_same_tick", (hook,))
        p0 = [round(v) for v in g.hero_pos()]
        f10(g); g.advance(1.0); one = log()
        alive_after_one = g.p.u32(g.hero() + 0x3024)
        f10(g); t0 = time.time(); t_push = None
        seen = []
        for _ in range(480):                         # the plugin times its presses on the wall clock (death screen ~20 s; a loaded PC / ship takes minutes)
            g.advance(0.25); time.sleep(0.25); seen += log()
            if t_push is None and any("Prescene push" in s and lv in s for s in seen): t_push = time.time() - t0
            if any("Prescene push" in s and lv in s for s in seen) and any(s.endswith(lv + "_Laptop") for s in seen[-2:]): break
        g.advance(2); seen += log()
        print("47 walked to %s; one F11: scenes %s, health %d" % (p0, one, alive_after_one))
        print("F11 F11: scenes %s" % seen)
        if t_push is not None: print("level reload (Prescene push) %.1f s after the second press" % t_push)
        ql_ok = True
        if not stock:
            try:
                q = g.plugin_call(ASI, "c47menu_ql_stats") & 0xffffffff
                print("QuitLevel: started %d, old 47 gone %d, fallbacks to the kill %d, gone after %d ms (same-tick hook %d)" % (q & 0xff, q >> 8 & 0xff, q >> 16 & 0xf, q >> 20, hook))
                ql_ok = (q & 0xff) >= 1 and (q >> 16 & 0xf) == 0
            except Exception as e: print("QuitLevel stats:", e); ql_ok = False
        restarted = any("Prescene push" in s and lv in s for s in seen) and any(s.endswith(lv + "_Laptop") for s in seen)
        print("game alive at the end: %s" % g.alive())
        ok = not one and alive_after_one > 0 and restarted and ql_ok
        print("one press harmless %s, mission restarted %s, QuitLevel route without the kill fallback %s" % (not one and alive_after_one > 0, restarted, ql_ok))
        if not ok and not stock:
            try: print("debug: plugin state %#x, restart %#x" % (g.plugin_call(ASI, "c47menu_state") & 0xffffffff, g.plugin_call(ASI, "c47menu_rs") & 0xffffffff))
            except Exception as e: print("debug:", e)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
