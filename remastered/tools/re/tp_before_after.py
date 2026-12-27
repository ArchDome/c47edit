"""Part 1 before/after: the same test set through run_all with C47_ALONE_LAPTOP=0 (before: RUN_ALONE only on the PC)
and default (after: laptop as a second alone lane), in ABBA order. argv[1] = tools dir, argv[2] = output log."""
import os, re, subprocess, sys, time
TOOLS, LOG = sys.argv[1], sys.argv[2]
ALONE = ["elevator_no_save", "playtest_level_label", "fp_always_aim", "saves_ragdoll", "saves_ammo", "second_wind",
         "first_shot", "rating_load_rider", "death_no_save", "saves_scene"]
NORMAL = ["throw_arc", "knife_damage", "elevator_sill", "tzun_disguise", "suspicion_gates", "doors_stay_open"]
ORDER = (sys.argv[3] if len(sys.argv) > 3 else "BAAB")
def log(s):
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(s + "\n")
for k in ORDER:
    env = dict(os.environ, C47_LOW_PRIO="1")
    env["C47_ALONE_LAPTOP"] = "0" if k == "B" else "1"
    t0 = time.time()
    r = subprocess.run([sys.executable, os.path.join("tests", "run_all.py")] + ALONE + NORMAL + ["--verbose"], cwd=TOOLS,
                       env=env, capture_output=True, text=True)
    dt = time.time() - t0
    rows = [l for l in r.stdout.splitlines() if re.match(r"(PASS|FLAKY|FAIL|FAIL\(log\)|NORUN|CUT)\s", l)]
    summ = [l for l in r.stdout.splitlines() if " passed in " in l]
    log("%s %s  %s wall %.0f s  rc %d  | %s" % (time.strftime("%H:%M"), k, "before" if k == "B" else "after ", dt,
                                              r.returncode, summ[-1] if summ else r.stdout[-300:]))
    for l in rows: log("    " + l[:150])
