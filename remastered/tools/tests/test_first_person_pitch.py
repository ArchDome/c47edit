"""Automated headless test: first-person look down / up keeps the eye in place and stops at the look limits (feature
first_person, c47menu first_person.rs pitch_tick, key F1).

Playtest 005: "looking far down the view suddenly jumps into 47's chest; the pistol much too close to the face".
The first-person eye sits FirstPersonForward (30 cm) ahead of the stock eye point; that offset was rotated with the
pitch, so looking down 50 deg sank the eye 26 cm, to his chest (114 cm above his feet), among his arms and gun.
Playtests 015 + 016: at the old +-75 deg limit looking up showed "47's own face and chin" (his head from inside while the
eye trails him) and looking straight down then turning skewed the view (FieldOfView 120); on a ladder looking down put the
head through the ladder and the wall. Limits since then: PitchMaxUp=60, PitchMaxDown=60, PitchMaxLadderDown=25.
C1_2, Silverballer drawn, first person; the mouse moves down past the limit, then up past it. Read from c47menu's
exported c47menu_fpview (view matrix + eye position) straight from memory. Pass: the view reaches -58 and +58 deg and
never goes past 60.5 either way, and the eye's height above 47's feet stays within 4 cm of the level view's all the way;
the eye is ~27 cm ahead of 47 looking level and ~15 cm at the lowest pitch (FirstPersonDownForward: his arms and body
come into view below; scratch/mv_fp_body.py).
Ladder: state bit 0x400 ("Climbing Ladder", set by the test every frame as in test_fp_third_person) while looking fully
down: the view eases up to -25 deg (150 deg/s of game time: at least 2 samples on the way up, no step over 12 deg per 2 frames) and moving the mouse further down never passes
-25.5; the bit cleared, the view can look down to -58 again.
`--stock`: without the plugin (expected to FAIL: no first person).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import to_row
from headless import u32, wintypes, ctypes

MUTATE = [("feature_off", "first_person"), ("ini", "c47menu", "Menu", "PitchMaxUp", "75")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True      # mouse pitch timing (as test_first_person_aim)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
UP, DOWN, LADDER = 60.0, 60.0, 25.0

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        c = (cy << 16) | cx
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        b = Bin(ASI); base = g.p.modules()["c47menu.asi"] - b.base; va = base + b.exports["c47menu_fpview"]
        lim = (lambda: struct.unpack("<2f", g.p.read(base + b.exports["c47menu_pitch_lim"], 8))) if "c47menu_pitch_lim" in b.exports else (lambda: (float("nan"),) * 2)
        def view():
            v = struct.unpack("<16f", g.p.read(va, 64)); h = g.hero_pos()
            L = math.hypot(v[0], v[2]) or 1.0                          # (levelled heading; v row 0 is pitched)
            return math.degrees(math.asin(max(-1.0, min(1.0, v[1])))), v[10] - h[1], ((v[9] - h[0]) * v[0] + (v[11] - h[2]) * v[2]) / L
        def mouse(dy, n, each=None):
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy + dy) << 16) | cx)
                if each: each()
                g.step(2)
        p0, e0, a0 = view(); lo = hi = p0; worst = 0.0; a_lo = None
        for dy, n in ((30, 40), (-30, 80)):                             # down 1200 counts, then up 2400
            for _ in range(n):
                mouse(dy, 1)
                p, e, a = view(); lo, hi = min(lo, p), max(hi, p); worst = max(worst, abs(e - e0))
                if p <= lo: a_lo = a
        print("level view: eye %.1f cm above 47's feet, %.1f cm ahead of him; pitch reached %+.1f .. %+.1f deg (limits %s); eye "
              "height moved at most %.1f cm; at the lowest pitch %.1f cm ahead (FirstPersonDownForward 15: his body below)"
              % (e0, a0, lo, hi, "/".join("%.0f" % x for x in lim()), worst, a_lo if a_lo is not None else float("nan")))
        ok = -DOWN - 0.5 < lo < -DOWN + 2 and UP - 2 < hi < UP + 0.5 and worst < 4.0 and 24 < a0 < 31 and a_lo is not None and 12 < a_lo < 19
        # ladder: look fully down first, then 47 "climbs" (bit 0x400 every frame, as the engine sets it while he climbs)
        h = g.hero(); st = lambda: g.p.u32(h + 0x3034)
        setbit = lambda: g.p.write(h + 0x3034, struct.pack("<I", st() | 0x400))
        # (with the bit set by hand the engine stops taking the vertical mouse - sysinterface +0xa99 holds - and after the bit
        # is cleared the stock camera stays in its ladder state: the view no longer moves, though the mouse counts again.
        # A real ladder's exit resets that; so after the clear only the limit export is judged)
        fpn = lambda: struct.unpack("<f", g.p.read(va + 48, 4))[0]   # c47menu_fpview frame counter
        mouse(30, 90); pd = view()[0]
        seq = []
        for _ in range(60):                                             # 4 s at 30 fps lockstep
            setbit(); g.step(2); seq.append(view()[0])
        mouse(30, 40, setbit)
        settled = view()[0]; llim = lim()[1]
        jump = max(abs(seq[i] - seq[i - 1]) for i in range(1, len(seq)))
        between = sum(1 for p in seq if -DOWN + 2 < p < -LADDER - 2)     # samples on the way up: eased, not snapped
        # (ease 150 deg/s of game time: 10 deg per 2-frame sample, 15 when a sample spans a 3rd frame (2026-12-12);
        # a snap would be one 35 deg step)
        g.p.write(h + 0x3034, struct.pack("<I", st() & ~0x400)); n0 = fpn(); g.advance(1.0)
        print("ladder: looking down %+.1f deg, bit set -> view %+.1f deg after the ease (largest step %.1f deg, %d samples on "
              "the way), mouse further down -> %+.1f deg (down limit %.1f); bit cleared -> down limit %.1f (views set in 1 s: %d)"
              % (pd, seq[-1], jump, between, settled, llim, lim()[1], fpn() - n0))
        ok = ok and pd < -DOWN + 2 and -LADDER - 0.5 < settled < -LADDER + 2 and jump < 20.0 and between >= 2 \
             and abs(llim - LADDER) < 0.1 and abs(lim()[1] - DOWN) < 0.1
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
