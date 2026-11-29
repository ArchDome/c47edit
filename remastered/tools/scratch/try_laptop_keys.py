"""Scratch: briefing laptop keys. python scratch/try_laptop_keys.py KEY[,KEY...] [--stock] [--level C1_2]
Presses the keys in order on the level's laptop (screenshot + scene log after each)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
keys = sys.argv[1].split(","); stock = "--stock" in sys.argv
level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
OUT = os.path.join(TOOLS, "test-results", "laptop_keys"); os.makedirs(OUT, exist_ok=True)
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [DLL])
try:
    g.capture_log()
    g.menu_start_level(level); g.take_log(); g.advance(3)
    for i, k in enumerate(keys):
        g.press(k); g.advance(3)
        scenes = [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l]
        g.shot(os.path.join(OUT, "%s%d_%s.png" % ("stock_" if stock else "", i + 1, k)))
        try: pos = [round(v) for v in g.hero_pos()]
        except Exception: pos = None
        print("%d %-9s -> %s  47 %s  alive %s" % (i + 1, k, scenes, pos, g.alive()))
finally:
    g.close()
