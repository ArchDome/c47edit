"""Automated headless test: the mouse pointer is visible over the Options "More settings" page (playtest 007: "mouse pointer not
visible when hovering"; c47menu options.rs gl_arrow - the page panel is drawn over the game's pointer).

Options > Mouse & Keyboard > More settings; the pointer is put on a blank spot of the panel (the page title strip, where no
row is) and the screenshot is checked around the tip: black edge pixels AND white pixels in a small box = a drawn pointer
(the panel itself is near white).
`--stock`: the main checkout's plugin (no arrow).   exit 0 = pass
"""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]    # no page (the arrow itself, options.rs gl_arrow, has no switch)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_pointer_plugins")
KEYS = (207, 250)
# the Item keys panel's last row, "More settings >": the same spot test_keys_page clicks (it was row 16 here; the
# panel has fewer rows now, so that click hit nothing - "mod page not open" in every run since)
MORE = (547, 96 + 26 + 19 * 11 + 9)
INIS = (("c47menu.ini", "[Menu]\nQuickTake=0\n[Controller]\nEnabled=1\n"), ("c47hud.ini", "[HUD]\nScale=auto\n"),
        ("c47gfx.ini", "[Post]\nBloom=0\n"), ("c47turn.ini", "[Turn]\nSteadyHead=1\n"))

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi", "c47gfx.asi", "c47turn.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    if stock: shutil.copy2(r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi", os.path.join(PLUG, "c47menu.asi"))
    for n, t in INIS:
        with open(os.path.join(PLUG, n), "w") as f: f.write(t)
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi] + [os.path.join(PLUG, n) for n in ("c47hud.asi", "c47gfx.asi", "c47turn.asi")])
    ok = False
    def opt(): return g.plugin_call(asi, "c47menu_options")
    def page(): return g.plugin_call(asi, "c47menu_page")
    def go(xy, want):
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*xy); g.advance(1.5)
            if opt() & 0xf == want: return True
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        return False
    try:
        G.boot(g)
        if not go(KEYS, 3): print("keys screen not up"); raise SystemExit(1)
        g.menu_click(*MORE); g.advance(0.8)
        if page() & 0xf != 2: print("mod page not open"); raise SystemExit(1)
        g.menu_click(330, 100); g.advance(0.8)
        img = g.shot(os.path.join(OUT, "options_pointer.png")).convert("L")
        a = np.asarray(img, dtype=int); s = a.shape[1] / 640.0
        x, y = int(330 * s), int(100 * s)
        box = a[y:y + int(22 * s), x:x + int(13 * s)]
        dark = int((box < 60).sum()); white = int((box > 235).sum())
        print("around the pointer tip: %d dark, %d white pixels (box %s)" % (dark, white, box.shape))
        ok = dark >= 25 and white >= 25 and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
