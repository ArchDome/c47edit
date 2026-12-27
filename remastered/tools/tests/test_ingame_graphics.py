"""Automated headless test: Options > Graphics during a mission (feature ingame_graphics, scripts\\c47menu.asi).

Real menu route into C1_2 with c47menu loaded, 47 walks a bit, then Esc (options) -> Graphics -> drag Shadows to
the left -> Ok -> Esc:
  - the game's ini now says ShadowDetail 0 (was 2), every other line unchanged
  - the mission is still running: 47 is where he stood, game time moved on
`--stock`: without the plugin (expected to FAIL: Graphics is greyed out, nothing changes).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # menu clicks: under the full parallel suite cursor moves get lost (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "InGameGraphics", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py: lib.rs:373 (batch 6 notes)

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
GRAPHICS, SHADOWS_KNOB, SHADOWS_MIN, OK = (165, 213), (229, 226), (31, 226), (567, 387)   # 640x480 screenshot px

def main():
    stock = "--stock" in sys.argv
    # Ok on the Graphics page makes the game rewrite the test install's Hitman.cfg too; keep its exact bytes and put
    # them back after the game closes (run_all's guard reported "LEAK: Hitman.cfg changed" in the 12-22 nightly; the
    # same fix as test_options_menus, 1ec0ef5): later tests must not inherit this run's settings.
    cfg = os.path.join(headless.GAME, "Hitman.cfg")
    cfg0 = open(cfg, "rb").read() if os.path.exists(cfg) else None
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        before = open(g.ini, encoding="latin-1").read().splitlines()
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
        g.hold("forward", 1.5); g.advance(0.5)
        pos0, t0 = [round(v) for v in g.hero_pos()], g.time()
        out = os.path.join(TOOLS, "test-results", "ingame_graphics"); os.makedirs(out, exist_ok=True)
        tag = "stock_" if stock else ""
        g.press("esc"); g.advance(1.5); g.shot(os.path.join(out, tag + "1_options.png"))
        g.menu_click(*GRAPHICS); g.advance(1.5); g.shot(os.path.join(out, tag + "2_graphics.png"))
        g.menu_drag(*SHADOWS_KNOB, *SHADOWS_MIN); g.advance(0.5); g.shot(os.path.join(out, tag + "3_shadows.png"))
        g.menu_click(*OK); g.advance(2)
        g.press("esc"); g.advance(2)
        after = open(g.ini, encoding="latin-1").read().splitlines()
        pos1, t1 = [round(v) for v in g.hero_pos()], g.time()
        changed = [(a, b) for a, b in zip(before, after) if a != b] + [("", x) for x in after[len(before):]]
        print("ini changes:", changed)
        print("47 %s -> %s, game time %.1f -> %.1f, alive %s" % (pos0, pos1, t0, t1, g.alive()))
        ok = (changed == [("ShadowDetail 2", "ShadowDetail 0")] and pos0 == pos1 and pos0 != [0, 0, 0]
              and t1 > t0 and g.alive())
    finally:
        g.close()
        if cfg0 is not None and open(cfg, "rb").read() != cfg0:
            open(cfg, "wb").write(cfg0); print("Hitman.cfg put back as it was before the test")
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
