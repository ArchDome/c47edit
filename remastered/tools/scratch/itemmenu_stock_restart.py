"""Probe (saves): the item menu after the game's own death -> laptop -> restart, NO plugins (is the empty item menu
after a restart the engine's or c47menu's?). Screens: test-results/stockrs_*.png."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
import test_quick_items as Q
OUT = os.path.join(TOOLS, "test-results")
plug = [] if "--plugin" not in sys.argv else [tc.ASI]
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=plug)
def menu(tag):
    seen = []
    for _ in range(10):
        g.press("pagedown"); g.step(3)
        try: b = Q.bar_row(g)[1]
        except Exception as e: b = "ERR %s" % e
        if b not in seen: seen.append(b)
    Q.click(g); g.advance(0.5)
    print(tag, "item menu", seen); sys.stdout.flush()
try:
    al.to_level(g, al.ROW["C1_4"], True); tc.run(g, 3.0)
    menu("fresh")
    h0 = g.hero(); al.kill(g, h0); tc.run(g, 6.0); g.shot(os.path.join(OUT, "stockrs_dead.png"))
    for i, k in enumerate(["enter", "esc", "enter"]):
        g.press(k); tc.run(g, 6.0); g.shot(os.path.join(OUT, "stockrs_%d_%s.png" % (i, k)))
    tc.run(g, 15.0); g.shot(os.path.join(OUT, "stockrs_laptop.png"))
    g.press("esc"); tc.run(g, 12.0); g._hero = 0
    g.shot(os.path.join(OUT, "stockrs_after.png"))
    print("hero %08x -> %08x" % (h0, g.hero()))
    menu("after_restart")
finally:
    g.close()
