"""Automated headless test: in first person the eye stays in front of 47 while he walks and runs (feature first_person,
c47menu FirstPersonAnchor; 007 notes: "47's face clips in when sprinting forward and shooting").

The first-person eye was the game's follow camera moved forward, and that camera eases after 47: measured along the
view's heading (scratch/mv_fp_head.py) the eye was 27 cm ahead of 47's position standing but 24-40 cm BEHIND it
walking or running - inside or behind his head. Now it rides on 47's position (c47menu fp_anchor).
C1_2, gun drawn, first person (V twice); the eye (c47menu_fpview position) minus 47's position (hero +0x8e8) along the
view's levelled heading, every 2nd frame: standing, 2 s running (Shift+W), 1.5 s walking, 1.5 s running backwards.
Pass: always 20-35 cm ahead, and the eye's height while moving within 5 cm of the standing height.
`--stock`: without the plugin (expected to FAIL: no first person).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)               # giveall list: Silverballer (silenced)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)                       # F1 = first person (007)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        def sample():
            v = struct.unpack("<16f", g.p.read(va, 64)); f = g.hero_pos()
            L = math.hypot(v[0], v[2]) or 1.0
            return ((v[9] - f[0]) * v[0] / L + (v[11] - f[2]) * v[2] / L), v[10] - f[1]
        a0, y0 = sample(); res = {"standing": [(a0, y0)]}
        for tag, keys, secs in (("running", ("run", "forward"), 2.0), ("walking", ("forward",), 1.5),
                                ("running back", ("run", "back"), 1.5)):
            for k in keys: g.key_down(k)
            dt = struct.unpack("<d", g.p.read(g._vdt, 8))[0]
            res[tag] = []
            for _ in range(int(secs / dt / 2)):
                g.step(2); res[tag].append(sample())
            for k in keys: g.key_up(k)
            g.advance(0.7)
        ok = True
        for tag, s in res.items():
            ah = [a for a, _ in s]; dy = max(abs(y - y0) for _, y in s)
            good = min(ah) > 20 and max(ah) < 35 and dy < 5
            print("%-13s eye %.1f..%.1f cm ahead of 47 along the view, height within %.1f cm of standing: %s"
                  % (tag, min(ah), max(ah), dy, "ok" if good else "BAD"))
            ok = ok and good
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
