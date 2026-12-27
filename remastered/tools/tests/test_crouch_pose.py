"""Automated headless test: in game, the crouch-walk (Ctrl held) plays the clip it was given (walk-compare.md sections 3 / 5).

walk-compare.md found the crouch in game 12-18 cm (mean joint error) off its Contracts clip and "hips 11-17 cm high, legs
1.2-1.4x slow". Measured again here (tools/capture_bvh.py, 30 fps lockstep, the crouch-ported C1_4 with the worktree's
plugins; the clip from the level's Pack.ANM via tools/anm_bvh.py), per direction W, S, W+A, W+D (and A, D, printed):
  hips   mean height of the hips over the lower toe of each frame, game vs clip: within MAX_HIPS cm. (The 11-17 cm of the
         note was an artefact: it measured over the lowest toe of the whole capture, which includes the start-up frames and
         kerbs. Per frame the game's hips sit 0-4 cm from the clip's.)
  sync   the legs' cycle length x 47's ground speed = the distance he moves in one leg cycle; it must be the clip's root
         motion per cycle (ratio within SYNC_LO..SYNC_HI). The stock slot kept the sneak's step lengths (108 cm a
         cycle): the legs ran 1.5x too slow against the body (ratio 1.5-1.6 before, ~1.0 with [Move] CrouchSteps=1).
  pose   mean joint error (tools/walk_gifs.pose_error, hips-relative feet / calves / hands against the closest clip phase)
         <= MAX_ERR cm.
  pop    worst one-frame hips-relative ankle step <= MAX_STEP cm (movement plan step 2: with the foot IK on the kneeling
         shin popped 15-26 cm once a cycle; with [Move] CrouchLegs=1 it is 5-9 cm, with =0 up to 26).
Planted-toe slide is measured on the geometry position, which the BVH capture does not hold: run
`tools/tests/test_walk_feet.py --ported --crouch --stats [--crouchsteps]` for it.
`--steps`: [Move] CrouchSteps=1 (the slot's step lengths scaled to the crouch clip; off by default).   exit 0 = pass
"""
import os, sys, tempfile, zipfile, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_walk_feet as W
import anm_decode as A, anm_bvh as B
import walk_gifs as G

RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
MUTATE = [("ini", "c47menu", "Menu", "CrouchKey", "0"),   # Ctrl does nothing: 47 walks, the pose is far from the crouch clip
          ("ini", "c47turn", "Move", "CrouchLegs", "0")]   # engine foot IK squats the kneeling leg (pose 10-20 cm)
MAX_HIPS, SYNC_LO, SYNC_HI, MAX_ERR, MAX_STEP, SKIP = 5.0, 0.8, 1.25, 8.0, 16.0, 30
CASES = [("crouch", "RR_Crouch_Forward", True), ("crouch_back", "RR_Crouch_Backwards", True),
         ("crouch_dl", "RR_Crouch_Fwd45_Left", True), ("crouch_dr", "RR_Crouch_Fwd45_Right", True),
         ("crouch_l", "RR_Crouch_Strafe_Left", False), ("crouch_r", "RR_Crouch_Strafe_Right", False)]   # False: sync printed only


def hips_height(s, skip):
    r = s.idx("Bip01"); ks = [s.idx("LToe"), s.idx("RToe")]
    v = [f[r][1] - min(f[k][1] for k in ks) for f in s.P[skip:]]
    return sum(v) / len(v)


def ground_speed(s, skip):
    r = s.idx("Bip01"); a, b = s.P[skip][r], s.P[-1][r]
    return math.hypot(b[0] - a[0], b[2] - a[2]) / ((s.n - 1 - skip) * s.ft)


def main():
    steps = "--steps" in sys.argv
    rel = W.ported_level(); W.ported_level = lambda: rel
    z = zipfile.ZipFile(os.path.join(headless.GAME, rel))
    anm = A.Anm(z.read([n for n in z.namelist() if n.lower().endswith("pack.anm")][0]))
    recs = dict(anm.records(0)); os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    out = tempfile.mkdtemp(prefix="crouch_pose_", dir=os.path.join(TOOLS, "test-results"))
    for _, clip, _ in CASES: B.export_clip(anm, 0, clip, recs[clip], out)
    import capture_bvh
    sys.argv = ["capture_bvh.py"] + [c[0] for c in CASES] + ["--out", out] + (["--set", "Move.CrouchSteps=1"] if steps else [])
    capture_bvh.main()
    suf = "_Move_CrouchSteps1" if steps else ""
    ok = True
    for scen, clip, judged in CASES:
        s = G.Seq(os.path.join(out, scen + suf + ".bvh")); c = G.clip_seq(os.path.join(out, clip + ".bvh"))
        ch, gh = hips_height(c, 0), hips_height(s, SKIP)
        err, step = G.pose_error(os.path.join(out, scen + suf + ".bvh"), os.path.join(out, clip + ".bvh"), skip=SKIP)
        _, leg, _ = G.cycle_capture(s, SKIP, expect=c.n * c.ft / s.ft)
        clip_cycle_cm = math.hypot(*c.dc)                     # root motion of one clip cycle
        sync = leg * s.ft * ground_speed(s, SKIP) / clip_cycle_cm
        g_hips = abs(gh - ch) <= MAX_HIPS; g_sync = SYNC_LO <= sync <= SYNC_HI or not judged; g_err = err <= MAX_ERR
        g_step = step <= MAX_STEP
        ok &= g_hips and g_sync and g_err and g_step
        print("%-10s hips %5.1f vs clip %5.1f (%s) | legs x speed = %.2f clip cycles (%s%s) | mean joint error %5.1f cm (max %.1f): %s"
              " | worst ankle step %5.1f cm (max %.1f): %s"
              % (scen, gh, ch, "ok" if g_hips else "FAIL", sync, "ok" if g_sync else "FAIL", "" if judged else ", not judged",
                 err, MAX_ERR, "ok" if g_err else "FAIL", step, MAX_STEP, "ok" if g_step else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
