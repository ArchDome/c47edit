"""Automated headless test: in game, the side steps play the clip they were given (walk-compare.md section 4).

Strafe RIGHT used to pop: 47's feet hung and then swung forward in ~3 frames (worst one-frame ankle step 27 cm, 2.4x the
clip's, mean pose error 11.6 cm against the clip) while strafe LEFT followed its clip (2.9 cm / 11 cm).
For A, D (and the mirrored sneak W+D with --sneak) it records 47's pose every frame (tools/capture_bvh.py, 30 fps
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

RUN_ALONE = True
MAX_ERR, MAX_STEP = 5.0, 16.0
CASES = [("strafe_l", "RR_Walk_Strafe_Left"), ("strafe_r", "RR_Walk_Strafe_Right_Mir")]
CASES_SNEAK = [("sneak_dr", "RR_Sneak_Fwd45_Right_Mir")]


def main():
    cases = CASES + (CASES_SNEAK if "--sneak" in sys.argv else [])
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
