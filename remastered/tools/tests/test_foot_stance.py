"""Test: 47's feet on stairs and kerbs (owner playtest 020, F12 001-008: "feet bias toward staying together, one leg
angled unnaturally to stay next to the other"; c47turn.ini [Move] FootStance=1 - off by default
until this passes; --debug also sets FootStanceDebug=1: per-frame floors in c47turn_feet[13..18]).
C1_4, lockstep 30 fps, muted, c47turn + c47menu (built-in defaults). From the owner's spots 002 (kerb) and 005 (stairs)
47 walks W for n frames (4..38, every 2; stairs also 25 deg left / right) and stops; 1.5 s later the stance is read (tools/re/foot_probe.py helpers):
  BAD = the toes are more than 5 cm apart in height while the feet are less than 15 cm apart along him (one foot lifted
  onto the step right beside the other - the owner's pose).
Pass: no BAD stop, no toe moving more than 0.3 cm over 10 frames once he stands (the held feet don't shake), and at least one stop where the plugin changed the stance (c47turn_feet[1] > 0) or both feet ended
on one level. Prints every stop; leg bones of every stop with a gap or a change go to
tools/test-results/foot_stance/<tag>_legs.json (side views: tools/re/draw_legs.py); --shots also saves tools/test-results/foot_stance/<tag>_<spot>_<n>.png at stops with a gap.
`--stock`: FootStance=0 (expected FAIL: BAD stops on the stairs, e.g. spot 005 n 19 and spot 003 n 37).   exit 0 = pass
"""
import json, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, foot_probe as fp
from pe_util import Bin

RUN_ALONE = False
MUTATE = [("ini", "c47turn", "Move", "FootStance", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "foot_stance")
RUNS = [(2, -90), (2, 90), (5, 0), (5, 25), (5, -25), (3, 0), (3, 30)]

def main():
    stock = "--stock" in sys.argv; shots = "--shots" in sys.argv; tag = "stock" if stock else "mod"
    os.makedirs(OUT, exist_ok=True)
    d = os.path.join(headless.RUNS, "feet_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Move]\nFootStance=%d\nFootStanceDebug=%d\n" % (0 if stock else 1, "--debug" in sys.argv))
    pl = [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], timeout=120, plugins=pl)
    bad, level, rows, legs, shaky = [], 0, 0, [], []
    try:
        g.advance(2); h = g.hero()
        cb = Bin(pl[0]); cbase = g.p.modules()["c47turn.asi"] - cb.base
        feet = lambda: struct.unpack("<21I", g.p.read(cbase + cb.exports["c47turn_feet"], 84))
        print("hooked: %d" % feet()[6])
        only = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None
        for k, dyaw in RUNS:
            if only is not None and k != only: continue
            pos, yaw = fp.SPOTS[k]
            for n in range(4, 40, 2):
                fp.place(g, h, pos, yaw + dyaw); g.advance(1.0)
                c0 = feet()[1]
                g.key_down("forward"); g.step(n); g.key_up("forward"); g.advance(1.5)
                b, lk, f, p, y, st = fp.read(g, h)
                jit = 0.0                                     # held feet must not shake: 10 more frames
                for _ in range(10):
                    g.step(1); b2 = fp.read(g, h)[0]
                    jit = max(jit, max(abs(b2[t][i] - b[t][i]) for t in ("LToe", "RToe") for i in range(3)))
                if jit > 0.3: shaky.append((k, dyaw, n, round(jit, 2)))
                dl = [b["LFoot"][i] - b["RFoot"][i] for i in range(3)]
                gap = abs(b["LToe"][1] - b["RToe"][1]); along = abs(dl[2])
                changed = feet()[1] - c0
                is_bad = gap > 5 and along < 15
                if is_bad: bad.append((k, dyaw, n))
                if changed and gap <= 5: level += 1
                rows += 1
                fe = feet(); fl = lambda i: struct.unpack("<f", struct.pack("<I", fe[i]))[0]
                why = ("  (floors L %.1f R %.1f, moved L %+.0f R %+.0f cm, cost %.0f, engine pulled a held foot %.1f cm; now floors L %.1f R %.1f, links y L %.1f R %.1f; unplanted %d off-balance %d held frames %d, held foot up %.1f out %.1f)" % (
                    fl(7), fl(8), fl(3), fl(4), fl(10), fl(11), fl(13), fl(14), fl(15), fl(16), fe[17], fe[18], fe[12], fl(19), fl(20))
                       if changed or is_bad else "")
                print("spot %03d %+4d, W %2d: toe gap %5.1f cm, feet along %5.1f / across %5.1f cm, stance changed %d%s%s" % (
                    k, dyaw, n, gap, along, abs(dl[0]), changed, "  BAD" if is_bad else "", why))
                if gap > 5 or changed: legs.append({"stop": "%03d %+d %d" % (k, dyaw, n), "bones": b, "gap": gap, "changed": changed})
                if shots and (gap > 5 or changed): g.shot(os.path.join(OUT, "%s_%03d_%+d_%02d.png" % (tag, k, dyaw, n)))
        fe = feet()
        print("stops judged %d, stances changed %d, step frames %d" % (fe[0], fe[1], fe[5]))
    finally:
        g.close()
    json.dump(legs, open(os.path.join(OUT, "%s_legs.json" % tag), "w"), indent=1)   # model-space leg bones (draw_legs.py)
    print("shaky stops (a toe moved > 0.3 cm in 10 frames standing): %s" % (shaky or "none"))
    ok = rows > 0 and not bad and not shaky and fe[6] == 1 and fe[1] > 0 and not stock
    print("BAD stops: %s" % (bad or "none"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
