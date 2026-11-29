"""Scratch: c47menu regressions. Main menu (Esc through the intros), main-menu Options + Esc, mission Esc -> options,
F2 laptop in a mission + Esc. Prints scene logs per step."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
OUT = os.path.join(TOOLS, "test-results", "laptop_keys")
stock = "--stock" in sys.argv
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [DLL])
def log(tag):
    sc = [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l]
    g.shot(os.path.join(OUT, "%sreg_%s.png" % ("stock_" if stock else "", tag)))
    print("%-22s %s alive %s" % (tag, sc, g.alive()))
try:
    g.capture_log()
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    log("main menu")
    g.menu_click(497, 408); g.advance(2); log("options from menu")
    g.press("esc"); g.advance(2); log("esc in options")
    g.press("esc"); g.advance(2); log("esc in main menu")
    g.close(); g = None
finally:
    if g: g.close()
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [DLL])
try:
    g.capture_log()
    g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8); log("mission")
    g.press("esc"); g.advance(2); log("esc in mission")
    g.press("esc"); g.advance(2); log("esc in options")
    g.hold("forward", 1.0); g.advance(1)
    g.press("laptop"); g.advance(3); log("F2 laptop")
    g.press("backspace"); g.advance(2); log("backspace in laptop")
    g.press("esc"); g.advance(3); log("esc in laptop")
    try: print("47 at", [round(v) for v in g.hero_pos()])
    except Exception as e: print("no hero", e)
finally:
    g.close()
