"""Scratch: can 'Stun' (C5_1) be taken from the item menu? Plugin copy with slot 4 (key 7) = Stun only."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import held, settle, ASI
d = os.path.join(TOOLS, "test-results", "stun_plugin"); os.makedirs(d, exist_ok=True)
shutil.copy2(ASI, d)
with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nQuick4Key=55\nQuick4=Stun\n")
g = headless.Game("C5_Sanitarium/C5_1.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[os.path.join(d, "c47menu.asi")])
try:
    g.advance(2); g.press("esc"); g.advance(3)
    print("start", held(g))
    g.press("7"); settle(g, 2.5)
    print("after 7 (Stun):", held(g))
    g.shot(os.path.join(TOOLS, "test-results", "stun_check.png"))
finally:
    g.close()
