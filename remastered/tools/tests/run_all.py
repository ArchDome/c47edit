"""Run every headless test in tools/tests in parallel (each uses its own private level copy) and summarise.
Tests with a line `RUN_ALONE = True` run one at a time (menu-click tests that can't share the machine).

python tests/run_all.py [name ...] [--compile] [--smoke]
  name       only the tests whose file name contains one of these (e.g. `run_all.py free_look garrote` runs
             test_free_look, test_garrote_*). Sessions run just what their change touches; the FULL suite runs once,
             at ship (AGENTS.md: the machine's game slots are the bottleneck).
  --compile  also run re/compile_check.py all
  --smoke    also run re/smoke.py all --secs 30 --lock (lockstep, uncapped) with mod/assets/plugins/*.asi loaded
  --skip-unchanged  skip every test whose inputs are byte-identical to its last pass (tests/testdeps.py; passes are
             kept in test-results/pass_cache.json, at most C47_SKIP_MAX_DAYS=7 days). ship.py uses it unless --full.
Live progress: test-results/status.json (shipstatus.py).

Second machine (tools/remote.py, re/HEADLESS.md "Second machine"): when the owner's laptop answers ssh, this
checkout is synced to it first and every test that isn't RUN_ALONE (or in remote.LOCAL_ONLY) goes to whichever
machine has a free game slot - 4 here + 4 there. The RUN_ALONE tests then run here one at a time WHILE the laptop
works through the rest. The summary says where each test ran. env C47_REMOTE=0: this PC only (as before).
"""
import glob, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)

TIMEOUT = int(os.environ.get("C47_TEST_TIMEOUT", "900"))      # per test: a hung game must not block a whole ship

class Progress:
    """Live counts for test-results/status.json (shipstatus.py): running tests, done / total, last result."""
    def __init__(self, total, skipped):
        self.lock = threading.Lock(); self.running = []; self.done = 0; self.total = total
        self.counts = {"pass": 0, "fail": 0}; self.last = ""
        self._write(skipped=skipped, started=time.strftime("%Y-%m-%d %H:%M:%S"))

    def _write(self, **extra):
        try:
            import shipstatus
            used, n = shipstatus.slots_in_use()
            shipstatus.update("tests", done=self.done, total=self.total, running=list(self.running), slots_in_use=used,
                              slots=n, last=self.last, **self.counts, **extra)
        except Exception: pass

    def start(self, name):
        with self.lock: self.running.append(name)
        self._write()

    def drop(self, name):
        with self.lock:
            if name in self.running: self.running.remove(name)

    def end(self, name, rc, dt, rerun=False):
        with self.lock:
            if name in self.running: self.running.remove(name)
            if not rerun: self.done += 1
            self.counts["pass" if rc == 0 else "fail"] += 0 if rerun else 1
            self.last = "%s %s %.0f s%s" % ("PASS" if rc == 0 else "FAIL", name, dt, " (re-run alone)" if rerun else "")
        self._write()

PROGRESS = None

def key(cmd):
    """A job's name in pass_cache.json / status.json: the test file, or "re/smoke.py C1_4" for a per-level job."""
    return cmd[0] if len(cmd) == 1 or not cmd[0].startswith("re") else cmd[0] + " " + cmd[1]

def run_local(cmd, rerun=False):
    t0 = time.time()
    if PROGRESS: PROGRESS.start(key(cmd))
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
    if PROGRESS: PROGRESS.end(key(cmd), rc, time.time() - t0, rerun)
    return cmd, rc, time.time() - t0, out, "pc"

class Dispatch:
    """Sends each job to the PC or the laptop, whichever has a free game slot first. Laptop slots: remote.Slots
    (named mutexes shared by every session here). PC slots: headless.py's, peeked with remote.local_free_slots();
    a job started here holds back one free slot for 10 s, until its game has taken a real one."""
    def __init__(self, remote):
        self.remote = remote; self.lock = threading.Lock(); self.recent = []; self.paused = False; self.busy_until = 0

    def run(self, cmd, may_go_remote):
        while True:
            # the owner paused the laptop (closing its lid): the rest runs here, queued on this PC's slots
            if self.remote is None or not may_go_remote or self.paused: return run_local(cmd)
            with self.lock:
                now = time.time(); self.recent = [t for t in self.recent if now - t < 10]
                if self.remote.local_free_slots() - len(self.recent) > 0:
                    self.recent.append(now); go_local = True
                else: go_local = False
            if go_local: return run_local(cmd)
            i = self.remote.Slots.try_take() if time.time() >= self.busy_until else None
            if i is not None:
                try:
                    t0 = time.time()
                    if PROGRESS: PROGRESS.start("laptop:" + key(cmd))
                    try:
                        try: rc, text = self.remote.run_test(cmd, TIMEOUT, slot=i)
                        finally:
                            if PROGRESS: PROGRESS.drop("laptop:" + key(cmd))
                    except self.remote.Paused as e:
                        if not self.paused: print("%s: the rest runs on this PC" % e, flush=True)
                        self.paused = True; continue
                    except self.remote.Skip:
                        may_go_remote = False; continue                  # failed there lately: this PC only
                    except self.remote.Busy:
                        self.busy_until = time.time() + 30; continue      # laptop full with a stray run: PC for now
                    except Exception as e: rc, text = 125, "laptop run failed: %s" % e
                    if PROGRESS: PROGRESS.end(key(cmd), rc, time.time() - t0)
                    return cmd, rc, time.time() - t0, text.strip().splitlines(), "laptop"
                finally: self.remote.Slots.give(i)
            time.sleep(0.5)

def setup_remote(jobs_remote):
    """remote module when the laptop is usable and this checkout is synced to it, else None (silently: unreachable
    or switched off; with a note: the sync failed)."""
    if not jobs_remote: return None
    try:
        import remote
    except Exception: return None
    if not remote.enabled(): return None
    try:
        remote.sync()
    except Exception as e:
        print("laptop not used: %s" % e, flush=True); return None
    return remote

def main():
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    names = [a.lower().replace(".py", "") for a in sys.argv[1:] if not a.startswith("--")]
    if names:
        files = [f for f in files if any(n in os.path.basename(f).lower() for n in names)]
        if not files: sys.exit("no test matches %s" % " ".join(names))
    # RUN_ALONE = True: one at a time, all slots. RUN_ALONE = "timing": the same, unless C47_GATES=1 - then it joins
    # the parallel batch (on this PC) and headless.py only keeps timing tests apart (one slot + the timing gate)
    gates = os.environ.get("C47_GATES") == "1"
    def alone_mode(f):
        for l in open(f, encoding="utf-8").read().splitlines():
            if l.startswith("RUN_ALONE = True"): return "all"
            if l.startswith("RUN_ALONE = \""): return "gate" if gates else "all"
        return None
    alone = [f for f in files if alone_mode(f) == "all"]
    jobs = [[os.path.relpath(p, TOOLS)] for p in files if p not in alone]
    t0 = time.time()
    remote = None
    try:
        import remote as _r
        movable = [j for j in jobs if _r.local_only(j[0]) is None]
    except Exception: movable = []
    remote = setup_remote(movable)
    may = {j[0] for j in movable} if remote else set()
    # --compile / --smoke: one job PER LEVEL (2026-12-02: as one 13-level job each they hit the 900 s test timeout
    # under load and could only pass or fail as a whole; per level they spread over the slots and skip per level)
    rel_root = os.path.join(os.path.dirname(TOOLS), "build", "release")
    level_zips = sorted(os.path.relpath(p, rel_root).replace("\\", "/") for p in glob.glob(os.path.join(rel_root, "C*", "C?_?.zip")))
    level_of = {}                                                   # job key -> its level, for its fingerprint
    if "--compile" in sys.argv:
        for z in level_zips or ["all"]:
            jobs.append([os.path.join("re", "compile_check.py"), z, "--jobs", "1"])
            if z != "all": level_of[key(jobs[-1])] = os.path.basename(z)[:-4]
    if "--smoke" in sys.argv:                  # with the shipped plugins loaded, like an install with the ASI loader
        asis = sorted(glob.glob(os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "*.asi")))
        for z in [os.path.basename(z)[:-4] for z in level_zips] or ["all"]:
            jobs.append([os.path.join("re", "smoke.py"), z, "--secs", "30", "--lock", "--jobs", "4" if z == "all" else "1",
                         "--cmd", "god 1"] + [x for a in asis for x in ("--plugin", a)])
            if z != "all": level_of[key(jobs[-1])] = z
    # --skip-unchanged (ship.py passes it unless --full): a test whose inputs (tests/testdeps.py: its python imports,
    # the plugin sources + .asi it loads, the built files of the levels it names) are byte-identical to when it last
    # passed is not run again. Every run records its passes, so a re-ship after a fix runs only what failed or changed.
    fps = {}; skipped = []
    try:
        import testdeps
        F = testdeps.Fingerprints(); passes = testdeps.load_passes()
        for j in jobs + [[os.path.relpath(p, TOOLS)] for p in alone]:
            fps[key(j)] = F.of(j[0], levels=[level_of[key(j)]] if key(j) in level_of else None)[0]
        F.save()
    except Exception as e:
        print("testdeps failed (%s): running everything" % e, flush=True); testdeps = None; fps = {}
    if testdeps and "--skip-unchanged" in sys.argv:
        keep = lambda k: not testdeps.unchanged_since_pass(passes, k, fps.get(k))
        skipped = [key(j) for j in jobs if not keep(key(j))] + [os.path.relpath(p, TOOLS) for p in alone
                                                               if not keep(os.path.relpath(p, TOOLS))]
        jobs = [j for j in jobs if keep(key(j))]; alone = [p for p in alone if keep(os.path.relpath(p, TOOLS))]
        if skipped:
            def short(s):                     # test_free_look -> free_look, "re\smoke.py C1_4" -> smoke:C1_4
                s = os.path.basename(s.split(" ")[0]).replace(".py", "").replace("test_", "").replace("_check", "") + \
                    (":" + os.path.basename(s.split(" ")[1]).replace(".zip", "") if " " in s else "")
                return s
            print("skipped %d unchanged since their last pass: %s" % (len(skipped), " ".join(map(short, skipped))), flush=True)
    if "--dry" in sys.argv:                    # what would run (no game): parallel jobs, then the alone chain
        for j in jobs: print("job    %s" % key(j))
        for p in alone: print("alone  %s" % os.path.relpath(p, TOOLS))
        print("%d jobs, %d alone, %d skipped" % (len(jobs), len(alone), len(skipped))); return
    global PROGRESS
    PROGRESS = Progress(len(jobs) + len(alone), len(skipped))
    d = Dispatch(remote)
    res = []; alone_res = []
    def alone_chain():                                                  # the RUN_ALONE tests, one at a time, here
        for p in alone: alone_res.append(run_local([os.path.relpath(p, TOOLS)]))
    if remote and alone:
        # with the laptop: the RUN_ALONE chain starts at once here (each takes all 4 PC slots, so it still runs alone
        # on this PC) while the laptop runs the parallel tests; PC slots join in between and after
        th = threading.Thread(target=alone_chain); th.start()
    else: th = None
    if jobs:
        with ThreadPoolExecutor(len(jobs)) as ex:
            res = list(ex.map(lambda j: d.run(j, j[0] in may), jobs))
    if th: th.join()
    else: alone_chain()
    res += alone_res
    # a failure under the full parallel load gets one re-run on its own, HERE: passing then = FLAKY (reported, not
    # fatal); failing again = a real FAIL. Several agents share the game slots, so load flakes happen; a test that
    # fails on the laptop and passes here shows up as FLAKY "laptop>pc".
    final = []
    for cmd, rc, dt, out, where in res:
        if rc != 0:
            # the whole output of the failed run, for diagnosis (the summary line keeps only its last line)
            try:
                os.makedirs(os.path.join(TOOLS, "test-results", "failed"), exist_ok=True)
                with open(os.path.join(TOOLS, "test-results", "failed", os.path.basename(key(cmd)).replace(".py", "").replace(" ", "_").replace("/", "_") + ".txt"),
                          "w", encoding="utf-8") as f: f.write("(ran on the %s)\n" % where + "\n".join(out) + "\n")
            except OSError: pass
            cmd2, rc2, dt2, out2, _ = run_local(cmd, rerun=True)
            crashes = [l for l in out if l.startswith("CRASHLOG")][:1]
            w = where + ">pc"
            if rc2 == 0: final.append((cmd, "FLAKY", dt + dt2, out + ["(failed on the %s, passed alone here: " % where + (out[-1] if out else "")
                                                                        + (" | " + crashes[0] if crashes else "") + ")"], w))
            else: final.append((cmd, "FAIL", dt + dt2, out2, w))
        else: final.append((cmd, "PASS", dt, out, where))
    fails = 0; lines = []
    for cmd, st, dt, out, where in final:
        fails += st == "FAIL"
        lines.append("%-5s %5.1f s  %-9s %s  | %s" % (st, dt, where, " ".join(cmd), out[-1] if out else ""))
        if st == "FAIL": lines.append("      " + "\n      ".join([l for l in out if l.startswith("CRASHLOG")][:1] + out[-8:]))
    if testdeps:                    # remember what passed, with the inputs it passed with; a FAIL forgets its pass
        passes = testdeps.load_passes()                 # re-read: another run may have recorded since we started
        for cmd, st, dt, out, where in final:
            if st == "FAIL": passes.pop(key(cmd), None)
            elif fps.get(key(cmd)): passes[key(cmd)] = {"fp": fps[key(cmd)], "t": time.time(), "secs": round(dt, 1), "st": st}
        testdeps.save_passes(passes)
        for s in skipped:
            e = passes.get(s, {})
            lines.append("SKIP  %5.1f s  %-9s %s  | unchanged since its %s of %s" % (
                e.get("secs", 0), "-", s, e.get("st", "PASS"), time.strftime("%m-%d %H:%M", time.localtime(e.get("t", 0)))))
    flaky = sum(st == "FLAKY" for _, st, _, _, _ in final)
    if flaky: lines.append("%d flaky (passed when re-run alone)" % flaky)
    if skipped: lines.append("%d skipped (inputs unchanged since they passed; --full runs them)" % len(skipped))
    nl = sum(w.startswith("laptop") for _, _, _, _, w in res)
    lines.append("%d of %d passed in %.0f s (%d on the laptop, %d on this PC)" % (len(res) - fails, len(res), time.time() - t0,
                                                                                nl, len(res) - nl))
    # PASS rows go only to the file below unless --verbose: ~100 of them cost every agent tokens on each run
    print("\n".join(lines if "--verbose" in sys.argv else [l for l in lines if not l.startswith(("PASS ", "SKIP "))]))
    try:
        import shipstatus
        shipstatus.update("tests", running=[], result="%d FAIL" % fails if fails else "OK",
                          finished=time.strftime("%Y-%m-%d %H:%M:%S"), flaky=flaky)
    except Exception: pass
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
