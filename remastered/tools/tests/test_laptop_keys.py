"""Automated headless test: laptop keys (feature laptop_keys, scripts\\c47menu.asi).

Real menu route to the C1_2 briefing laptop with c47menu loaded:
  1. Enter, Enter (Mission page, Target page), Backspace -> back on the Mission page (screen matches page 1, not 2; the cursor
     now rests on the back button it clicked, so page 1 differs by that cursor)
  2. Esc -> the laptop closes like the power button ("Pop Scene") and the mission runs with 47 in it
`--stock`: same without the plugin (expected to FAIL: Backspace does nothing, Esc pages back / does nothing).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # menu clicks: under the full parallel suite cursor moves get lost (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0"), ("no_plugin", "c47menu")]   # tests/mutate.py: lib.rs:377 (batch 6 notes)
from PIL import Image

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "laptop_keys")

def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        g.capture_log()
        g.menu_start_level("C1_2"); g.advance(3); g.take_log()
        if not stock: g.plugin_call(ASI, "c47menu_laptop_space", (3,))   # LaptopSpace off: this tests Esc = power on the briefing
        def shot(tag):
            p = os.path.join(OUT, "test_%s.png" % tag); g.shot(p)
            return np.asarray(Image.open(p).convert("L"), dtype=np.int16)
        g.press("enter"); g.advance(3); p1 = shot("page1")
        g.press("enter"); g.advance(3); p2 = shot("page2")
        g.press("backspace"); g.advance(3); back = shot("backspace")
        d1, d2 = float(np.abs(back - p1).mean()), float(np.abs(back - p2).mean())
        g.press("esc"); g.advance(6)
        popped = any("Pop Scene" in l for l in g.take_log())
        try: hero = [round(v) for v in g.hero_pos()]
        except Exception: hero = None
        print("backspace: diff to page 1 %.1f, to page 2 %.1f; esc: laptop closed %s, 47 at %s" % (d1, d2, popped, hero))
        ok = d1 < 2.5 and (d2 > d1 + 2.0 or (d2 > 3 * d1 and d2 > 1.0)) and popped and hero is not None and hero != [0, 0, 0] and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
