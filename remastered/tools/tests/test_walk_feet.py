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
`--ported`: the crouch-ported C1_4 (Contracts' RR_* clips, as the playtest builds have them; else C47's own clips).
Phases: straight, diagonal (W+A), turning, strafe_l (A), strafe_r (D); `--crouch` adds crouch_w / wa / wd / s / a / d
(Ctrl held; the toe pop - largest one-frame toe jump / its 95th percentile - is printed only; body speed evenness
isn't judged there: the crouch clips lurch);
`--sneak` adds sneak_wa / sneak_wd (Space toggled; W+D = the mirrored W+A with [Move] SneakFwdRight=1).
`--only a,b` runs those only.
`--norecalc`: [Move] SlotRecalc=0 (before the strafe fix).  `--crouchdata`: no-op kept for old command lines (CrouchClipData is on by default); `--nocrouchdata` = 0.
`--build DIR`: c47menu + c47turn from DIR (bisect).  `--csv PATH`: every frame.  `--stats`: print only.
`--stock`: no plugins (the engine as it is, for comparison).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import arg, plugin_set

RUN_ALONE = True
TOES = (("LToe", 24), ("RToe", 28))
MAX_SLIDE_STEP = 0.6    # cm per frame a planted toe may move in the world (165 fps)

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
    if tmp and "--nosneakmirror" in sys.argv:                     # [Move] SneakFwdRight=0: Contracts' own W+D sneak
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "SneakFwdRight=0")
        open(ini, "w").write(chr(10).join(lines) + chr(10))
    if tmp and "--crouchsteps" in sys.argv:                     # [Move] CrouchSteps=1: the crouch slots get step lengths scaled to the crouch clip (default off)
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "CrouchSteps=1")
        open(ini, "w").write("\n".join(lines) + "\n")
    if tmp and "--norecalc" in sys.argv:                          # [Move] SlotRecalc=0: the swapped clips keep the stock step data
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines.insert(lines.index("[Move]") + 1, "SlotRecalc=0")
        open(ini, "w").write("\n".join(lines) + "\n")
    g = headless.Game(ported_level() if "--ported" in sys.argv else "C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins)   # open street
    out = []; ok = False; res = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        def home():                                              # back to his start (as test_sprint_omni)
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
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
                  ("sneak_wa", ("forward", "left"), 0), ("sneak_wd", ("forward", "right"), 0))   # Space toggled (owner 023)
        CROUCH_PHASES = [t for t, _, _ in phases if t.startswith("crouch")]
        only = arg("--only")
        for tag, keys, dx in phases:
            if only and tag not in only.split(","): continue
            if not only and tag in CROUCH_PHASES and "--crouch" not in sys.argv: continue
            if not only and tag.startswith("sneak") and "--sneak" not in sys.argv: continue
            home(); g.advance(0.5)
            if tag.startswith("sneak"): g.press("sneak"); g.advance(0.5)
            for k in keys: g.key_down(k)
            g.advance(2.0 if tag in CROUCH_PHASES else 0.8)       # crouch: past the first cycle (1.5 s; its start-up blend is apart)
            rows = []
            # sneak: 2.5 s (at its pace W+D reaches a 14 cm kerb at ~2.8 s - the step up jerks the feet, not the clip)
            for _ in range(int((2.5 if tag.startswith("sneak") else 3) * fps)):
                if dx: u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (cx + dx))
                rows.append(frame())
            for k in keys: g.key_up(k)
            g.advance(1.0)
            if tag.startswith("sneak"): g.press("sneak"); g.advance(0.5)
            for i, r in enumerate(rows):
                out.append((tag, i, *r[2], *r[3], *[r[0][12 * b + k] for _, b in TOES + (("Ground", 0), ("Bip01", 1), ("Head", 6))
                                                     for k in range(3)], *r[1]))
            gs = [math.hypot(rows[i][2][0] - rows[i - 1][2][0], rows[i][2][2] - rows[i - 1][2][2]) for i in range(1, len(rows))]
            ls = [math.hypot(rows[i][3][0] - rows[i - 1][3][0], rows[i][3][2] - rows[i - 1][3][2]) for i in range(1, len(rows))]
            med, p95, n = slide(rows, 2); lmed, lp95, _ = slide(rows, 3)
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
            good = med < 0.2 and p95 < MAX_SLIDE_STEP and (gsd < 0.15 or tag in CROUCH_PHASES)
            # Side steps are judged only on --ported (Contracts' RR side steps, what the playtest builds play). The TEST
            # C1_4 has C47's own side steps: its strafe-right slides 0.91 cm a frame (95 %) with NO plugins too
            # (--stock, 2026-12-10) - the stock clip, not this mod; printed, not judged.
            # sneak_wa = Contracts' own W+A, the baseline the mirrored W+D copies (owner 023): it slides a little itself
            # (95 % 0.69 cm a frame, 2026-12-10) - printed, not judged; sneak_wd (the mirror) is judged
            if tag == "sneak_wa" and not good:
                print("      sneak_wa: Contracts' own forward-left sneak (the baseline) - not judged")
                good = True
            if tag.startswith("strafe") and "--ported" not in sys.argv and not good:
                print("      %s: C47's stock side step (no RR clips in this level) - not judged; run --ported" % tag)
                good = True
            print("      %s: toe pop %.1f x the 95%% step, lowest toes L %.1f R %.1f (model y)" % (tag, pop, low[0], low[1]))
            print("%-5s %d frames: planted toe slide median %.2f / 95%% %.2f cm a frame (%d stance frames; on the logic position it "
                  "would be %.2f / %.2f); body (geometry) step %.2f cm, rel sd %.3f; 47's logic moved on %d of %d frames: %s"
                  % (tag, len(rows), med, p95, n, lmed, lp95, gm, gsd, sum(1 for x in ls if x > 0.01), len(ls), "ok" if good else "SLIDE"))
            res.append(good)
        ok = all(res) or stats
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
