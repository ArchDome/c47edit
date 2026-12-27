"""Automated headless test: 47's planted foot stays on the floor spot while he walks in third person, at a real frame
rate (owner playtest 009: "walking looks very janky when zoomed out, something about 47's foot placement").

C1_4 street (47 put back at his start before each walk), the default third-person view, lockstep at 165 fps (`--fps N`). Every frame it reads 47's pose array (the per-frame
deform's bone table: skin = [hero+0x1f6], pose = [skin+0x18], 12 floats a bone: model-space translation + 3x3; bones
in the Pack.ANM order: 23 LFoot, 24 LToe, 27 RFoot, 28 RToe), his matrix (hero+0x8c4) and both of his positions
(the geometry's [hero+0x44]+8 and the logic's hero+0x8e8), and puts the toes into the world.
While a toe is planted (within 2 cm of its lowest point of the walk cycle) its world position must not move: scored by
the toe's world step per frame during stance (slide: median and 95th percentile), and the drawn body's (geometry
position's) speed per frame must be even, for the camera distances V close / far. A toe that slides back smoothly for a
few frames and jumps forward once per logic tick is the jank.
The gate (2026-12-21, movement plan step 5): by default it measures what the player gets - the crouch-ported C1_4
(Contracts' RR_* clips, as the playtest builds have them) with the shipped inis - and EVERY phase it measures is judged:
planted-toe slide median < 0.2 and 95 % < MAX_SLIDE_STEP (0.6 cm a frame), body speed even (rel sd < 0.15; not for
crouch: the crouch clips lurch), and enough stance frames. No phase is exempt any more (before: strafes on C47's own
clips and sneak_wa were "printed, not judged", and run_all ran only 5 phases on the unported level).
Main 2026-12-21 (3 runs, identical to 0.01): all 13 phases then ok (15 with sneak_w / sneak_s since step 4) - the slides once known (strafe_r 0.91-0.95, crouch_w /
wa / wd / s 0.77-1.50) are gone with StrafeRightClip=3 and CrouchLegs=1; closest to the limits: sneak_wa 95 % 0.59,
crouch_d 0.56 (max 0.6), straight rel sd 0.136 (max 0.15). The limits are the old ones, not loosened.
Phases: straight, diagonal (W+A), turning, strafe_l (A), strafe_r (D), crouch_w / wa / wd / s / a / d (Ctrl held; the toe
pop - largest one-frame toe jump / its 95th percentile - is printed only), sneak_wa / sneak_wd / sneak_w / sneak_s (Space toggled and checked: a phase that cannot sneak FAILs; W+D = Contracts'
own W+D, [Move] SneakFwdRightClip=1; [Move] SneakLegs=1 since 2026-12-21: sneak_wa 0.59 -> 0.29).
`--unported`: the TEST install's C1_4 (C47's own clips) and only the five walk phases (the old default; `--crouch` /
`--sneak` add theirs there).  `--ported`: kept for old command lines (the default now).
`--only a,b` runs those only.
`--norecalc`: [Move] SlotRecalc=0 (before the strafe fix).  `--nocrouchlegs`: [Move] CrouchLegs=0 (before the crouch kneel fix).  `--crouchdata`: no-op kept for old command lines (CrouchClipData is on by default); `--nocrouchdata` = 0.
`--build DIR`: c47menu + c47turn from DIR (bisect).  `--csv PATH`: every frame.  `--stats`: print only.
`--stock`: no plugins (the engine as it is, for comparison).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import arg, plugin_set

RUN_ALONE = True
# mutate.py: no phase has enough stance frames -> the clear FAIL (never the old IndexError); and an impossible slide limit
# + features off: [Move] CrouchLegs=0 (the engine's leg IK on the crouch walk: "knee up, feet slide") and
# StrafeRightClip=0 (C47's Walk_Right as it is: "slides its leading foot", build_mod.py's ini notes)
# Not here: [Move] CrouchKeepClip=0 (sw-movement 2026-12-22; the engine's stall swaps the crouch_d kneel for the standing
# crouch at the kerb edge, crouch_legs.rs KEEP_CLIP). `--only crouch_d` with it is red every time (95 % 0.55-0.57, 54-59
# stance frames, 4 runs; C47_MUTATE='[["ini","c47turn","Move","CrouchKeepClip","0"]]'), green with it (0.07-0.09, 660+),
# but in the FULL run the stall depends on the phases before crouch_d (main's nightly / triage FAILED, a mutate.py run
# PASSED), so as a mutate.py entry it is not reliably red.
MUTATE = [("const", "MIN_STANCE", 100000), ("const", "MAX_SLIDE_STEP", 0.0), ("ini", "c47turn", "Move", "CrouchLegs", "0"),
          ("ini", "c47turn", "Move", "StrafeRightClip", "0")]
TOES = (("LToe", 24), ("RToe", 28))
MAX_SLIDE_STEP = 0.6    # cm per frame a planted toe may move in the world (165 fps)
MIN_STANCE = 40         # stance frames a phase needs to be judged at all (a 3 s walk at 165 fps has 90-440)

def ported_level():
    """The crouch-ported private C1_4 (tools/anm_crouch_port.py: Contracts' RR_* walk / sneak / crouch clips, as in
    the playtest builds), cached like test_walk_directions --walkdirs. Returns the game-relative level path."""
    import subprocess
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(p): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1),
        depends=[src, os.path.join(TOOLS, "anm_crouch_port.py"), os.path.join(TOOLS, "anm_sidestep.py"), os.path.join(TOOLS, "anm_mirror.py")])
    return rel.replace("\\", "/")

def main():
    stock = "--stock" in sys.argv; stats = "--stats" in sys.argv
    fps = float(arg("--fps", "165")); build = arg("--build"); csv = arg("--csv")
    plugins, tmp = ([], None) if stock else plugin_set(build)
    if tmp and "--nocrouchdata" in sys.argv:                      # [Move] CrouchClipData=0 (the sneak's speed, feet sliding)
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "CrouchClipData=0")
        open(ini, "w").write("\n".join(lines) + "\n")
    if tmp and "--nosneakmirror" in sys.argv:                     # [Move] SneakFwdRightClip=1: Contracts' own W+D sneak (the default since 2026-12-20)
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "SneakFwdRightClip=1")
        open(ini, "w").write(chr(10).join(lines) + chr(10))
    if tmp and "--crouchsteps" in sys.argv:                     # [Move] CrouchSteps=1: the crouch slots get step lengths scaled to the crouch clip (default off)
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "CrouchSteps=1")
        open(ini, "w").write("\n".join(lines) + "\n")
    if tmp and "--nocrouchlegs" in sys.argv:                      # [Move] CrouchLegs=0: the engine's leg IK on the crouch walk (before the kneel fix)
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "CrouchLegs=0")
        open(ini, "w").write("\n".join(lines) + "\n")
    if tmp and "--norecalc" in sys.argv:                          # [Move] SlotRecalc=0: the swapped clips keep the stock step data
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "SlotRecalc=0")
        open(ini, "w").write("\n".join(lines) + "\n")
    ported = "--unported" not in sys.argv
    g = headless.Game(ported_level() if ported else "C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)   # open street
    out = []; ok = False; res = []; nostance = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        def home(off=(0.0, 0.0)):                                # back to his start (as test_sprint_omni), off = x, z from it
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0] + off[0], p0[1] + 10.0, p0[2] + off[1]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def sneak(want):
            # Space toggles the sneak (state bit 0x40000 at hero+0x3034). Pressed blind it could end up the wrong way: in
            # the full --sneak run (after the walk / strafe phases) every "sneak_*" phase used to WALK (body 0.94 cm a
            # frame = 155 cm/s, the same numbers with [Move] SneakLegs 0 or 1; 2026-12-21) - only --only runs sneaked.
            # The first Space after the walk phases is ignored now and then (4 presses 0.5 s apart all missed; after the next
            # home() one press took): retry after another home().
            for i in range(12):
                if bool(g.p.u32(h + 0x3034) & 0x40000) == want: return True
                if i and i % 4 == 0: home(); g.advance(1.0)
                g.press("sneak"); g.advance(0.5)
            return bool(g.p.u32(h + 0x3034) & 0x40000) == want
        def frame():
            g.p.write(g._vdt, struct.pack("<d", 1.0 / fps)); g.step(1)
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pose = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36))
            geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12)); lg = struct.unpack("<3f", g.p.read(h + 0x8e8, 12))
            return pose, m, geo, lg
        def world(p, m, f):
            # measured on stock (tasks/notes/fp-walk.md): model -z = his walking direction = world -row0, so model z -> row0,
            # model x -> row2 (a planted toe then stays within 0.02 cm a frame on the geometry position)
            return (p[0] + f[2] * m[0] + f[0] * m[6], p[2] + f[2] * m[2] + f[0] * m[8])
        def slide(rows, src):
            steps = []
            for name, b in TOES:
                ys = [r[0][12 * b + 1] for r in rows]; lo = min(ys)
                for i in range(1, len(rows)):
                    # stance = the toe is down AND moves back under him (in model space, against his own motion) at
                    # least at half his speed. Not stance: the stock clips' push-off (toe low, no longer moving back: it
                    # drags ~0.9 cm a frame for ~6 frames) and the swing foot skimming the floor forwards - the same in
                    # stock and every build
                    m = rows[i][1]; wx, wz = rows[i][2][0] - rows[i - 1][2][0], rows[i][2][2] - rows[i - 1][2][2]
                    bz, bx = wx * m[0] + wz * m[2], wx * m[6] + wz * m[8]          # his step in model space (z -> row0, x -> row2)
                    tx = rows[i][0][12 * b] - rows[i - 1][0][12 * b]; tz = rows[i][0][12 * b + 2] - rows[i - 1][0][12 * b + 2]
                    if ys[i] < lo + 2 and ys[i - 1] < lo + 2 and tx * bx + tz * bz < -0.5 * (bx * bx + bz * bz):
                        a = world(rows[i - 1][src], rows[i - 1][1], rows[i - 1][0][12 * b:12 * b + 3])
                        c = world(rows[i][src], rows[i][1], rows[i][0][12 * b:12 * b + 3])
                        steps.append(math.hypot(c[0] - a[0], c[1] - a[1]))
            steps.sort()
            if not steps: return None, None, 0       # no stance frame at all: judged FAIL below, never a crash
            return steps[len(steps) // 2], steps[int(len(steps) * 0.95)], len(steps)
        from headless import u32, wintypes, ctypes
        rc = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(rc)); cx, cy = rc.right // 2, rc.bottom // 2
        # the camera distance does not change the animation (close and far measured the same: notes), so one distance;
        # the phases are what a player does with the over-the-shoulder camera: straight, diagonal (two directional
        # clips blended), and walking while the mouse turns him (free look turns 47 to the camera every input frame)
        phases = (("straight", ("forward",), 0), ("diagonal", ("forward", "left"), 0), ("turning", ("forward",), 6),
                  ("strafe_l", ("left",), 0), ("strafe_r", ("right",), 0),         # side steps: owner 020 item 3
                  ("crouch_w", ("ctrl", "forward"), 0), ("crouch_wa", ("ctrl", "forward", "left"), 0),   # item 4 (Ctrl held:
                  ("crouch_wd", ("ctrl", "forward", "right"), 0), ("crouch_s", ("ctrl", "back"), 0),     # c47menu crouch)
                  ("crouch_a", ("ctrl", "left"), 0), ("crouch_d", ("ctrl", "right"), 0),
                  ("sneak_wa", ("forward", "left"), 0), ("sneak_wd", ("forward", "right"), 0),   # Space toggled (owner 023)
                  ("sneak_w", ("forward",), 0), ("sneak_s", ("back",), 0))   # step 4 (2026-12-21): Contracts' W / S sneak
        # strafe_r starts on the street, not on the pavement: from his start the path to the right runs along the kerb (20 cm,
        # 9 degrees off it) and 1 degree of heading decided whether he stepped off it before the measuring or rode its edge
        # for a second, one foot over the drop (95 % 0.54-0.76, 191-193 stance frames instead of 467; main 12-23 and the
        # 12-24 branch, only in the test's own order after "turning"). tasks/notes/triage-plugins-1224.md
        # 12-26: 170 further on. 47's own car (own_car_exit) stands on the road there now; he slid along its side.
        STREET = {"strafe_r": (40.0, 300.0)}
        CROUCH_PHASES = [t for t, _, _ in phases if t.startswith("crouch")]
        only = arg("--only")
        for tag, keys, dx in phases:
            if only and tag not in only.split(","): continue
            if not only and not ported and tag in CROUCH_PHASES and "--crouch" not in sys.argv: continue
            if not only and not ported and tag.startswith("sneak") and "--sneak" not in sys.argv: continue
            home(STREET.get(tag, (0.0, 0.0))); g.advance(0.5)
            if not sneak(tag.startswith("sneak")):
                print("%-5s: could not %s the sneak (Space) - FAIL" % (tag, "start" if tag.startswith("sneak") else "end"))
                res.append(False); continue
            for k in keys: g.key_down(k)
            g.advance(2.0 if tag in CROUCH_PHASES else 0.8)       # crouch: past the first cycle (1.5 s; its start-up blend is apart)
            rows = []
            # sneak: 2.5 s (at its pace W+D reaches a 14 cm kerb at ~2.8 s - the step up jerks the feet, not the clip)
            for _ in range(int((2.5 if tag.startswith("sneak") else 3) * fps)):
                if dx: u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (cx + dx))
                rows.append(frame())
            for k in keys: g.key_up(k)
            g.advance(1.0)
            for i, r in enumerate(rows):
                out.append((tag, i, *r[2], *r[3], *[r[0][12 * b + k] for _, b in TOES + (("Ground", 0), ("Bip01", 1), ("Head", 6))
                                                     for k in range(3)], *r[1]))
            gs = [math.hypot(rows[i][2][0] - rows[i - 1][2][0], rows[i][2][2] - rows[i - 1][2][2]) for i in range(1, len(rows))]
            ls = [math.hypot(rows[i][3][0] - rows[i - 1][3][0], rows[i][3][2] - rows[i - 1][3][2]) for i in range(1, len(rows))]
            med, p95, n = slide(rows, 2); lmed, lp95, _ = slide(rows, 3)
            lmed, lp95 = lmed or 0.0, lp95 or 0.0
            gm = sum(gs) / len(gs); gsd = (sum((x - gm) ** 2 for x in gs) / len(gs)) ** 0.5 / (gm or 1)
            # loop pop (item 4 "harsh loop reset"): the largest one-frame toe jump in model space against the 95th
            # percentile of all its one-frame steps (a smooth cycle stays near 1-2; a reset to frame 0 jumps)
            pops = []
            for _, b in TOES:
                st = sorted(math.dist(rows[i][0][12 * b:12 * b + 3], rows[i - 1][0][12 * b:12 * b + 3]) for i in range(1, len(rows)))
                pops.append(st[-1] / max(st[int(len(st) * 0.95)], 0.01))
            pop = max(pops)
            # crouch: the lowest toe must reach the floor in every phase (a diagonal "points one foot down")
            low = [min(r[0][12 * b + 1] for r in rows) for _, b in TOES]
            # the crouch toe "pop" (the leg IK's planted-foot snap, with and without CrouchClipData) is printed, not judged
            if n < MIN_STANCE:
                # no planted toe to judge (2026-12-21: 47 started turned 70 deg and strafed into a wall - his feet never
                # moved back under him): a clear FAIL, also with --stats and for the "not judged" phases below
                print("%-5s %d frames: only %d stance frames (min %d) - 47 did not walk here (blocked? wrong heading?): "
                      "FAIL" % (tag, len(rows), n, MIN_STANCE))
                res.append(False); nostance.append(tag); continue
            good = med < 0.2 and p95 < MAX_SLIDE_STEP and (gsd < 0.15 or tag in CROUCH_PHASES)
            # every phase is judged (2026-12-21): strafe_r = C47's own Walk_Right (shipped StrafeRightClip=3) slides with
            # no plugins too (--stock 0.91, 2026-12-10) - still what the player sees, so it stays red until fixed
            ys = [r[2][1] for r in rows]
            print("      %s: toe pop %.1f x the 95%% step, lowest toes L %.1f R %.1f (model y); ground under him y %.0f .. %.0f" % (tag, pop, low[0], low[1], min(ys), max(ys)))
            print("%-5s %d frames: planted toe slide median %.2f / 95%% %.2f cm a frame (%d stance frames; on the logic position it "
                  "would be %.2f / %.2f); body (geometry) step %.2f cm, rel sd %.3f; 47's logic moved on %d of %d frames: %s"
                  % (tag, len(rows), med, p95, n, lmed, lp95, gm, gsd, sum(1 for x in ls if x > 0.01), len(ls), "ok" if good else "SLIDE"))
            res.append(good)
        ok = (all(res) or stats) and not nostance
    finally:
        g.close()
        if csv:
            with open(csv, "w") as f:
                f.write("view,frame,geo_x,geo_y,geo_z,logic_x,logic_y,logic_z,ltoe_x,ltoe_y,ltoe_z,rtoe_x,rtoe_y,rtoe_z,"
                        "ground_x,ground_y,ground_z,bip_x,bip_y,bip_z,head_x,head_y,head_z,m0,m1,m2,m3,m4,m5,m6,m7,m8\n")
                for r in out: f.write(",".join(str(x) if isinstance(x, (str, int)) else "%.3f" % x for x in r) + "\n")
        if tmp:
            import shutil; shutil.rmtree(tmp, ignore_errors=True)
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
