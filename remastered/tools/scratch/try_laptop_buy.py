"""Scratch: real shop route. Menu -> click C1_2 -> laptop; page through with Enter, screenshot each page; then
optional clicks given as x:y pairs; then the power button; screenshots -> test-results/buy_*.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_menu_click import TO_LEVEL_LIST, ROW_Y
OUT = os.path.join(TOOLS, "test-results")
pages = int(sys.argv[1]) if len(sys.argv) > 1 else 5
clicks = [tuple(int(v) for v in a.split(":")) for a in sys.argv[2:] if ":" in a]
g = headless.Game(None, lock=True, timeout=120)
n = 0
def shot():
    global n; g.shot(os.path.join(OUT, "buy_%02d.png" % n)); n += 1
try:
    g.capture_log()
    for s in TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s)
    g.menu_click(120, ROW_Y(2)); g.step(10); g.press("enter"); g.advance(10); shot()
    for _ in range(pages): g.press("enter"); g.advance(1.5); shot()
    for x, y in clicks: g.menu_click(x, y); g.advance(0.5); shot()
    if "--start" in sys.argv:
        g.press("enter"); g.advance(10); shot()
        g.press("pagedown"); g.step(4); g.advance(0.5); shot()
    for l in g.take_log()[-15:]: print(l[-100:])
finally:
    g.close()
print(n, "shots")
