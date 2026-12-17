import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import bar_row
import test_fp_slide as T
u32 = headless.u32
OUT = os.path.join(TOOLS, "test-results", "pistol_views"); os.makedirs(OUT, exist_ok=True)
ASI = os.environ.get("C47_ASI", T.ASI)
level = sys.argv[1]; tag = sys.argv[2]; items = sys.argv[3:] or [n[0] for n in T.PISTOLS if not n[0].startswith("GunSilver")]
g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2)
    for names in [n for n in T.PISTOLS if n[0] in items]:
        got = None; seen = []
        for _ in range(120):
            g.press("pagedown"); g.step(3)
            seen.append(bar_row(g)[1].strip())
            if seen[-1].lower() in [n.lower() for n in names]: got = names[0]; break
        if not got: print("not found", names, seen); continue
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5)
        g.press("f1"); g.advance(1.5); g.shot(os.path.join(OUT, "%s_%s_first.png" % (tag, got))); g.press("f1"); g.advance(1.0)
        g.press("h"); g.advance(1.2); g.shot(os.path.join(OUT, "%s_%s_shoulder.png" % (tag, got)))
        g.press("h"); g.advance(1.0)
        g.press("v"); g.advance(1.5); g.press("v"); g.advance(1.5)
        g.shot(os.path.join(OUT, "%s_%s_far.png" % (tag, got)))
        g.press("drop"); g.advance(2.0)
        g.shot(os.path.join(OUT, "%s_%s_dropped.png" % (tag, got)))
        g.press("v"); g.advance(1.5); g.press("v"); g.advance(1.0)
        print(got, "ok")
finally:
    g.close()
