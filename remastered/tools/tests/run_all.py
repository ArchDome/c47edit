"""Run every headless test in tools/tests in parallel (each uses its own private level copy) and summarise.
Tests with a line `RUN_ALONE = True` run afterwards, one at a time (menu-click tests that can't share
the machine).

python tests/run_all.py [name ...] [--compile] [--smoke]
  name       only the tests whose file name contains one of these (e.g. `run_all.py free_look garrote` runs
             test_free_look, test_garrote_*). Sessions run just what their change touches; the FULL suite runs once,
             at ship (AGENTS.md: the machine's game slots are the bottleneck).
  --compile  also run re/compile_check.py all
  --smoke    also run re/smoke.py all --secs 30 --lock (lockstep, uncapped) with mod/assets/plugins/*.asi loaded
"""
import glob, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)

TIMEOUT = int(os.environ.get("C47_TEST_TIMEOUT", "900"))      # per test: a hung game must not block a whole ship

def run(cmd):
    t0 = time.time()
    env = dict(os.environ); env.setdefault("C47_CRASHLOG", "1")        # a game that dies reports where (headless)
    p = subprocess.Popen([sys.executable] + cmd, cwd=TOOLS, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    try:
        so, _ = p.communicate(timeout=TIMEOUT); rc = p.returncode
    except subprocess.TimeoutExpired:
        # end only this hung TEST process (no taskkill): its headless games sit in a job object that closes with it
        p.kill()
        so, _ = p.communicate(); rc = 124
        so = (so or "") + "\nTIMEOUT after %d s (hung test ended)" % TIMEOUT
    out = (so or "").strip().splitlines()
    return cmd, rc, time.time() - t0, out

def main():
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    names = [a.lower().replace(".py", "") for a in sys.argv[1:] if not a.startswith("--")]
    if names:
        files = [f for f in files if any(n in os.path.basename(f).lower() for n in names)]
        if not files: sys.exit("no test matches %s" % " ".join(names))
    alone =[f for f in files
             if any(l.startswith("RUN_ALONE = True") for l in open(f, encoding="utf-8").read().splitlines())]
    jobs = [[os.path.relpath(p, TOOLS)] for p in files if p not in alone]
    if "--compile" in sys.argv: jobs.append([os.path.join("re", "compile_check.py"), "all", "--jobs", "4"])
    if "--smoke" in sys.argv:                  # with the shipped plugins loaded, like an install with the ASI loader
        asis = sorted(glob.glob(os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "*.asi")))
        jobs.append([os.path.join("re", "smoke.py"), "all", "--secs", "30", "--lock", "--jobs", "4", "--cmd", "god 1"]
                    + [x for a in asis for x in ("--plugin", a)])
    t0 = time.time()
    res = []
    if jobs:
        with ThreadPoolExecutor(len(jobs)) as ex:
            res = list(ex.map(run, jobs))
    res += [run([os.path.relpath(p, TOOLS)]) for p in alone]           # then the RUN_ALONE tests, one at a time
    # a failure under the full parallel load gets one re-run on its own: passing then = FLAKY (reported, not fatal);
    # failing again = a real FAIL. Several agents share this machine's game slots, so load flakes happen.
    final = []
    for cmd, rc, dt, out in res:
        if rc != 0:
            # the whole output of the failed run, for diagnosis (the summary line keeps only its last line)
            try:
                os.makedirs(os.path.join(TOOLS, "test-results", "failed"), exist_ok=True)
                with open(os.path.join(TOOLS, "test-results", "failed", os.path.basename(cmd[-1]).replace(".py", ".txt")),
                          "w", encoding="utf-8") as f: f.write("\n".join(out) + "\n")
            except OSError: pass
            cmd2, rc2, dt2, out2 = run(cmd)
            crashes = [l for l in out if l.startswith("CRASHLOG")][:1]
            if rc2 == 0: final.append((cmd, "FLAKY", dt + dt2, out + ["(failed under load, passed alone: " + (out[-1] if out else "")
                                                                        + (" | " + crashes[0] if crashes else "") + ")"]))
            else: final.append((cmd, "FAIL", dt + dt2, out2))
        else: final.append((cmd, "PASS", dt, out))
    fails = 0; lines = []
    for cmd, st, dt, out in final:
        fails += st == "FAIL"
        lines.append("%-5s %5.1f s  %s  | %s" % (st, dt, " ".join(cmd), out[-1] if out else ""))
        if st == "FAIL": lines.append("      " + "\n      ".join([l for l in out if l.startswith("CRASHLOG")][:1] + out[-8:]))
    flaky = sum(st == "FLAKY" for _, st, _, _ in final)
    if flaky: lines.append("%d flaky (passed when re-run alone)" % flaky)
    lines.append("%d of %d passed in %.0f s" % (len(res) - fails, len(res), time.time() - t0))
    print("\n".join(lines))
    # also on disk: a piped / backgrounded run (| tail) otherwise loses the FAIL lines and the exit code
    name = "last_run_wide.txt" if os.environ.get("C47_WIDE") == "1" else "last_run.txt"
    if names: name = name.replace("last_run", "last_run_some")         # a partial run never stands in for the full one
    try:
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        with open(os.path.join(TOOLS, "test-results", name), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")
    except OSError: pass
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
