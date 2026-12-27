"""Test: walking sideways (A or D alone) 47 SIDE-STEPS - the feet alternate and never cross (owner, playtest 022 front
view of the strafe: "both legs appear to move together, almost on top of each other ... a little hop with both legs").
Every stock and Contracts side-walk clip is a crossover walk (hips turned 35-90 deg, the trailing foot passes 45-64 cm
across the leading one); c47turn [Move] SideStep=1 plays the generated RR_SideStep_* (tools/anm_sidestep.py) instead.

The crouch-ported C1_4 street (tools/anm_crouch_port.py builds the RR_ clips, the side-steps among them, as the
installer does), c47turn + c47menu with the shipped ini lines, lockstep at 60 fps (`--fps N`). For D, then A, held 3 s
(after 0.8 s to settle), every frame it reads 47's pose (model space: x = his left, y up, -z ahead):
  1. never crossing: the left foot (bone 23) stays at least MIN_GAP cm to the left of the right foot (bone 27)
  2. alternating: a foot is "up" while its ankle is more than LIFT cm above its lowest; the lifts go left, right, left,
     right ... (never the same foot twice in a row), at least 4 of them, and both feet are up together on at most 3 %
     of the frames (no hop)
  3. he moves sideways at 60-130 cm/s (SideStepSpeed 110 = ~110 cm/s)
  4. evenly: never more than MAX_JUMP cm in one frame (no saw-tooth)
`--stock`: no mod plugins (C47's own Walk_Right / Left) - expected FAIL on 1.   `--nosidestep`: [Move] SideStep=0
(Contracts' strafe left, its mirror right) - expected FAIL on 1. Without it the test sets SideStep=1 (off by default
since 023).   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_fp_jitter import arg, plugin_set
from test_walk_feet import ported_level

RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
MUTATE = [("ini", "c47turn", "Move", "SideStep", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # = its --nosidestep
MIN_GAP = 10.0       # cm: the standing stance is ~21 cm between the ankles
LIFT = 2.5           # cm
MAX_JUMP = 12.0      # cm in one frame (the engine moves him at 30 Hz: ~6 cm a step at most; a real side-step clip made
                     # its walk logic move him in a saw-tooth, 33 cm at once)


def main():
    stock = "--stock" in sys.argv; fps = int(arg("--fps", "60"))
    plugins, tmp = ([], None) if stock else plugin_set(None)
    if tmp:   # SideStep is off by default since 023 (StrafeRight=1, the mirrored strafe left): this tests SideStep=1
        ini = os.path.join(tmp, "c47turn.ini")
        lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        if "[Move]" not in lines: lines.append("[Move]")
        lines = [l for l in lines if not l.startswith("SideStep=")]
        lines.insert(lines.index("[Move]") + 1, "SideStep=%d" % ("--nosidestep" not in sys.argv))
        open(ini, "w").write("\n".join(lines) + "\n")
    g = headless.Game(ported_level(), lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"], plugins=plugins)
    res = []
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        h = g.hero(); m0 = g.p.read(h + 0x8c4, 36); p0 = g.hero_pos()
        def home():
            bm = g.remote.alloc(m0 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", p0[0], p0[1] + 10.0, p0[2]) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.step(20)
        def pose():
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            return struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
        home(); g.advance(0.5)
        dump = "--dump" in sys.argv and plugins
        if dump:
            from pe_util import Bin
            cb = Bin(g.plugins[0]); cbase = g.p.modules()["c47turn.asi"] - cb.base
            ss = lambda: struct.unpack("<I3f", g.p.read(cbase + cb.exports["c47turn_sidestep"], 16))
        p = pose(); stand = p[12 * 23] - p[12 * 27]
        print("standing: left ankle %.1f cm left of the right one (model x)" % stand)
        for tag, key in (("strafe_r", "right"), ("strafe_l", "left")):
            home(); g.advance(0.5)
            g.key_down(key); g.advance(0.8)
            a = g.hero_pos(); rows = []; r2 = struct.unpack("<9f", m0)[6:9]; lats = [0.0]
            for _ in range(3 * fps):
                g.step(1); w = g.hero_pos(); lats.append(sum((w[i] - a[i]) * r2[i] for i in range(3))); p = pose(); rows.append((p[12 * 23] - p[12 * 27], p[12 * 23 + 1], p[12 * 27 + 1]))
                if dump:
                    lat = lats[-1]
                    print("  %6.1f  L %6.1f  R %6.1f  Bip %6.1f %6.1f  G %6.1f %6.1f  lat %7.1f  ss %d %.2f %.2f %.0f"
                          % (rows[-1] + (p[12], p[13], p[0], p[1], lat) + ss()))
            b = g.hero_pos(); g.key_up(key); g.advance(0.8)
            speed = math.hypot(b[0] - a[0], b[2] - a[2]) / 3.0
            gap = min(r[0] for r in rows)
            lo = (min(r[1] for r in rows), min(r[2] for r in rows))
            up = [(r[1] - lo[0] > LIFT, r[2] - lo[1] > LIFT) for r in rows]
            lifts = []
            for i in range(1, len(up)):
                for k, nm in ((0, "L"), (1, "R")):
                    if up[i][k] and not up[i - 1][k]: lifts.append(nm)
            both = sum(1 for u in up if u[0] and u[1]) / len(up)
            alt = all(lifts[i] != lifts[i - 1] for i in range(1, len(lifts)))
            jump = max(abs(lats[i + 1] - lats[i]) for i in range(len(lats) - 1))
            ok4 = jump <= MAX_JUMP
            ok1 = gap >= MIN_GAP; ok2 = alt and len(lifts) >= 4 and both <= 0.03; ok3 = 60 <= speed <= 130
            print("%s: closest the feet came (left - right, model x) %.1f cm: %s | lifts %s, both up %.1f %% of frames: %s"
                  " | %.0f cm/s: %s | biggest move in a frame %.1f cm: %s" % (tag, gap, "ok" if ok1 else "CROSSING",
                  "".join(lifts), both * 100, "ok" if ok2 else "NOT ALTERNATING", speed, "ok" if ok3 else "SPEED",
                  jump, "ok" if ok4 else "JUMPS"))
            res.append(ok1 and ok2 and ok3 and ok4)
    finally:
        g.close()
    ok = all(res) and len(res) == 2 and stand > 0
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
