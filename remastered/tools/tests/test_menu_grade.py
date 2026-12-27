"""Automated headless test: no colour grade in any menu (owner, playtest 017: "the colour grade off in ALL menus, the
laptop too"; c47menu modern.rs tells c47gfx with c47gfx_post_menu, read back as c47gfx_post_count(13)).

C1_2 by the menu route, c47menu + c47gfx: the menu flag is 1 on the main menu, 1 on the briefing laptop, 0 once the
mission runs, 1 in the Esc pause menu, 0 again after Esc back into the mission.   exit 0 = pass
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("no_plugin", "c47menu")]   # modern.rs lvl_tick sends the flag with no ini switch: without c47menu nobody does (batch 7 notes)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "menu_grade_plugin")

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47gfx.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\n")
    asi, gfx = os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47gfx.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi, gfx])
    res = {}
    try:
        def flag():
            v = g.plugin_call(gfx, "c47gfx_post_count", (13,)); d = g.plugin_call(asi, "c47menu_menu_flag") if asi in g.plugin_handles else 0
            print("  c47gfx flag %d; c47menu sent %d, sends %d, checks %d" % (v, d & 1, d >> 8 & 0xff, d >> 16))
            return v
        def settled(want, secs=3.0):
            """c47menu checks the menu every 100 ms of REAL time and a lockstep advance runs much faster than that:
            step with real-time pauses until the flag is `want` or `secs` of wall clock passed (it failed ~1 in 2 on the 027 --known-fail list)."""
            end = time.time() + secs
            while True:
                v = flag()
                if v == want or time.time() > end: return v
                g.step(2); time.sleep(0.1)
        seen = {}
        G.boot(g); g.advance(1.5); seen["main menu"] = flag()
        g.menu_start_level("C1_2"); g.advance(1.5); seen["briefing laptop"] = flag()
        g.menu_click(503, 413); g.advance(10); seen["mission"] = flag()
        g.press("esc"); g.advance(2.0); seen["pause menu"] = settled(1)
        g.shot(os.path.join(OUT, "menu_grade_pause.png"))
        g.press("esc"); g.advance(2.0); seen["back in the mission"] = settled(0)
        print("menu flag (1 = no grade): %s" % seen)
        want = {"main menu": 1, "briefing laptop": 1, "mission": 0, "pause menu": 1, "back in the mission": 0}
        for k, v in want.items(): res[k] = seen[k] == v
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-22s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
