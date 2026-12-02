"""Automated headless test: first-person look down / up keeps the eye in place (feature first_person, c47menu, key V).

Playtest 005: "looking far down the view suddenly jumps into 47's chest; the pistol much too close to the face".
The first-person eye sits FirstPersonForward (30 cm) ahead of the stock eye point; that offset was rotated with the
pitch, so looking down 50 deg sank the eye 26 cm, to his chest (114 cm above his feet), among his arms and gun.
C1_2, Silverballer drawn, first person; the mouse moves down past the limit, then up past it. Read from c47menu's
exported c47menu_fpview (view matrix + eye position) straight from memory. Pass: the view reaches -70 deg and +70 deg
(PitchMax 75, was 50), and the eye's height above 47's feet stays within 4 cm of the level view's all the way;
the eye is ~27 cm ahead of 47 looking level and ~15 cm at the lowest pitch (FirstPersonDownForward: his arms and body
come into view below; scratch/mv_fp_body.py).
`--stock`: without the plugin (expected to FAIL: no first person).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes

RUN_ALONE = True      # mouse pitch timing (as test_first_person_aim)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        for _ in range(3): g.press("pagedown"); g.step(3)               # giveall list: Silverballer
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        def view():
            v = struct.unpack("<16f", g.p.read(va, 64)); h = g.hero_pos()
            L = math.hypot(v[0], v[2]) or 1.0                          # (levelled heading; v row 0 is pitched)
            return math.degrees(math.asin(max(-1.0, min(1.0, v[1])))), v[10] - h[1], ((v[9] - h[0]) * v[0] + (v[11] - h[2]) * v[2]) / L
        p0, e0, a0 = view(); lo = hi = p0; worst = 0.0; a_lo = None
        for dy, n in ((30, 40), (-30, 80)):                             # down 1200 counts, then up 2400
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy + dy) << 16) | cx); g.step(2)
                p, e, a = view(); lo, hi = min(lo, p), max(hi, p); worst = max(worst, abs(e - e0))
                if p <= lo: a_lo = a
        print("level view: eye %.1f cm above 47's feet, %.1f cm ahead of him; pitch reached %+.1f .. %+.1f deg; eye height "
              "moved at most %.1f cm; at the lowest pitch %.1f cm ahead (FirstPersonDownForward 15: his body below)"
              % (e0, a0, lo, hi, worst, a_lo if a_lo is not None else float("nan")))
        ok = lo < -70 and hi > 70 and worst < 4.0 and 24 < a0 < 31 and a_lo is not None and 12 < a_lo < 19
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
