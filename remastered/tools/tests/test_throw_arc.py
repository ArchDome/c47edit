"""Automated headless test: a thrown item flies in an arc (feature `throw_any`, [Throw] Arc=1; c47menu throw_any.rs
fly_frame + the drop-epilogue hook; tasks/notes/bm-throw-log.md 2026-12-07 2nd window).

C1_2 test copy (test_throwing_knives' level), "invisible 1", giveall, muted, lockstep. One knife (quick key 1), the
throw line shifted 400 cm sideways (test export) so it misses the guard, G held 2 s (full charge, MaxCm 1500).
The knife's world position is sampled every frame for 2.5 s after the release (test_saves_items.world):
- one SetVelocity sent (dbg[40] +1), the drop hook installed and seen (dbg[47] = 1, dbg[46] +1);
- in flight: 3+ samples more than 150 cm from both 47 and the spot, 60 cm or more over the lower floor (stage 1
  made it appear AT the spot);
- it rests within 150 cm of the landing spot.
--stock: [Throw] Arc=0 -> expected FAIL (no SetVelocity, never in the air away from him).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from headless import u32
import numpy as np
from test_throwing_knives import build_level

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Throw", "Arc", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_arc_plugins")
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nTapMs=150\nChargeMs=2000\nMinCm=100\nMaxCm=1500\nAnim=1\nArc=%d\n" % (0 if stock else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=180)
        try:
            from test_saves_items import world
            def ta():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                return struct.unpack("<48I", g.p.read(base, 192)) if base else (0,) * 48
            in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
            fl = lambda b, i: struct.unpack("<f", struct.pack("<I", b[i]))[0]
            g.advance(2); g.press("esc"); g.advance(1)
            for _ in range(6):
                if in_hand(): break
                g.press("one"); g.advance(1.5)
            print("knife in hand: %#x" % in_hand())
            a = ta()
            g.plugin_call(asi, "c47menu_throw_test_lat", (400,))
            h = np.array(g.hero_pos())
            before = [p for m, p in world(g) if "knife" in m.lower()]
            g.hold("g", 2.0)
            track = []
            for _ in range(75):                         # 2.5 s, every frame
                g.step(1)
                ks = [p for m, p in world(g) if "knife" in m.lower()
                      and not any(float(np.linalg.norm(p - q)) < 5 for q in before)]
                if ks: track.append(ks[0])
            b = ta()
            spot = np.array([fl(b, 5), fl(b, 6), fl(b, 7)])
            dsp = float(np.linalg.norm((spot - h)[[0, 2]]))
            floor = min(h[1], spot[1])
            # between him and the spot (more than 150 cm from both) and 60 cm or more over the lower of the two floors
            far_high = [(round(float(np.linalg.norm((p - h)[[0, 2]]))), round(float(p[1] - floor))) for p in track
                        if float(np.linalg.norm((p - h)[[0, 2]])) > 150 and float(np.linalg.norm((p - spot)[[0, 2]])) > 150
                        and p[1] - floor >= 60]
            top = max((float(p[1] - h[1]) for p in track), default=-1e9)
            rest = float(np.linalg.norm((track[-1] - spot)[[0, 2]])) if track else 1e9
            print("throws +%d, SetVelocity +%d (flight %d ms, v %s), hook installed %d, drops seen +%d; %d samples, top %.0f cm"
                  " over his feet, in the air away from him at %s ...; rests %.0f cm from the spot %s"
                  % (b[1] - a[1], b[40] - a[40], b[41], [round(fl(b, i)) for i in (42, 43, 44)], b[47], b[46] - a[46],
                     len(track), top, far_high[:4], rest, np.round(spot).tolist()))
            res["one throw, one SetVelocity"] = b[1] - a[1] == 1 and b[40] - a[40] == 1 and b[47] == 1
            res["in flight: away from him and in the air"] = len(far_high) >= 3
            res["rests by the landing spot (150 cm)"] = rest < 150
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
