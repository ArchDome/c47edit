"""Automated headless test: in game, the side steps play the clip they were given (walk-compare.md section 4).

Strafe RIGHT used to pop: 47's feet hung and then swung forward in ~3 frames (worst one-frame ankle step 27 cm, 2.4x the
clip's, mean pose error 11.6 cm against the clip) while strafe LEFT followed its clip (2.9 cm / 11 cm).
For A, D and the Contracts sneak clips (W, S, W+A, W+D; always since 2026-12-21, was --sneak for W+D only) it records 47's pose every frame (tools/capture_bvh.py, 30 fps
lockstep, the crouch-ported C1_4 with the worktree's c47turn + c47menu), reads the clip each one plays from the level's
Pack.ANM (tools/anm_bvh.py) and judges, with tools/walk_gifs.pose_error: mean joint error <= MAX_ERR cm and the worst
one-frame ankle step <= MAX_STEP cm (the clips' own worst is 11 cm). Prints the numbers. exit 0 = pass
"""
import os, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_walk_feet as W
import anm_decode as A, anm_bvh as B
import walk_gifs as G

RUN_ALONE = False     # lockstep, own plugin folder and level copy, keys posted to its own window, nothing shared (12-24)
MUTATE = [("ini", "c47turn", "Move", "SneakLegs", "0"),    # engine leg IK on the Contracts sneak: feet 4-10 cm back, pose 6-7.5 cm
          ("ini", "c47turn", "Move", "StrafeRightClip", "2")]   # the old mirrored strafe right (popped: 27 cm ankle step, lib.rs WALK_SRC)
MAX_ERR, MAX_STEP = 5.0, 16.0
# the clips the shipped c47turn.ini plays (pace fix 2026-12-20: [Move] StrafeLeftClip / StrafeRightClip = 0, C47's own
# side steps; SneakFwdRightClip = 1, Contracts' own W+D). Before: RR_Walk_Strafe_Left / RR_Walk_Strafe_Right_Mir and
# RR_Sneak_Fwd45_Right_Mir (the mirrors popped: 27 / 42 cm). Same limits for the new clips.
# Strafe right since 2026-12-21: StrafeRightClip = 3, C47's Walk_Right started on its other foot (RR_Walk_Right_Shift,
# tools/anm_crouch_port.py OWN_SHIFTED): the stock start slid the leading foot (test_walk_feet strafe_r).
CASES = [("strafe_l", "Walk_Left"), ("strafe_r", "RR_Walk_Right_Shift")]
# Sneak (movement plan step 4, [Move] SneakLegs=1: the clip's own legs, no leg IK): pose 0.6-0.9 cm (was 6.1-7.5 with the IK).
CASES_SNEAK = [("sneak", "RR_Sneak_Forward"), ("sneak_back", "RR_Sneak_Backward"), ("sneak_dl", "RR_Sneak_Fwd45_Left"),
               ("sneak_dr", "RR_Sneak_Fwd45_Right")]


def main():
    cases = CASES + CASES_SNEAK
    rel = W.ported_level(); W.ported_level = lambda: rel
    z = zipfile.ZipFile(os.path.join(headless.GAME, rel))
    anm = A.Anm(z.read([n for n in z.namelist() if n.lower().endswith("pack.anm")][0]))
    recs = dict(anm.records(0)); out = tempfile.mkdtemp(prefix="strafe_pose_", dir=os.path.join(TOOLS, "test-results"))
    for _, clip in cases: B.export_clip(anm, 0, clip, recs[clip], out)
    import capture_bvh
    sys.argv = ["capture_bvh.py"] + [c[0] for c in cases] + ["--out", out]
    capture_bvh.main()
    ok = True
    for scen, clip in cases:
        err, step = G.pose_error(os.path.join(out, scen + ".bvh"), os.path.join(out, clip + ".bvh"))
        good = err <= MAX_ERR and step <= MAX_STEP; ok &= good
        print("%-9s plays %-26s mean joint error %5.1f cm (max %.1f), worst one-frame ankle step %5.1f cm (max %.1f): %s"
              % (scen, clip, err, MAX_ERR, step, MAX_STEP, "ok" if good else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
