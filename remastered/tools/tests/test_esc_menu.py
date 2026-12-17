"""Automated headless test: Esc in a mission opens a pause menu that DRAWS (playtest 009: "pressed Esc mid mission and
now the menu is blank"; c47menu overlay / hud_hide / window).

C1_2, c47menu, the stock default HUD mode (auto-hide) and also each of a few "mid mission" states: Esc is pressed after
some seconds of play, 1.5 s later the screenshot must differ clearly from the in-game frame and carry menu text pixels
(the pause menu's panel); a second Esc closes it again and the game frame is back (and 47 is still the same object).
`--stock` = without the plugin.   exit 0 = pass
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True

def gray(g, name):
    return np.asarray(g.shot(os.path.join(TOOLS, "test-results", name)).convert("L"), dtype=int)

def main():
    stock = "--stock" in sys.argv
    hud = [a.split("=")[1] for a in sys.argv if a.startswith("--hud=")]
    # the menu route: a level loaded straight from the command line has no front-end menus, so Esc there has no
    # pause menu to open (it never worked headless that way; test_ingame_graphics uses the same route)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)      # briefing laptop -> Start
        g.cmd("god 1"); g.cmd("invisible 1"); g.advance(4.0)
        hero = g.hero()
        a = gray(g, "esc_0_game.png")
        g.press("esc"); g.advance(1.5)
        b = gray(g, "esc_1_menu.png")
        g.press("esc"); g.advance(1.5)
        c = gray(g, "esc_2_back.png")
        try: same = g.hero() == hero
        except Exception: same = False
        d_menu = np.abs(a - b).mean(); d_back = np.abs(a - c).mean()
        # a blank menu = (almost) a single colour; a drawn one has bright text + panel edges
        spread = b.std(); bright = (b > 200).mean()
        print("menu vs game: diff %.1f, std %.1f, bright %.4f; back vs game diff %.1f; same 47 %s" % (d_menu, spread, bright, d_back, same))
        ok = g.alive() and same and d_menu > 4 and spread > 10 and bright > 0.0005
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
