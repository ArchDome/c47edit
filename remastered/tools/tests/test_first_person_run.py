"""Automated headless test: in first person the eye stays in front of 47 while he walks and runs (feature first_person,
c47menu FirstPersonAnchor; 007 notes: "47's face clips in when sprinting forward and shooting").

The first-person eye was the game's follow camera moved forward, and that camera eases after 47: measured along the
view's heading (scratch/mv_fp_head.py) the eye was 27 cm ahead of 47's position standing but 24-40 cm BEHIND it
walking or running - inside or behind his head. Now it rides on 47's position (c47menu fp_anchor).
C1_2, gun drawn, first person (V twice); the eye (c47menu_fpview position) minus 47's position (hero +0x8e8) along the
view's levelled heading, every 2nd frame: standing, 2 s running (Shift+W), 1.5 s walking, 1.5 s running backwards.
Pass: always MIN_AHEAD-60 cm ahead (20-35 before FirstPersonSmooth's lag, 2026-12-02; 14-45 with the 22 ms filter; since
fp-walk 2026-12-05 the smoothed eye moves at his average speed while his logic position surges with every step), and the eye's
height while moving within 5 cm of the standing height. Runs the code defaults (FirstPersonAnchor=1, Smooth=2: no ini); the
shipped ini is 006's camera (Anchor=0), which trails him as it did in 006.
`--stock`: without the plugin (expected to FAIL: no first person).   exit 0 = pass
"""
import math, os, struct, sys
MIN_AHEAD = 5.0         # cm: the eye in front of his position (his head is at it)
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import to_row
from headless import u32, wintypes, ctypes

MUTATE = [("ini", "c47menu", "Menu", "FirstPersonAnchor", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)                       # F1 = first person (007)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        h47 = g.hero()
        def sample():
            v = struct.unpack("<16f", g.p.read(va, 64)); f = g.hero_pos()
            gp = struct.unpack("<3f", g.p.read(g.p.u32(h47 + 0x44) + 8, 12))   # 47's geometry point (unused: informational)
            L = math.hypot(v[0], v[2]) or 1.0
            along = lambda x, z: (x * v[0] + z * v[2]) / L
            return along(v[9] - f[0], v[11] - f[2]), v[10] - f[1], along(gp[0] - f[0], gp[2] - f[2])
        a0, y0, _ = sample(); res = {"standing": [sample()]}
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
            # 47's logic position surges with each step's root motion (+-10 cm walking, +-30 running) while the smoothed eye
            # (FirstPersonSmooth=2) moves at his average speed, so the eye-minus-position range is wider than before; it must
            # stay in front of him (not in his head) - the bound is MIN_AHEAD, not the old 14
            # from a third of each phase on: while he speeds up the smooth point eases in after him (as the stock camera does)
            s = s[len(s) // 3:] if len(s) > 6 else s
            ah = [a for a, _, _ in s]; dy = max(abs(y - y0) for _, y, _ in s)
            good = min(ah) > MIN_AHEAD and max(ah) < 60 and dy < 5
            print("%-13s eye %.1f..%.1f cm ahead of 47 along the view, height within %.1f cm of standing: %s"
                  % (tag, min(ah), max(ah), dy, "ok" if good else "BAD"))
            ok = ok and good
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
