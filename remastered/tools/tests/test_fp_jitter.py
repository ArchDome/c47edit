"""Automated headless test: the first-person view is smooth while 47 walks / runs and while the mouse turns, at a real
frame rate (feature first_person; owner playtests 007 + 009: "first person is jacked up and jittery").

The owner plays at ~165 fps (F12 snapshots, playtest 009: frame dt 5-11 ms) while 47's logic moves him in ~33 ms ticks.
This test runs the game in lockstep with a virtual clock of 1/165 s per frame (6 ms frames; `--fps N` changes it,
`--vary` uses random 8..33 ms frames as the first version of this test did) and reads the final camera every frame
(export c47menu_fpview: 3x3 matrix, eye position, frame counter):
  walking / running straight: the eye's ground step per frame. The owner's pattern is a spike pattern: most frames
    step a little, one in every few frames steps a lot (the eye catching up with a logic tick). Scored by the relative
    sd of the eye's speed per frame and by spikes = max step / median step (frames after the first 0.6 s).
  turning on the spot: a constant mouse move every frame must give an even yaw change per frame (rel sd, spikes).
  `--build DIR`: load DIR\\c47menu.asi (+ DIR\\c47turn.asi if present) with the inis next to them: run the same
    measurement on an older build (bisect: playtests\\NNN\\scripts copied to a scratch folder).
  `--csv PATH`: write every frame (phase, dt ms, eye x z, 47 x z, yaw deg).  `--stats`: print only (exit 0).
  `-iKey=value`: c47menu.ini override for the worktree build.  `--stock`: no plugin (expected FAIL).   exit 0 = pass
"""
import math, os, random, shutil, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes

RUN_ALONE = True
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
# Limits from the bisect (tasks/notes/fp-walk.md, 165 fps, C1_4 street): 006 (stock follow camera) 0.000 / x1.0;
# 007 (raw anchor) 2.4 / huge; 008 + 009 (22 ms low-pass) walking 0.445 / x2.0, running 0.39 / x2.0 = the owner's jitter;
# camera follow (FirstPersonSmooth=2, 150 ms) ~0.09 / x1.3 walking, ~0.05 running.
MAX_SPEED_SD = 0.15     # relative sd of the eye's ground speed per frame while walking / running straight
MAX_SPIKE = 1.6         # max eye step / median eye step

# c47menu.ini overrides as "Key=value;Key=value" (like -iKey=value). The sabotage below is the 008/009 view, the owner's jitter:
# the eye on 47 (FirstPersonAnchor=1) with the 22 ms low-pass (FirstPersonSmooth=1). FirstPersonSmooth alone is dead config
# with the shipped FirstPersonAnchor=0 (the smoothing only runs on the anchor).
INI_EXTRA = ""
MUTATE = [("const", "INI_EXTRA", "FirstPersonAnchor=1;FirstPersonSmooth=1")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)

MAX_YAW_SD = 0.35       # relative sd of the yaw change per frame at a constant mouse move
MAX_YAW_SPIKE = 2.5

def arg(name, default=None):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv): return sys.argv[i + 1]
        if a.startswith(name + "="): return a.split("=", 1)[1]
    return default

def rel_sd(l):
    m = sum(l) / len(l)
    return (sum((x - m) ** 2 for x in l) / len(l)) ** 0.5 / (m or 1)

def spikes(l):
    s = sorted(l); med = s[len(s) // 2]
    return max(l) / (med or 1e-6)

def height_jerk(rows):
    """Largest frame-to-frame change of the eye height's per-frame step (2nd difference, cm): a bob is smooth, a pop is not."""
    y = [r[6] for r in rows]
    return max([abs(y[i + 1] - 2 * y[i] + y[i - 1]) for i in range(1, len(y) - 1)] or [0.0])

def plugin_set(build):
    """The plugins to load: a build folder as it is, or the worktree's c47menu + c47turn with the shipped first-person
    ini lines (build_mod.py template) in a temp copy, so the measurement uses what the player gets."""
    if build:
        return [p for p in (os.path.join(build, "c47turn.asi"), os.path.join(build, "c47menu.asi")) if os.path.exists(p)], None
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    d = tempfile.mkdtemp(prefix="fpj_", dir=os.path.join(TOOLS, "test-results"))
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    for n in ("c47turn.ini", "c47menu.ini"):                     # the shipped inis of the test install
        src = os.path.join(headless.GAME, "scripts", n)
        if os.path.exists(src): shutil.copy2(src, d)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")], d

def main():
    stock = "--stock" in sys.argv; stats = "--stats" in sys.argv; vary = "--vary" in sys.argv
    fps = float(arg("--fps", "165")); build = arg("--build"); csv = arg("--csv")
    extra = [a[2:].replace("=", " ") for a in sys.argv if a.startswith("-i")]            # -iKey=value: c47menu.ini override
    extra += [e.replace("=", " ", 1) for e in INI_EXTRA.split(";") if "=" in e]
    plugins, tmp = ([], None) if stock else plugin_set(build)
    if tmp and extra:
        ini = os.path.join(tmp, "c47menu.ini"); lines = open(ini).read().splitlines() if os.path.exists(ini) else ["[Menu]"]
        for e in extra:                                              # -iKey=value replaces Key= wherever it is
            k, v = e.split(" ", 1); lines = [l for l in lines if not l.startswith(k + "=")]
            i = lines.index("[Menu]") if "[Menu]" in lines else 0; lines.insert(i + 1, "%s=%s" % (k, v))
        open(ini, "w").write("\n".join(lines) + "\n")
    # C1_4: the open street at 47's start (C1_2's start has walls and a script stop ~12 m ahead); 47 is put back at his
    # start before each phase (as test_sprint_omni)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
    rnd = random.Random(7); out = []
    def stp():
        d = rnd.choice((1 / 120, 1 / 90, 1 / 60, 1 / 45, 1 / 30)) if vary else 1.0 / fps
        g.p.write(g._vdt, struct.pack("<d", d)); g.step(1); return d
    ok = False
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        h47 = g.hero(); m0 = g.p.read(h47 + 0x8c4, 36); p0 = g.hero_pos()
        def home():
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h47) + 0x5a0), (bm, bp), this=h47); g.step(20)
        g.press("f1"); g.advance(2)
        if stock: print("no c47menu: no first person"); return
        from pe_util import Bin
        asi = plugins[-1]
        b = Bin(asi); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        def sample(): return struct.unpack("<16f", g.p.read(va, 64)), g.hero_pos()
        def frames(tag, n, before=None):
            rows = []; fr = None
            for i in range(n):
                if before: before(i)
                d = stp(); v, h = sample()
                if v[12] == fr: continue                         # the view was not set this frame
                fr = v[12]
                row = (d, v[9], v[11], h[0], h[2], math.degrees(math.atan2(v[2], v[0])), v[10], h[1])
                rows.append(row); out.append((tag,) + row)
            return rows
        res = []
        nf = lambda secs: int(secs * (60 if vary else fps))
        # measured from `skip` s after the key goes down (47 is up to speed: the run ramps up for ~1 s)
        for tag, keys, secs, skip in (("walking", ("forward",), 2.6, 0.6), ("running", ("run", "forward"), 2.2, 1.0)):
            home()
            for k in keys: g.key_down(k)
            rows = frames(tag, nf(secs))
            for k in keys: g.key_up(k)
            g.advance(0.7)
            rows = rows[nf(skip):]
            ev = [math.hypot(rows[i][1] - rows[i - 1][1], rows[i][2] - rows[i - 1][2]) / rows[i][0] for i in range(1, len(rows))]
            es = [math.hypot(rows[i][1] - rows[i - 1][1], rows[i][2] - rows[i - 1][2]) for i in range(1, len(rows))]
            hs = [math.hypot(rows[i][3] - rows[i - 1][3], rows[i][4] - rows[i - 1][4]) for i in range(1, len(rows))]
            moved = sum(1 for x in hs if x > 0.01)
            yj = height_jerk(rows)
            ah = [((r[1] - r[3]) * math.cos(math.radians(r[5])) + (r[2] - r[4]) * math.sin(math.radians(r[5]))) for r in rows]
            good = rel_sd(ev) < MAX_SPEED_SD and spikes(es) < MAX_SPIKE      # "ahead" is printed only: FirstPersonAnchor=0 (006, shipped) trails him
            print("%-8s %3d frames: eye step %.2f..%.2f cm (median %.2f, spikes x%.1f, speed rel sd %.3f); 47 moved on %d of %d frames; eye height jerk %.2f cm; eye %.1f..%.1f cm ahead of 47: %s"
                  % (tag, len(rows), min(es), max(es), sorted(es)[len(es) // 2], spikes(es), rel_sd(ev), moved, len(hs), yj, min(ah), max(ah),
                     "ok" if good else "JITTER"))
            res.append(good)
        for tag, dx in (("turn right", 6), ("turn left", -6)):
            rows = frames(tag, nf(1.5), lambda i: u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (cx + dx)))
            rows = rows[nf(0.3):]
            d = [abs((rows[i][5] - rows[i - 1][5] + 180) % 360 - 180) for i in range(1, len(rows))]
            es = [math.hypot(rows[i][1] - rows[i - 1][1], rows[i][2] - rows[i - 1][2]) for i in range(1, len(rows))]
            good = min(d) > 0 and rel_sd(d) < MAX_YAW_SD and spikes(d) < MAX_YAW_SPIKE
            print("%-10s %3d frames: yaw/frame %.3f..%.3f deg (rel sd %.3f, spikes x%.1f, zero frames %d); eye step max %.2f cm, height jerk %.2f cm: %s"
                  % (tag, len(rows), min(d), max(d), rel_sd(d), spikes(d), sum(1 for x in d if x < 1e-4), max(es), height_jerk(rows),
                     "ok" if good else "JITTER"))
            res.append(good)
        ok = all(res) or stats
    finally:
        g.close()
        if csv:
            with open(csv, "w") as f:
                f.write("phase,dt_ms,eye_x,eye_z,hero_x,hero_z,yaw_deg,eye_y,hero_y\n")
                for r in out: f.write("%s,%.2f,%.3f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f\n" % (r[0], r[1] * 1000, *r[2:]))
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
