"""Scratch (007): screenshots of the two Options pages without c47gfx loaded (with it, the harness's frame capture
runs before c47menu's overlay, so test_options_pages' shots show the stock screen only). c47menu + c47hud.
Shots: tools/test-results/options_pages_shot_{post,mod}.png."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G

OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "options_pages_shot_plugins")
os.makedirs(PLUG, exist_ok=True)
for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\n")
asi = os.path.join(PLUG, "c47menu.asi")
g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                  plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
try:
    G.boot(g)
    g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*G.GRAPHICS); g.advance(1.5)
    g.shot(os.path.join(OUT, "options_pages_shot_graphics.png"))
    g.menu_click(100, 373); g.advance(0.8); g.shot(os.path.join(OUT, "options_pages_shot_post.png"))
    g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.2); g.press("esc"); g.advance(1.2)
    g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(207, 250); g.advance(1.5)
    g.shot(os.path.join(OUT, "options_pages_shot_keys.png"))
    g.menu_click(540, 96 + 26 + 19 * 11 + 9); g.advance(0.8); g.shot(os.path.join(OUT, "options_pages_shot_mod.png"))
finally:
    g.close()
