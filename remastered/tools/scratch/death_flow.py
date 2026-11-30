"""Scratch: save-system spike - the game's own restart path. Real route: menu -> level list -> C1_2 -> laptop ->
start (Esc = power with LaptopKeys); in the mission kill 47 (Die native on the hero); then record the scenes pushed /
popped and screenshots for ~15 s, press Enter / Esc to see what the after-death screen offers."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
shots = []
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); print("scenes:", [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l])
    g.press("esc"); g.advance(10)                                      # laptop power = start the mission
    print("scenes:", [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l])
    shots.append(g.shot())
    h = g.hero(); print("hero", hex(h) if h else None)
    import struct
    g.p.write(h + 0x3024, struct.pack("<i", 0)); g.p.write(h + 0x3028, struct.pack("<i", 0))   # health / armour 0
    for i in range(6):
        g.advance(2.5); shots.append(g.shot())
        print("t+%.1f" % (2.5 * (i + 1)), [l.split(")", 1)[-1].strip()[-90:] for l in g.take_log() if "Scene" in l or "State" in l][-6:])
    g.press("enter"); g.advance(3); shots.append(g.shot())
    print("after Enter", [l.split(")", 1)[-1].strip()[-90:] for l in g.take_log() if "Scene" in l][-6:])
finally:
    g.close()
W = 320
s = Image.new("RGB", (W * 4, 240 * ((len(shots) + 3) // 4)))
for i, im in enumerate(shots): s.paste(im.resize((W, 240)), (W * (i % 4), 240 * (i // 4)))
s.save(os.path.join(TOOLS, "test-results", "death_flow.png"))
