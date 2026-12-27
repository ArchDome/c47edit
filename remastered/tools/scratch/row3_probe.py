"""Which item the bar is on after PageDown x1..6 with giveall (test_recoil & co. take the 3rd)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(TOOLS, "re"), os.path.join(TOOLS, "tests")]
import headless, test_quick_items as Q
from test_fp_always_aim import plugin_dir
for lvl in sys.argv[1:]:
    g = headless.Game(lvl, lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[plugin_dir("row3", [])])
    try:
        g.advance(2); out = []
        for i in range(6): g.press("pagedown"); g.step(3); out.append(Q.bar_row(g)[1])
        print(lvl, out, flush=True)
    finally: g.close()
