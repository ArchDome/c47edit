"""Run every headless test in tools/tests in parallel (each uses its own private level copy) and summarise.
Tests with a line `RUN_ALONE = True` run afterwards, one at a time (none at the moment; for tests that can't share
the machine).

python tests/run_all.py [--compile] [--smoke]
  --compile  also run re/compile_check.py all
  --smoke    also run re/smoke.py all --secs 30 --lock (lockstep, uncapped) with mod/assets/plugins/*.asi loaded
"""
import glob, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)

def run(cmd):
    t0 = time.time()
    r = subprocess.run([sys.executable] + cmd, cwd=TOOLS, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    return cmd, r.returncode, time.time() - t0, out

def main():
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    alone = [f for f in files
             if any(l.startswith("RUN_ALONE = True") for l in open(f, encoding="utf-8").read().splitlines())]
    jobs = [[os.path.relpath(p, TOOLS)] for p in files if p not in alone]
    if "--compile" in sys.argv: jobs.append([os.path.join("re", "compile_check.py"), "all", "--jobs", "4"])
    if "--smoke" in sys.argv:                  # with the shipped plugins loaded, like an install with the ASI loader
        asis = sorted(glob.glob(os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "*.asi")))
        jobs.append([os.path.join("re", "smoke.py"), "all", "--secs", "30", "--lock", "--jobs", "4", "--cmd", "god 1"]
                    + [x for a in asis for x in ("--plugin", a)])
    t0 = time.time()
    with ThreadPoolExecutor(len(jobs)) as ex:
        res = list(ex.map(run, jobs))
    res += [run([os.path.relpath(p, TOOLS)]) for p in alone]           # then the RUN_ALONE tests, one at a time
    fails = 0
    for cmd, rc, dt, out in res:
        fails += rc != 0
        print("%-4s %5.1f s  %s  | %s" % ("PASS" if rc == 0 else "FAIL", dt, " ".join(cmd), out[-1] if out else ""))
        if rc != 0: print("      " + "\n      ".join(out[-8:]))
    print("%d of %d passed in %.0f s" % (len(res) - fails, len(res), time.time() - t0))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
