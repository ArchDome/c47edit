"""Benchmark: can this PC run more headless games at once (C47_SLOTS), and can the RUN_ALONE = "timing" tests share
the machine (C47_GATES=1)? Runs a fixed set of tests through tests/run_all.py (this PC only, C47_REMOTE=0) several
times per setting and reports wall time and flake rate (FLAKY = failed under load, passed alone; FAIL = failed both).

python re/slot_bench.py [--slots 4 6 8] [--rounds 3] [--gates] [--tests name ...]
  --gates   also time the "timing" tests run in the parallel batch (C47_GATES=1) vs. one at a time (default)
ONLY when no other session runs games (the coordinator says the slots are free): every other checkout's games use
4 slots, so a run at C47_SLOTS=8 next to them would put 12 games on the machine.
Results: printed + tools/test-results/slot_bench.json. A setting is safe when its flake rate is no higher than at 4.
"""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
OUT = os.path.join(TOOLS, "test-results", "slot_bench.json")
# lockstep game tests, not RUN_ALONE, that passed in clean full runs (a mix of levels, plugins and lengths)
DEFAULT = ["lockstep", "free_look", "camera_modes", "mouse_look", "enforcer", "escort", "fence", "dinner_paths",
           "fast_forward", "damage", "ctx_wheel", "focus_grab", "fp_third_person", "anisotropy",
           "action_keys", "camera_keys", "scope_zoom", "body_blame"]   # (names are substrings: "enforcer" = 2 tests)

def opt_list(name, default):
    if name not in sys.argv: return default
    i = sys.argv.index(name) + 1; out = []
    while i < len(sys.argv) and not sys.argv[i].startswith("--"): out.append(sys.argv[i]); i += 1
    return out

def run(names, env_extra):
    env = dict(os.environ, C47_REMOTE="0", **env_extra)
    t0 = time.time()
    subprocess.run([sys.executable, os.path.join("tests", "run_all.py")] + names, cwd=TOOLS, env=env,
                   capture_output=True, text=True)
    dt = time.time() - t0
    rows = open(os.path.join(TOOLS, "test-results", "last_run_some.txt"), encoding="utf-8").read().splitlines()
    st = {}
    for l in rows:
        m = re.match(r"(PASS|FLAKY|FAIL)\s+[\d.]+ s\s+\S+\s+(\S+)", l)
        if m: st[os.path.basename(m.group(2))] = m.group(1)
    return dt, st

def main():
    slots = [int(x) for x in opt_list("--slots", ["4", "6", "8"])]
    rounds = int(opt_list("--rounds", ["3"])[0])
    names = opt_list("--tests", DEFAULT)
    settings = [("slots=%d" % n, names, {"C47_SLOTS": str(n)}) for n in slots]
    if "--gates" in sys.argv:
        import glob
        timing = [os.path.basename(f)[5:-3] for f in glob.glob(os.path.join(TOOLS, "tests", "test_*.py"))
                  if 'RUN_ALONE = "timing"' in open(f, encoding="utf-8").read()]
        settings += [("timing alone", names + timing, {"C47_SLOTS": "4"}),
                     ("timing gated", names + timing, {"C47_SLOTS": "4", "C47_GATES": "1"})]
    res = []
    for label, tests, env in settings:
        for r in range(rounds):
            dt, st = run(tests, env)
            bad = {k: v for k, v in st.items() if v != "PASS"}
            res.append({"setting": label, "round": r + 1, "secs": round(dt), "tests": len(st), "not_pass": bad})
            print("%-14s round %d: %5.0f s, %d tests, %d not PASS %s" % (label, r + 1, dt, len(st), len(bad),
                  " ".join("%s=%s" % kv for kv in sorted(bad.items()))), flush=True)
    print()
    for label, _, _ in settings:
        rs = [x for x in res if x["setting"] == label]
        n = sum(x["tests"] for x in rs); f = sum(len(x["not_pass"]) for x in rs)
        print("%-14s mean %5.0f s  flake rate %d/%d = %.1f%%" % (label, sum(x["secs"] for x in rs) / len(rs), f, n,
                                                               100.0 * f / max(1, n)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1)

if __name__ == "__main__":
    main()
