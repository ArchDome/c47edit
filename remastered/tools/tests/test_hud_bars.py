"""Automated headless test: playtest 030 "the slow-mo and suspicion bars overlap: make BOTH bars vertical"
(c47menu slowmo.rs sm_draw, meter.rs sus_draw, hud_bar_slot).

C1_2 started the real way (test_checkpoint.to_mission), c47menu with Rating=1 RatingCircle=1, [SlowMo] Meter=1
Start=50, Suspicion=1 SuspicionMeter=1 (Normal). The suspicion meter is forced to 60 % (c47menu_sus_preview) so both
bars are up at once. Checks (window pixels from c47menu_hud_bar_rects):
  1. both bars drawn (meter frames, slow-mo frames rise),
  2. both vertical (height >= 4 x width), side by side (same bottom), in the bottom-left quarter,
  3. no overlap between: the suspicion bar, its warning triangle, the slow-mo bar, its label, the SA circle and the
     debug stats column (engine debug forced on; owner saw it run onto the SLOW-MO label at 640x480),
  4. golden picture (tools/re/golden.py) of the two bars (cropped to their rects, the gap between masked): the
     bars' look as blessed - checks 2-3 read the plugin's own rects, so a drawing change that
     leaves the rects alone (bars drawn horizontal, wrong place, missing frame) only shows here. Bless once per
     machine: this test with --bless.
Screenshot: test-results/hud_bars.png.  `--stock`: no plugin -> FAIL.  exit 0 = pass
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import golden

MUTATE = [("ini", "c47menu", "SlowMo", "Meter", "0"), ("ini", "c47menu", "Menu", "SuspicionMeter", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "hud_bars_plugin")
NAMES = ["suspicion bar", "warning triangle", "slow-mo bar", "FOCUS label", "SA circle", "debug stats column"]

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingCircle=1\nSuspicion=1\nSuspicionMeter=1\nDifficulty=1\nDifficultyFromProfile=0\n",
            "[SlowMo]": "Meter=1\nStart=50\nRegenEasy=0\nRegenNormal=0\n"}   # no passive refill (12-23): the golden bar stays at 50 %
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

def main():
    stock = "--stock" in sys.argv
    asi = make_plugin()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda name, *a: -1) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    res = {}
    try:
        if stock: raise SystemExit("stock run: no plugin - FAIL")
        tc.to_mission(g); tc.run(g, 3.0)
        tc.wait_limo(g)
        tc.run(g, 3.0)
        call("c47menu_sus_preview", 1)
        res["debug var forced on"] = call("c47menu_rt_debug", 1) == 1      # the debug stats column (rt_mini) draws too
        met = lambda: struct.unpack("<i", struct.pack("<I", call("c47menu_slowmo_test", 0, 6) & 0xffffffff))[0]
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        meter = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_meter\0")))
        m0, s0 = struct.unpack("<i", g.p.read(meter, 4))[0], met()
        tc.run(g, 1.0)
        m1, s1 = struct.unpack("<i", g.p.read(meter, 4))[0], met()
        img = g.shot(os.path.join(OUT, "hud_bars.png"))
        buf = g.remote.alloc(bytes(80)); call("c47menu_hud_bar_rects", buf)
        r = [list(struct.unpack("<4f", g.p.read(buf + 16 * i, 16))) for i in range(5)]
        cw, ch = img.size                                                   # the client area as captured
        c = (ch / 14.0, ch - ch / 14.0, ch / 48.0)                         # rating.rs rt_circle (y down here)
        r.insert(4, [c[0] - c[2], c[1] - c[2], c[0] + c[2], c[1] + c[2]])   # NAMES order: ..., SA circle, stats column
        print("window %dx%d; meter frames %d -> %d, slow-mo frames %d -> %d" % (cw, ch, m0, m1, s0, s1))
        for n, b in zip(NAMES, r): print("  %-18s (%.0f, %.0f)-(%.0f, %.0f)" % ((n,) + tuple(b)))
        res["both bars drawn"] = m1 > m0 and s1 > s0
        sus, smo = r[0], r[2]
        vert = lambda b: (b[3] - b[1]) >= 4 * (b[2] - b[0]) > 0
        res["both vertical"] = vert(sus) and vert(smo)
        res["side by side, same bottom"] = abs(sus[3] - smo[3]) < 2 and sus[2] <= smo[0]
        res["bottom-left quarter"] = all(b[0] >= 0 and b[2] < cw / 2 and b[1] > ch / 2 and b[3] <= ch for b in r[:5])
        bad = [(NAMES[i], NAMES[j]) for i in range(6) for j in range(i + 1, 6) if overlap(r[i], r[j])]
        print("overlaps: %r" % bad)
        res["nothing overlaps"] = not bad
        # golden of the two bars as drawn (tile 8 px, cropped to the bars' span from the plugin's rects; the street
        # showing through the gap between them masked). Not the whole corner: the menu route has wall-clock waits, so
        # the camera sits a few px differently run to run - 40-50 % of a bottom-left-quarter golden changed on an
        # unchanged build (2026-12-21), while the bars' own pixels differ by at most 6 of 255
        bx0, by0, bx1, by1 = min(sus[0], smo[0]), min(sus[1], smo[1]), max(sus[2], smo[2]), max(sus[3], smo[3])
        res["bars look like their golden"] = bool(golden.check(
            "hud_bars", "bars", img, region=(bx0 / cw, by0 / ch, bx1 / cw, by1 / ch), tile=8,
            masks=[(sus[2] / cw, 0.0, smo[0] / cw, 1.0)] if smo[0] > sus[2] else []))
    except SystemExit as e:
        print(e)
    finally:
        g.close()
    for k_, v in res.items(): print("%-30s %s" % (k_, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
