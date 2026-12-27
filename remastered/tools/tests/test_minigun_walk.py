"""Automated headless test (owner 12-23, before playtest 042: "we've broken the minigun walk cycle with our new walking
animations. It's important when we're carrying the minigun that we have to move slowly, although it would be nice to
have a walking diagonal minigun animation as well"): c47turn [Move] HeavyWalk / HeavyDiagonal.

Stock C47 (--stock, measured 2026-12-23) has no minigun walk clip for 47: with RifleMiniGun in hand the engine plays
the normal walk slots at ~0.7 (STOCK_CMS: Walk_Forward 108 cm/s against 155 unarmed, the back-pedal 123, Walk_Left 83,
Walk_Right 76; the diagonals play Walk_Forward sliding sideways; the run key does not run). Main before the fix kept
the speeds but put the 8-direction walk's clips in the slots (RR_Walk_Backward, RR_Walk_Right_Shift at StrafeRightPace
91 cm/s, the RR diagonals), so the heavy walk looked like the normal one.

C2_2 (the minigun's level) ported like the playtest builds (anm_crouch_port: Contracts' RR_* clips), the worktree's
c47turn + c47menu with the shipped inis, god + invisible, 47 on an open bit of quay (SPOT), RifleMinigun given and
taken in hand (hero vfunc 0x5c8, the item menu's pick). Phases W, A, D, S, W+A, W+D, S+A, S+D (3 s after 0.8 s of
lead-in, 47 put back first), run-key phases (printed), then one unarmed W. Per phase: the clip in 47's main slot
(+0x945), ground speed (net distance / GAME time), planted-toe slide (printed).
Verdict (minigun in hand): W / A / D / S play C47's own clip (STRAIGHT_CLIP) >= 80 % of the frames at <= the stock
speed + 5 %; the diagonals at <= the stock speed + 5 % with their hips-into-the-step clip (RR_Walk_Fwd45 / Back45,
HeavyDiagonal=1; --stock: any clip); c47turn saw the minigun in hand (export c47turn_heavy); unarmed W >= 140 cm/s.
`--stock` = no plugins (the reference: PASS apart from the diagonal clip). MUTATE [Move] HeavyWalk=0 (the 041
behaviour) = FAIL (S / D clips, D speed).
python tools/tests/test_minigun_walk.py [--stock] [--all] [--out DIR]       exit 0 = pass   (--all: every direction unarmed too)
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import arg, plugin_set

RUN_ALONE = False
STOCK = "--stock" in sys.argv
MUTATE = [("ini", "c47turn", "Move", "HeavyWalk", "0")]
PHASES = [("W", ("forward",)), ("A", ("left",)), ("D", ("right",)), ("WA", ("forward", "left")),
          ("WD", ("forward", "right")), ("S", ("back",)), ("SA", ("back", "left")), ("SD", ("back", "right"))]
# run key held (Shift): printed only (stock C47 runs with the minigun too)
RUNS = [("RW", ("run", "forward")), ("RS", ("run", "back")), ("RA", ("run", "left")), ("RWA", ("run", "forward", "left"))]
TOES = (24, 28)         # LToe, RToe in the pose array (12 floats a bone; +1 = y)
# stock speeds with the minigun in hand (--stock 2026-12-23, C2_2 SPOT; 3 runs of the probe gave the same to 0.1)
STOCK_CMS = {"W": 108.2, "A": 83.2, "D": 75.7, "S": 122.8, "WA": 108.2, "WD": 108.2, "SA": 122.8, "SD": 122.8}
SPEED_TOL = 1.05
STRAIGHT_CLIP = {"W": "Walk_Forward", "A": "Walk_Left", "D": "Walk_Right", "S": "Run_Backward"}
DIAG_CLIP = {"WA": "RR_Walk_Fwd45_Left", "WD": "RR_Walk_Fwd45_Right", "SA": "RR_Walk_Back45_Left", "SD": "RR_Walk_Back45_Right"}
MIN_SHARE = 0.8         # share of the phase's frames on the wanted clip
MIN_UNARMED = 140.0     # unarmed walk forward (155 in stock and mod)
# open quay (C2_2 starts on a pier below the quay: most walks there end in the water). Probed 2026-12-23
# (scratch mg_spots): an unarmed 3 s walk from here goes 464-468 cm every way round on flat ground (y 814)
SPOT = (22609.0, 800.0, 4972.0)
SLOTS = {"walkF": 0x1cd1, "walkB": 0x1d75, "walkL": 0x1e19, "walkR": 0x1ebd}

def cstr(g, a):
    try:
        b = g.p.read(a, 48); return b.split(b"\0")[0].decode("latin-1")
    except Exception:
        return "?"

def ported_c22():
    import subprocess
    src = os.path.join(headless.GAME, "C2_RotterdamHarbor", "C2_2.zip")
    def build(p):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(p): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    path, rel = headless.cached_level("C2_RotterdamHarbor", build, key=("crouch_c22", 1),
        depends=[src, os.path.join(TOOLS, "anm_crouch_port.py"), os.path.join(TOOLS, "anm_sidestep.py"), os.path.join(TOOLS, "anm_mirror.py")])
    return rel.replace("\\", "/")

def main():
    stock = STOCK
    out = arg("--out", os.path.join(TOOLS, "test-results", "minigun_walk_" + ("stock" if stock else "mod")))
    os.makedirs(out, exist_ok=True)
    import test_checkpoint as tc, test_quick_items as Q
    res = {}; g = None; tmp = None; slots_seen = {}; seen_heavy = [None]
    try:
        plugins, tmp = ([], None) if stock else plugin_set(None)
        level = ported_c22()
        g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
        g.advance(2); g.press("esc"); g.advance(1)
        if not stock:
            g.press("v"); g.advance(1.5); g.press("v"); g.advance(2.0)          # c47menu far camera
        h = g.hero()
        def held():
            try: return Q.in_hand(g, h)
            except OSError: return "-"
        def take_minigun():
            """hero vfunc 0x5c8(item ref): what the item menu's pick ends in (c47menu checkpoint.rs HERO_USE_ITEM). In C2_2
            hero+0x4c holds a level object (+0x70 = 0, as C5_1's OutLine: checkpoint.rs held_wrapper), so the hand is
            judged by the HUD-free way: the walk clip check below, plus a screenshot."""
            for w, m, _a in tc.inventory(g):
                if "minigun" in m.lower():
                    g.remote.call(g.p.u32(g.p.u32(h) + 0x5c8), (g.p.u32(w - 4),), this=h); tc.run(g, 3.0)
                    g.shot(os.path.join(out, "in_hand.png")); return True
            return False
        tc.give(g, "RifleMinigun"); tc.run(g, 0.5)
        print("inventory:", sorted(set(m for w, m, a in tc.inventory(g))))
        if not take_minigun(): raise RuntimeError("minigun not in hand (hand: %r)" % held())
        print("in hand:", held())
        m0 = g.p.read(h + 0x8c4, 36); p0 = SPOT
        def home():
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def frame():
            g.step(1)
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36))
            geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12))
            slot = g.p.u32(h + 0x945); clip = cstr(g, g.p.u32(slot)) if slot else "-"
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18)
            toes = tuple(struct.unpack("<f", g.p.read(arr + 0x30 * b + 4, 4))[0] for b in TOES)
            txyz = tuple(struct.unpack("<3f", g.p.read(arr + 0x30 * b, 12)) for b in TOES)
            return m, geo, clip, g.time(), toes, txyz
        def phase(tag, keys):
            home(); g.advance(0.5)
            for k in keys: g.key_down(k)
            g.advance(0.8)
            rows = []
            for i in range(90):
                rows.append(frame())
                if i == 45:
                    slots_seen[tag] = {n: cstr(g, g.p.u32(h + o)) for n, o in SLOTS.items()}
                if i % 30 == 0: g.shot(os.path.join(out, "%s_%02d.png" % (tag, i // 30)))
            for k in keys: g.key_up(k)
            g.advance(0.8)
            res[tag] = rows
        for tag, keys in PHASES + RUNS: phase(tag, keys)
        if plugins:
            from pe_util import Bin; b = Bin(plugins[0])
            hv = struct.unpack("<2I", g.p.read(g.p.modules()["c47turn.asi"] + b.exports["c47turn_heavy"] - b.base, 8))
            print("c47turn_heavy: %d steps with the minigun in hand, in hand now %d" % hv)
            seen_heavy[0] = hv[0]
        heavy_hand = held()
        g.press("holster"); tc.run(g, 1.5)
        print("after holster in hand:", held())
        for tag, keys in (PHASES if "--all" in sys.argv else PHASES[:1]): phase("u" + tag, keys)
    finally:
        if g: g.close()
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)

    def slide(rows):
        """Planted-toe slide (test_walk_feet.slide): cm a frame a toe moves in the world while it is down and moving back
        under him - legs playing faster than he moves slide the planted foot forward. Median, 95 %."""
        steps = []
        for k in range(2):
            ys = [r[5][k][1] for r in rows]; lo = min(ys)
            for i in range(1, len(rows)):
                m = rows[i][0]; wx, wz = rows[i][1][0] - rows[i - 1][1][0], rows[i][1][2] - rows[i - 1][1][2]
                bz, bx = wx * m[0] + wz * m[2], wx * m[6] + wz * m[8]
                t0, t1 = rows[i - 1][5][k], rows[i][5][k]
                tx, tz = t1[0] - t0[0], t1[2] - t0[2]
                if ys[i] < lo + 2 and ys[i - 1] < lo + 2 and tx * bx + tz * bz < -0.5 * (bx * bx + bz * bz):
                    w = lambda r, f: (r[1][0] + f[2] * r[0][0] + f[0] * r[0][6], r[1][2] + f[2] * r[0][2] + f[0] * r[0][8])
                    a, c = w(rows[i - 1], t0), w(rows[i], t1); steps.append(math.hypot(c[0] - a[0], c[1] - a[1]))
        steps.sort()
        return (steps[len(steps) // 2], steps[int(len(steps) * 0.95)], len(steps)) if steps else (-1, -1, 0)
    ok = True
    print("%-3s %-40s %6s %5s %6s %11s  %s" % ("ph", "clip(s) in +0x945", "speed", "st/s", "want", "slide md/95", "walk slots at frame 45"))
    speeds = {}
    for tag, rows in res.items():
        clips = {}
        for r in rows: clips[r[2]] = clips.get(r[2], 0) + 1
        d = 0.0
        dx, dz = rows[-1][1][0] - rows[0][1][0], rows[-1][1][2] - rows[0][1][2]
        secs = rows[-1][3] - rows[0][3]
        speed = math.hypot(dx, dz) / secs if secs > 0 else 0.0
        # steps a second: the toes' height difference (L - R) changes sign once a step
        dif = [r[4][0] - r[4][1] for r in rows]; mid = (max(dif) + min(dif)) / 2
        sg = [d > mid for d in dif]; steps = sum(1 for i in range(1, len(sg)) if sg[i] != sg[i - 1])
        cad = steps / secs if secs > 0 else 0.0
        want = STRAIGHT_CLIP.get(tag) or (DIAG_CLIP.get(tag) if not stock else None)
        heavy = clips.get(want, 0) / len(rows) if want else 1.0
        speeds[tag] = speed
        why = []
        if tag.startswith("R"): pass
        elif tag.startswith("u"):
            if tag == "uW" and speed < MIN_UNARMED: why.append("unarmed walk %.0f < %.0f" % (speed, MIN_UNARMED))
        else:
            if heavy < MIN_SHARE: why.append("%s only %.0f %%" % (want, 100 * heavy))
            lim = STOCK_CMS[tag] * SPEED_TOL
            if speed > lim: why.append("speed %.0f > %.0f" % (speed, lim))
        ok &= not why
        sl = slide(rows)
        print("%-3s %-40s %6.1f %5.2f %5.0f%% %5.2f/%5.2f  %s  %s" % (tag, ",".join("%s:%d" % kv for kv in sorted(clips.items(), key=lambda kv: -kv[1]))[:40],
              speed, cad, 100 * heavy, sl[0], sl[1], slots_seen.get(tag), "ok" if not why else "WRONG: " + ", ".join(why)))
    if not stock and not seen_heavy[0]:
        ok = False; print("WRONG: c47turn never saw the minigun in hand (heavy_in_hand)")
    print("shots:", out)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
