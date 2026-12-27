"""Part 3 proof: the candidates already flipped in the worktree (RUN_ALONE = False or "timing") run through run_all on
this PC (C47_REMOTE=0, C47_GATES=1) together with normal parallel tests, N rounds. Logs every row of every round.
argv: tools dir, log path, rounds."""
import os, re, subprocess, sys, time
TOOLS, LOG, ROUNDS = sys.argv[1], sys.argv[2], int(sys.argv[3])
CAND = ["camera_unlock_key", "caps_run", "crouch_toggle", "side_step", "stairs_walk", "crouch_pose", "strafe_pose",
        "controller_map", "pad_slowmo"]
FILL = ["throw_arc", "knife_damage", "elevator_sill", "suspicion_gates", "doors_stay_open", "lockstep", "free_look"]
def log(s):
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(s + "\n")
for r in range(ROUNDS):
    env = dict(os.environ, C47_LOW_PRIO="1", C47_REMOTE="0", C47_GATES="1")
    t0 = time.time()
    p = subprocess.run([sys.executable, os.path.join("tests", "run_all.py")] + CAND + FILL + ["--verbose"], cwd=TOOLS,
                       env=env, capture_output=True, text=True)
    summ = [l for l in p.stdout.splitlines() if " passed in " in l]
    log("%s round %d wall %.0f s rc %d | %s" % (time.strftime("%H:%M"), r + 1, time.time() - t0, p.returncode,
                                              summ[-1] if summ else p.stdout[-300:]))
    for l in p.stdout.splitlines():
        if re.match(r"(PASS|FLAKY|FAIL|FAIL\(log\)|NORUN|CUT)\s", l): log("    " + l[:160])
