"""Automated headless test (movement plan step 5, 2026-12-21) + the contracts-walk research probe: how 47 walks in
every direction - which clip plays, how fast he goes, where his hips / chest / feet point against where he travels.

THE GATE (no flags; what run_all runs): the crouch-ported C1_4 (test_walk_feet.ported_level: Contracts' RR_* clips, as
the playtest builds have them) with the worktree's c47turn + c47menu and the SHIPPED inis as they are (nothing
rewritten). Phases W, A, D, W+A, W+D, S, S+A, S+D, crouch (Ctrl held) W / W+A / W+D / S / A / D and sneak (Space) W /
W+A / W+D / S / A / D. Per phase (3 s after a lead-in: 0.8 s, crouch 2 s) it judges:
  speed   ground speed (net distance / GAME time, so screenshot hitches don't count) within +-SPEED_TOL of Contracts'
          in-game speed for that move (REF_CMS: tools/test-results/cards/movement/contracts/contracts.json, the
          movement card; tasks/notes/movement-pace.md "Shipped values"). Sneak A / D play C47's own stock sneak strafes
          on purpose (owner, SneakLeftClip / SneakRightClip = 0: slower by design): judged against that stock clip's
          speed (STOCK_SNEAK_STRAFE_CMS, measured with no plugins). S+A / S+D: no Contracts number - printed only.
  travel  the direction he moves within MAX_TRAVEL_ERR of the keys' direction (W 0, A -90, D +90, S 180 ...)
  facing  hips and chest yaw (against their mean direction in W) sane: chest within MAX_CHEST of straight ahead
          (he keeps facing where the camera looks), hips within MAX_HIPS, and on W+A / W+D (walk, sneak) the hips
          turned INTO the step (same side as the travel, >= MIN_DIAG_HIPS: [Move] WalkDirections' "turn his hips into
          the step"; C47's own diagonal keeps them square).
`--stock` (= module const STOCK, mutate.py): no plugins (expected FAIL).  exit 0 = pass

Research modes (any of these flags = probe, no verdict):
python tools/tests/test_walk_directions.py [--stock | --walkdirs] [--level C1_HongKong/C1_4.zip] [--out DIR] [--rows]
       [--from <out>/rows.pkl]   (re-print a saved run without the game; --rows = the old wrong reading, for comparison)

--walkdirs (stage 2): a crouch-ported private C1_4 (tools/anm_crouch_port.py: Contracts' RR_Walk_* clips, from the
local Contracts copy, cached like test_sprint_omni) and c47turn.ini [Move] WalkDirections=1: the 8-direction walk.
--crouch (stage 3, with a ported level: --walkdirs or alone = stock clip picking): adds crouch phases (Ctrl held:
c47menu crouch) and sneak phases (Space toggled: C47's sneak); --hcsneak also sets [Move] ContractsSneak=1.
--kerb (stage 4): only W, then phases that start where the W phase was at its frame 40 (walks) / 55 (crouch) or
at 47's start (runs) - the 16 cm kerb onto the pavement ahead - walking, crouching and running into it straight and
diagonally (k* phases);
tools/_tmp_cwalk-style analysis: world toe heights and knee bend around the step (print_kerb below).
--switch: W, then the key-change phases (SWITCHES: W>WA, W>A, WA>W, A>W, W>S, W>RW, W>cW, cW>cWA; needs a ported
level, i.e. with --walkdirs): hips yaw per step and per second of game time around the change (contracts-walk 5c).

C1_4 street (47 put back at his start before each phase), lockstep 30 fps, muted, the worktree's c47turn + c47menu
with the shipped inis (test_fp_jitter.plugin_set) unless --stock. c47menu's far camera (V twice). Phases: W, A, D,
W+A, W+D, S, S+A, S+D (the S ones turned round), W>WA / W>A (key change at frame 45), each 3 s after 0.8 s of lead-in. Every frame: the clip in 47's main slot (+0x945 -> record name),
the drawn body's step (geometry position) in his own frame (travel yaw, + = to his left), and the yaw of the hips
(Pelvis), chest (Spine1) and both feet (LFoot / RFoot) relative to the same bone's mean direction in the W phase
(pose array: [[hero+0x1f6]+0x18], 12 floats a bone, Pack.ANM bone order). Prints a table per phase; screenshots
<out>/<phase>_NN.png (every 0.5 s). Also the toes' heights above the lowest toe point of the phase, per foot
(foot-placement check: on flat ground both feet reach the same low point).
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import arg, plugin_set

RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
STOCK = "--stock" in sys.argv          # module level, so mutate.py's const sabotage reaches it (lesson 15)
# feature off: no plugins; the 8-direction walk off (diagonal hips square, S = C47's back-pedal); C47's slow sneak
# everywhere (60 vs 132 cm/s); the crouch at its old pace (+~20 %)
MUTATE = [("const", "STOCK", True), ("ini", "c47turn", "Move", "WalkDirections", "0"),
          ("ini", "c47turn", "Move", "ContractsSneak", "0"), ("ini", "c47turn", "Move", "CrouchSpeed", "100")]
SPEED_TOL = 0.10        # +-10 % of the reference speed (movement plan step 5)
# Contracts' in-game speeds, cm/s (movement card contracts.json: walk, walk_back, strafe_l / _r, diag_l / _r, sneak*,
# crouch*); sA / sD: C47's stock sneak strafe (see STOCK_SNEAK_STRAFE_CMS)
REF_CMS = {"W": 154.6, "A": 128.8, "D": 128.8, "WA": 154.6, "WD": 154.6, "S": 169.1,
           "sW": 131.9, "sWA": 131.9, "sWD": 109.9, "sS": 67.8,
           "cW": 37.4, "cWA": 35.9, "cWD": 37.4, "cS": 33.2, "cA": 36.8, "cD": 35.1}
# C47's own sneak strafes (Sneak_Left / Sneak_Right), measured with NO plugins (--stock, 2026-12-21: 53 / 55 cm/s; the
# shipped mod plays the same 53 / 55)
STOCK_SNEAK_STRAFE_CMS = {"sA": 53.0, "sD": 55.0}
MAX_TRAVEL_ERR = 20.0   # deg off the keys' direction (measured on main: <= 2.4)
# facing, deg against W: never past side-on. Measured on main (2026-12-21): largest |chest| 76, |hips| 80 - Contracts'
# own forward-right clips (cWD, sWD: RR_Crouch_Fwd45_Right, RR_Sneak_Fwd45_Right turn him well into the step)
MAX_CHEST = 90.0
MAX_HIPS = 90.0
# walk / sneak W+A, W+D: hips turned into the step at least this much (main: walk 45, sneak W+A 10.3, W+D 80;
# WalkDirections=0: 0; C47's sneak: +28 the wrong way on W+A)
MIN_DIAG_HIPS = 8.0
BONES = {"hips": 2, "chest": 4, "Lfoot": 23, "Rfoot": 27}
TOES = {"L": 24, "R": 28}
PHASES = [("W", ("forward",)), ("A", ("left",)), ("D", ("right",)), ("WA", ("forward", "left")),
          ("WD", ("forward", "right")), ("S", ("back",)), ("SA", ("back", "left")), ("SD", ("back", "right")),
          ("W>WA", ("forward",), ("left",)),        # W, then A added at frame 45: the switch (a pop shows as a hips jump)
          ("W>A", ("forward",), ("left",), ("forward",))]   # W, then A instead (stock slot change: does it cross-fade?)
# stage 3: c = Ctrl held (crouch), s = sneak toggled on (Space) for the phase
CROUCH = [("cW", ("ctrl", "forward")), ("cWA", ("ctrl", "forward", "left")), ("cWD", ("ctrl", "forward", "right")),
          ("cS", ("ctrl", "back")), ("cSA", ("ctrl", "back", "left")), ("cA", ("ctrl", "left")),
          ("sW", ("forward",)), ("sWA", ("forward", "left")), ("sWD", ("forward", "right")), ("sS", ("back",)),
          ("sSA", ("back", "left")), ("sA", ("left",))]
# stage 4: from just before the kerb (k = kerb start)
KERB = [("kW", ("forward",)), ("kWA", ("forward", "left")), ("kWD", ("forward", "right")),
        ("kcW", ("ctrl", "forward")), ("kcWA", ("ctrl", "forward", "left")), ("kcWD", ("ctrl", "forward", "right")),
        ("kRW", ("run", "forward")), ("kRWA", ("run", "forward", "left")), ("kRWD", ("run", "forward", "right")),
        # runs back / sideways (Contracts' sprint clips): turned so the run heads for the kerb ahead of 47's start
        ("kRS", ("run", "back")), ("kRSA", ("run", "back", "left")), ("kRSD", ("run", "back", "right")),
        ("kRA+", ("run", "left")), ("kRA-", ("run", "left")), ("kRD+", ("run", "right")), ("kRD-", ("run", "right"))]
KERB_FRAME = {"walk": 40, "crouch": 55}     # W frame each kind starts from (runs: 47's start)
# heading of 47 at the start of a phase (degrees about model y; the S ones 180; the side runs both ways round,
# print_kerb shows "no step up" for the one that runs away from the kerb)
YAW = {"kRS": 180, "kRSA": 180, "kRSD": 180, "kRA+": 90, "kRA-": -90, "kRD+": 90, "kRD-": -90}
# --switch: key changes at frame SWITCH; the hips per frame and per second of game time around it (a snap = one big step)
SWITCHES = [("W>WA", ("forward",), ("left",)), ("W>A", ("forward",), ("left",), ("forward",)),
            ("WA>W", ("forward", "left"), (), ("left",)), ("A>W", ("left",), ("forward",), ("left",)),
            ("W>S", ("forward",), ("back",), ("forward",)), ("W>RW", ("forward",), ("run",)),
            ("W>cW", ("forward",), ("ctrl",)), ("cW>cWA", ("ctrl", "forward"), ("left",))]
SWITCH = 45
# the gate's phases: the 8 walks, crouch and sneak in the directions Contracts has a number for (+ S+A / S+D, printed)
GATE = PHASES[:8] + [("cW", ("ctrl", "forward")), ("cWA", ("ctrl", "forward", "left")), ("cWD", ("ctrl", "forward", "right")),
                     ("cS", ("ctrl", "back")), ("cA", ("ctrl", "left")), ("cD", ("ctrl", "right")),
                     ("sW", ("forward",)), ("sWA", ("forward", "left")), ("sWD", ("forward", "right")), ("sS", ("back",)),
                     ("sA", ("left",)), ("sD", ("right",))]
# travel yaw as the table prints it (measured 2026-12-21: A = -91, so + = to his RIGHT)
KEY_DIR = {"W": 0, "A": -90, "D": 90, "S": 180, "WA": -45, "WD": 45, "SA": -135, "SD": 135}

def cstr(g, a):
    try:
        b = g.p.read(a, 48); return b.split(b"\0")[0].decode("latin-1")
    except Exception:
        return "?"

def main():
    stock = STOCK; dirs = "--walkdirs" in sys.argv; crouch = "--crouch" in sys.argv
    hcsneak = "--hcsneak" in sys.argv; kerb = "--kerb" in sys.argv
    switch = "--switch" in sys.argv
    gate = not (dirs or crouch or hcsneak or kerb or switch or arg("--from") or "--rows" in sys.argv or arg("--level"))
    level = arg("--level", "C1_HongKong/C1_4.zip")
    out = arg("--out", os.path.join(TOOLS, "test-results", "walk_dirs_" + ("gate_" if gate else "") + ("stock" if stock else "dirs" if dirs else "mod")
                                    + ("_crouch" if crouch else "") + ("_hcsneak" if hcsneak else "") + ("_kerb" if kerb else "")
                                    + ("_switch" if switch else "")))
    os.makedirs(out, exist_ok=True)
    res = {}; g = None; tmp = None; after = []
    import pickle
    cache = arg("--from")
    if cache:
        res = pickle.load(open(cache, "rb"))
    try:
      if not cache:
        plugins, tmp = ([], None) if stock else plugin_set(None)
        if gate:                         # the ported level and the shipped inis as they are
            import test_walk_feet; level = test_walk_feet.ported_level()
        elif dirs or crouch or kerb or switch:
            import subprocess
            src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
            def build(p):
                r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
                if r.returncode != 0 or not os.path.exists(p): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
            path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1),
                depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
            level = rel.replace("\\", "/")
            ini = os.path.join(tmp, "c47turn.ini")
            lines = [l for l in (open(ini).read().splitlines() if os.path.exists(ini) else [])
                     if not l.startswith(("WalkDirections=", "ContractsSneak="))]
            if "[Move]" not in lines: lines.append("[Move]")
            lines.insert(lines.index("[Move]") + 1, "WalkDirections=%d" % dirs)
            lines.insert(lines.index("[Move]") + 1, "ContractsSneak=%d" % hcsneak)
            open(ini, "w").write("\n".join(lines) + "\n")
        g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)
        g.advance(2); g.press("esc"); g.advance(1)
        if not stock:
            g.press("v"); g.advance(1.5); g.press("v"); g.advance(2.0)          # c47menu far camera
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        # back phases start turned round: 47's start in C1_4 has a wall behind him (stock S slid along it at 83 cm/s)
        m180 = struct.pack("<9f", *[(-v if k % 3 != 1 else v) for k, v in enumerate(struct.unpack("<9f", m0))])
        start = [p0]; kstart = {}
        def turned(deg):                 # m0 * Ry(deg), rows (x, y, z): x c - z s, y, x s + z c
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); r = struct.unpack("<9f", m0)
            return struct.pack("<9f", *sum(([r[3 * i] * c - r[3 * i + 2] * s, r[3 * i + 1], r[3 * i] * s + r[3 * i + 2] * c]
                                            for i in range(3)), []))
        def home(flip=False):
            q = start[0]
            mat = turned(flip) if not isinstance(flip, bool) else (m180 if flip else m0)
            bm = g.remote.alloc(mat + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", q[0], q[1] + 10.0, q[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def frame():
            g.step(1)
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pose = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36))
            geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12))
            slot = g.p.u32(h + 0x945); clip = cstr(g, g.p.u32(slot)) if slot else "-"
            return pose, m, geo, clip, g.time()
        if (dirs or crouch or kerb or switch or gate) and plugins:
            from pe_util import Bin; b = Bin(plugins[0])
            found = struct.unpack("<8I", g.p.read(g.p.modules()["c47turn.asi"] + b.exports["c47turn_clips"] - b.base, 32))
            print("c47turn_clips: clips found bits 0x%x (want 0xff7f7f: walk, crouch, sneak), run 0x%x" % (found[7], found[2]))
        phases = GATE if gate else ([PHASES[0]] + KERB) if kerb else ([PHASES[0]] + SWITCHES) if switch else PHASES + (CROUCH if crouch else [])
        for tag, keys, *later in phases:
            drop = later[1] if len(later) > 1 else ()
            later = later[0] if later else ()
            if tag.startswith("k"):
                start[0] = p0 if "run" in keys else kstart["crouch" if "ctrl" in keys else "walk"]
            # 47's own car (own_car_exit) stands on the road to the right of his start: D slid along its side (12-26, as test_walk_feet)
            keep = start[0]
            if tag == "D": start[0] = tuple(p0[i] + (40.0, 0.0, 300.0)[i] for i in range(3))
            home(YAW[tag] if tag in YAW else tag.lstrip("kcs").startswith("S")); g.advance(0.5)
            start[0] = keep
            if tag.startswith("s"): g.press("sneak"); g.advance(0.5)
            for k in keys: g.key_down(k)
            g.advance(2.0 if gate and tag.startswith("c") else 0.8)     # crouch: past its slow start (test_walk_feet)
            rows = []
            for i in range(90):
                if i == SWITCH:
                    for k in later: g.key_down(k)
                    for k in drop: g.key_up(k)
                rows.append(frame())
                for kind, f in KERB_FRAME.items():
                    if kerb and tag == "W" and i == f: kstart[kind] = g.hero_pos()
                # a screenshot costs real time and the game clock catches up (an 87 ms frame): none near the switch
                if i % 15 == 0 and (">" not in tag or abs(i - SWITCH) > 12): g.shot(os.path.join(out, "%s_%02d.png" % (tag.replace(">", "-"), i // 15)))
            for k in keys + later:
                if k not in drop: g.key_up(k)
            if tag.startswith("s"): g.advance(0.3); g.press("sneak")
            if tag.startswith("c"):          # Ctrl was let go first (keys in order): the sneak slots must be stock again
                g.advance(0.5)
                after.append("%s: sneak fwd / back slots after %s" % (tag, [cstr(g, g.p.u32(h + o)) for o in (0x2711, 0x27b5)]))
            g.advance(0.8)
            res[tag] = rows
    finally:
        if g: g.close()
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)

    if not cache: pickle.dump(res, open(os.path.join(out, "rows.pkl"), "wb"))
    cols = "--rows" not in sys.argv      # the pose 3x3 holds the rotation as COLUMNS (checked: Walk_Left = the clip data)
    def rot(pose, b):
        r = pose[12 * b + 3:12 * b + 12]; R = [r[0:3], r[3:6], r[6:9]]
        return [[R[j][i] for j in range(3)] for i in range(3)] if cols else R
    def mul(R, v): return [sum(R[i][k] * v[k] for k in range(3)) for i in range(3)]
    def mulT(R, v): return [sum(R[k][i] * v[k] for k in range(3)) for i in range(3)]
    def yaw(v): return math.degrees(math.atan2(-v[0], -v[2]))       # model space: -z = his walking direction
    ref = {}
    for part, b in BONES.items():        # per bone: the local vector that points along model -z on average while W
        s = [0.0, 0.0, 0.0]
        for pose, *_ in res["W"]:
            d = mulT(rot(pose, b), (0.0, 0.0, -1.0)); s = [a + c for a, c in zip(s, d)]
        L = math.sqrt(sum(x * x for x in s)) or 1.0; ref[part] = [x / L for x in s]
    print("%-3s %-28s %7s %6s %6s %6s %6s %6s %7s %7s" % ("ph", "clip(s) in +0x945", "travel", "speed", "hips", "chest",
                                                         "Lfoot", "Rfoot", "Ltoe lo", "Rtoe lo"))
    judged = {}
    for tag, rows in res.items():
        clips = {}
        for r in rows: clips[r[3]] = clips.get(r[3], 0) + 1
        tv = [0.0, 0.0]
        for i in range(1, len(rows)):
            m = rows[i][1]; wx, wz = rows[i][2][0] - rows[i - 1][2][0], rows[i][2][2] - rows[i - 1][2][2]
            tv[0] += wx * m[6] + wz * m[8]; tv[1] += wx * m[0] + wz * m[2]       # model x <- row2, model z <- row0
        travel = math.degrees(math.atan2(-tv[0], -tv[1]))
        # per GAME second (a screenshot frame is a long one, ~87 ms: frames * 30 over-counted those)
        secs = rows[-1][4] - rows[0][4] if len(rows[0]) > 4 else (len(rows) - 1) / 30.0
        speed = math.hypot(*tv) / secs
        ys = {}
        for part, b in BONES.items():
            s = [0.0, 0.0, 0.0]
            for pose, *_ in rows:
                d = mul(rot(pose, b), ref[part]); s = [a + c for a, c in zip(s, d)]
            ys[part] = yaw(s)
        lows = {k: min(r[0][12 * b + 1] for r in rows) for k, b in TOES.items()}
        print("%-3s %-28s %7.1f %6.0f %6.1f %6.1f %6.1f %6.1f %7.1f %7.1f" % (
            tag, ",".join("%s:%d" % kv for kv in sorted(clips.items(), key=lambda kv: -kv[1]))[:28], travel, speed,
            ys["hips"], ys["chest"], ys["Lfoot"], ys["Rfoot"], lows["L"], lows["R"]))
        judged[tag] = (travel, speed, ys["hips"], ys["chest"])
    for sw in [t for t in res if ">" in t]:   # the switch: hips yaw frame to frame around it (a pop = one big jump)
        rows = res[sw]; hy = []
        for pose, *_ in rows:
            hy.append(yaw(mul(rot(pose, BONES["hips"]), ref["hips"])))
        tt = [r[4] for r in rows] if len(rows[0]) > 4 else list(range(len(rows)))
        steps = [abs((hy[i] - hy[i - 1] + 180) % 360 - 180) for i in range(1, len(hy))]
        rate = [st / max(tt[i + 1] - tt[i], 1e-6) for i, st in enumerate(steps)]   # deg per second of game time
        print("%s hips yaw around the switch (frames %d..%d): %s" % (sw, SWITCH - 3, SWITCH + 8,
              " ".join("%.0f" % v for v in hy[SWITCH - 3:SWITCH + 9])))
        print("%s   game time from the switch (ms):           %s" % (sw, " ".join("%.0f" % (1000 * (v - tt[SWITCH])) for v in tt[SWITCH - 3:SWITCH + 9])))
        print("%s largest hips step: before the switch %.1f deg/frame, after %.1f; fastest hips turn before %.0f deg/s, after %.0f" % (
            sw, max(steps[:SWITCH - 1]), max(steps[SWITCH - 1:]), max(rate[:SWITCH - 1]), max(rate[SWITCH - 1:])))
    for a in after: print(a)
    if kerb: print_kerb(res)
    print("shots:", out)
    if gate: sys.exit(0 if judge(judged) else 1)

def judge(judged):
    """The gate's verdict per phase (see the docstring). Returns True when every phase is ok."""
    ok = True
    print("verdict (speed +-%.0f %% of the reference; travel within %.0f deg; chest |yaw| <= %.0f, hips <= %.0f; walk / sneak "
          "diagonals: hips >= %.0f deg into the step):" % (100 * SPEED_TOL, MAX_TRAVEL_ERR, MAX_CHEST, MAX_HIPS, MIN_DIAG_HIPS))
    for tag, (travel, speed, hips, chest) in judged.items():
        base = tag.lstrip("cs"); why = []
        ref = REF_CMS.get(tag, STOCK_SNEAK_STRAFE_CMS.get(tag))
        if ref:
            err = speed / ref - 1
            if abs(err) > SPEED_TOL: why.append("speed %+.0f %%" % (100 * err))
            sp = "%4.0f vs %4.0f %+4.0f %%" % (speed, ref, 100 * err)
        else: sp = "%4.0f (no reference: printed)" % speed
        d = (travel - KEY_DIR[base] + 180) % 360 - 180
        if abs(d) > MAX_TRAVEL_ERR: why.append("travel %+.0f deg off" % d)
        if abs(chest) > MAX_CHEST: why.append("chest %.0f deg" % chest)
        if abs(hips) > MAX_HIPS: why.append("hips %.0f deg" % hips)
        if base in ("WA", "WD") and not tag.startswith("c") and hips * KEY_DIR[base] < MIN_DIAG_HIPS * abs(KEY_DIR[base]):
            why.append("hips %.0f deg not into the step" % hips)
        ok &= not why
        print("  %-4s speed %s  travel %+6.1f (keys %+4d)  hips %+6.1f chest %+6.1f  %s"
              % (tag, sp, travel, KEY_DIR[base], hips, chest, "ok" if not why else "WRONG: " + ", ".join(why)))
    print("PASS" if ok else "FAIL")
    return ok

def print_kerb(res):
    """Foot placement where the body steps up (> 10 cm): lowest toe vs the street, frames with one toe planted on the
    street and the other on the kerb, the largest knee bend during the step against the same phase on flat ground."""
    def rot(pose, b):
        r = pose[12 * b + 3:12 * b + 12]; return [[r[3 * j + i] for j in range(3)] for i in range(3)]
    def ang(A, B):
        t = sum(A[i][j] * B[i][j] for i in range(3) for j in range(3))
        return math.degrees(math.acos(max(-1.0, min(1.0, (t - 1) / 2))))
    print("kerb: phase, clip, step, frames body rising, toe below street (cm), frames one toe street + one kerb, knee max step / flat L, R")
    for tag, rows in res.items():
        ys = [r[2][1] for r in rows]; lo, hi = min(ys), max(ys)
        if hi - lo < 10 or ys[0] > lo + 1.0:
            print("  %-5s no step up" % tag); continue
        toes = {k: [r[2][1] + r[0][12 * b + 1] for r in rows] for k, b in TOES.items()}
        knee = {k: [ang(rot(r[0], 21 + 4 * j), rot(r[0], 22 + 4 * j)) for r in rows] for j, k in enumerate("LR")}
        i0 = next(i for i, y in enumerate(ys) if y > lo + 1.0); i1 = next(i for i, y in enumerate(ys) if y > hi - 1.0)
        street = min(min(t[:max(i0, 1)]) for t in toes.values()); top = street + hi - lo
        split = sum(1 for i in range(len(rows)) if any(abs(toes[a][i] - street) < 3 and abs(toes[b][i] - top) < 3
                                                     for a, b in (("L", "R"), ("R", "L"))))
        w0, w1 = max(0, i0 - 8), min(len(rows), i1 + 4); flat = [i for i in range(len(rows)) if i < w0 or i >= w1]
        kb = ["%.0f/%.0f" % (max(knee[k][w0:w1]), max(knee[k][i] for i in flat) if flat else float("nan")) for k in "LR"]
        clips = ",".join(sorted({r[3] for r in rows}))[:30]
        print("  %-5s %-30s %4.0f cm  f%02d-%02d  %5.1f  %2d  %s  %s" % (tag, clips, hi - lo, i0, i1,
              min(min(t) for t in toes.values()) - street, split, kb[0], kb[1]))

if __name__ == "__main__":
    main()
