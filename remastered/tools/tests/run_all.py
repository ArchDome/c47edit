"""Run every headless test in tools/tests in parallel (each uses its own private level copy) and summarise.
Tests with a line `RUN_ALONE = True` run one at a time (menu-click tests that can't share the machine).

python tests/run_all.py [name ...] [--compile] [--smoke] [--stale-ok]
  name       only the tests whose file name contains one of these (e.g. `run_all.py free_look garrote` runs
             test_free_look, test_garrote_*). Sessions run just what their change touches; the FULL suite runs once,
             at ship (AGENTS.md: the machine's game slots are the bottleneck).
  --compile  also run re/compile_check.py all
  --smoke    also run re/smoke.py all --secs 30 --lock (lockstep, uncapped) with mod/assets/plugins/*.asi loaded
  --stale-ok refuse nothing when a plugin's source is newer than its built .asi, or build_mod's inputs newer than the TEST install (default: stop - the run would
             test the old build)
  --skip-unchanged  skip every test whose inputs are byte-identical to its last pass (tests/testdeps.py; passes are
             kept in test-results/pass_cache.json, at most C47_SKIP_MAX_DAYS=7 days). ship.py uses it unless --full.
  --hold     hold the ship lock for this run (as ship.py does): every other session's games wait until it ends. For a full run
             outside ship.py: on 12-24 its RUN_ALONE tests spent about 90 % of their time here waiting for the games of
             other sessions (death_reload 659 s for a 15 s test). It stops everybody else, so the coordinator decides.
  --share    the RUN_ALONE tests listed in tests/SHARE_OK.txt share this PC in their first run (one game slot, beside the
             parallel jobs; also env C47_SHARE=1, for ship.py). A pass counts; a failure is judged by its re-run, truly alone.
             The list holds only tests that another game beside them can make fail, never pass. Tests a Linux lane may run
             go there as before (alone in the lane).
Live progress: test-results/status.json (shipstatus.py).

QA guards (tasks/REVIEW_PLAN.md "Tooling", re/HEADLESS.md "QA guards"):
- lint first: tests/lint_tests.py (static; can each test fail, docstring limits in the code) - its findings are printed,
  they don't stop the run.
- log agrees with verdict: a PASS whose output has a line matching LOG_DENY below ("not up after", Traceback, "timed
  out", "BLANK SHOT", ...) becomes FAIL(log) with that line shown. A test may accept a phrase with a one-line
  `LOG_OK = ["phrase", ...]` (and says why in a comment there).
- the owner starts his game (a hitman.exe from playtests/): headless ends the running test games within 2 s; those tests count as not
  run, start again after his game has closed, and are CUT rows (exit 1, never FAIL) if they still don't get through.
- NORUN: a PASS that printed "SKIP: ..." (no Contracts install, opt-in test) is not a pass: shown as NORUN, not cached.
- ledger: every result is appended to test-results/history.jsonl; tests/flakes.py reads it.
- quarantine: tests listed in tests/QUARANTINE.txt still run and are shown, but their FAIL / FLAKY is listed apart
  (QFAIL) and doesn't fail the run.
env C47_TEST_EXCLUDE=test_a,test_b  those tests don't run (KNOWN rows, with their last result); make_playtest quick
             passes its --known-fail list.
env C47_TEST_BUDGET=900  no test STARTS after budget - C47_TEST_RETRY_RESERVE (default 180) s of the test step: those
             last seconds are kept for the solo re-runs of failures, which may start until budget + C47_TEST_RETRY_CAP
             (default 300) s; a failure after that is not re-run alone and stays a FAIL (Q39, Antigravity J4: in the 041
             quick ships 4 laptop failures were never re-run and 79.5% of laptop failures pass alone on the PC). Tests
             not started are CUT rows, not run and not recorded. Exit 1 when anything was cut, so ship.py never takes a
             cut run as green. make_playtest quick sets 900.
env C47_TEST_MUST=test_a,test_b  queued first and never cut by the budget (make_playtest quick --must-run). A must
             test whose inputs are unchanged since its last pass is still skipped by --skip-unchanged.
Order (run_order): must-run tests; then the risky ones - no recorded pass (new, or failed last time) or a FAIL / FLAKY
in test-results/history.jsonl within RISK_DAYS - most failures first; then the rest by their last pass, oldest hour
first (a test CUT last time keeps its old pass, so it comes early next time). Shortest recorded run first within each
group with a budget; longest first without one (nothing is cut then, and a long test started last would make every other
machine wait for it). The order is ENFORCED: a job takes a game slot only when no job ahead of it is waiting for that kind of slot
(Dispatch.ahead; before, every job's thread polled at once and the A-Z list only hinted - test_t* .. test_w* were CUT
in every 041 quick ship). Failures are re-run laptop ones first (they pass alone far more often), shortest first.

Re-runs (tasks/notes/faster-suite-1224.md; before 12-24 every failure waited for the end and ran alone, 151 of 245 min):
- a laptop failure that shows a gap in the laptop's own setup (remote.SETUP_FAIL: a missing module, Contracts data, golden
  pictures) is no result: the test goes back into the queue at once and its run here or in a lane is its only one. It is
  listed in the summary and kept off the laptop for UNFIT_DAYS (laptop_unfit, from history.jsonl).
- any other laptop failure of a test that is not RUN_ALONE runs again on this PC at once, beside the rest: pass = FLAKY.
- what still has no pass when everything is done is run again with the lanes and the laptop idle: first the tests that are
  not RUN_ALONE, up to C47_RERUN_PAR (3) at once, then the RUN_ALONE ones (and those that timed out in the first group)
  one by one with nothing else of this run going. Only these runs make a FAIL. Quarantined tests get none: they never
  block. A lane never clears a test that failed on Windows (a Windows-only bug would pass there).

Second machine (tools/remote.py, re/HEADLESS.md "Second machine"): when the owner's laptop answers ssh, this
checkout is synced to it first and every test that isn't RUN_ALONE (or in remote.LOCAL_ONLY) goes to whichever
machine has a free game slot - 4 here + 4 there. The RUN_ALONE tests run one at a time on EACH machine: one queue,
two lanes - this PC (no parallel job starts here until its chain is done) and the laptop, which takes every laptop
slot for each one (remote.Slots.take_all; only tests remote.local_only(alone_ok=True) allows). The laptop runs the
parallel jobs once no RUN_ALONE test it can run is left. The summary says where each test ran (3rd column, and the
RUN_ALONE split in the last line). env C47_ALONE_LAPTOP=0: RUN_ALONE tests only here, as before 2026-12-22.
While a ship holds ship.lock no test of another run starts on the laptop either.
Linux lanes (tools/lanes.py): Wine copies of the game on this PC, each fully separate, so a RUN_ALONE test in a lane is
alone there while everything else goes on. Every lane takes the next test listed in tests/LINUX_OK.txt, RUN_ALONE ones
first; this PC's RUN_ALONE chain takes the others first. Only a lane's PASS counts: a test that does anything else there
is put back and judged by its Windows run (its Linux output: test-results/failed/linux_<test>.txt). env C47_LINUX=0: off.
env C47_REMOTE=0: no laptop. Without the lanes too, the RUN_ALONE tests run first, one at a time with nothing else of the run going, then
the parallel batch.
"""
import glob, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.append(os.path.join(TOOLS, "re"))
import ownergame

def worktree_env():
    """In a git worktree the tests need two things only the main checkout has: "mind palace/tools" beside it (c47_to_glb) and
    this machine's golden pictures. 2026-12-24: sound_channels and m60_model failed in a worktree without them."""
    import remote, socket
    main_dir = remote._main_checkout()
    if os.path.normcase(os.path.normpath(main_dir)) == os.path.normcase(os.path.normpath(os.path.dirname(TOOLS))): return
    mp = os.path.join(os.path.dirname(main_dir), "mind palace", "tools"); have = os.environ.get("PYTHONPATH", "")
    if os.path.isdir(mp) and mp not in have: os.environ["PYTHONPATH"] = os.pathsep.join(p for p in (mp, have) if p)
    gold = os.path.join(main_dir, "tools", "test-results", "goldens", socket.gethostname())
    if os.path.isdir(gold): os.environ.setdefault("C47_GOLDENS", gold)

TIMEOUT = int(os.environ.get("C47_TEST_TIMEOUT", "900"))      # per test, its OWN time (not queued for a slot / the ship lock):
                                                              # a hung game must not block a whole ship; C47_TEST_CAP (3 h) = queued included
EXCLUDE = {e.strip().lower().replace(".py", "") for e in os.environ.get("C47_TEST_EXCLUDE", "").split(",") if e.strip()}
BUDGET = float(os.environ.get("C47_TEST_BUDGET", "0") or 0)
MUST = {e.strip().lower().replace(".py", "") for e in os.environ.get("C47_TEST_MUST", "").split(",") if e.strip()}

# One place for the phrases that make a PASS untrustworthy (policy 4: a test must agree with its own log). Regexes,
# matched per output line. Keep them specific: "timeouts %d" counters and "CRASHLOG: game ended with exit code" (a game
# a test closed on purpose) must not match.
LOG_DENY = [r"Traceback \(most recent call last\)", r"not up after", r"\btimed out\b", r"^TIMEOUT\b", r"\bcould not\b",
            r"BLANK SHOT", r"^CRASHLOG: game died", r"access violation", r"^LEAK: "]
NORUN_RE = r"^SKIP: |nothing to check"           # a test that did not test anything here (exit 0 by design)

def log_ok(cmd):
    """The test's own accepted phrases: one line `LOG_OK = ["...", ...]` (a Python literal) in the test file."""
    import ast
    try:
        for l in open(os.path.join(TOOLS, cmd[0]), encoding="utf-8").read().splitlines():
            if l.startswith("LOG_OK = "): return list(ast.literal_eval(l.split("=", 1)[1].split("#")[0].strip()))
    except (OSError, ValueError, SyntaxError): pass
    return []

def log_denied(cmd, out):
    """The first output line that contradicts a PASS (LOG_DENY minus the test's LOG_OK), or None."""
    import re
    ok = log_ok(cmd)
    for l in out:
        if any(re.search(p, l) for p in LOG_DENY) and not any(o in l for o in ok): return l.strip()
    return None

def no_run(out):
    import re
    return next((l.strip() for l in out if re.search(NORUN_RE, l)), None)

def quarantined():
    """tests/QUARANTINE.txt: `test_name  since  reason / fix owner` per line ('#' comments). Still run, never block."""
    q = {}
    try:
        for l in open(os.path.join(HERE, "QUARANTINE.txt"), encoding="utf-8").read().splitlines():
            if l.strip() and not l.lstrip().startswith("#"):
                parts = l.split(None, 1); q[parts[0].replace(".py", "").lower()] = parts[1].strip() if len(parts) > 1 else ""
    except OSError: pass
    return q

def test_name(cmd):
    """test_x for a job ("tests\\test_x.py", a split part keeps its arg: test_x C1_4); re/smoke.py C1_4 for others."""
    b = os.path.basename(cmd[0]).replace(".py", "")
    return b + (" " + cmd[-1] if len(cmd) > 1 and not cmd[0].startswith("re") else (" " + cmd[1] if len(cmd) > 1 else ""))

def commit_id():
    """HEAD of this checkout, "+dirty" when tracked files under tools/ plugins/ mod/ differ from it."""
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=TOOLS, capture_output=True, text=True).stdout.strip()
        d = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "tools", "plugins", "mod"],
                           cwd=os.path.dirname(TOOLS), capture_output=True, text=True).stdout.strip()
        return h + ("+dirty" if d else "")
    except OSError: return "?"

# why a test failed, for history.jsonl "why": the summary's out[-1] is mostly a bare "FAIL" (flake audit 12-23, tasks/
# notes/flake-audit-1223.md: most reasons had to be dug out of failed/<test>.txt, which keeps only the latest failure)
WHY = [r"^TIMEOUT\b", r"^\(not re-run alone", r"^FAIL\(log\)", r"^CRASHLOG", r"^[\w.]*(Error|Exception)\b", r"\S.*\s(FAIL|BAD)\b", r"^BAD\b",
       r"not up after", r"^\(exit 0 but"]
def why(st, out):
    """One line (<= 200 chars) saying why a FAIL / FLAKY / NORUN happened. FLAKY: from its first (failed) run's output,
    which is `out` without the closing "(failed on the ..., passed alone here: ...)" line."""
    if st == "FLAKY" and out and out[-1].startswith("(failed on the "): out = out[:-1]
    lines = [l.strip() for l in out if l.strip()]
    for pat in WHY:
        for l in lines:
            if re.search(pat, l): return l[:200]
    return (lines[-1] if lines else "")[:200]

def run_times(cmd):
    """The ledger's time fields: when each run of the test started and where, and its seconds queued for a game slot."""
    ts = TIMES.get(key(cmd)) or []
    if not ts: return {}
    return {"queued": round(sum(t["queued"] for t in ts), 1),
            "runs": [[t["where"], time.strftime("%H:%M:%S", time.localtime(t["start"])), round(t["secs"], 1)] for t in ts]}

def ledger(final, rerun_of, qset, logfail):
    """Appends one JSON line per result to test-results/history.jsonl (tests/flakes.py reads it)."""
    import json, socket
    rid = time.strftime("%Y%m%d-%H%M%S"); c = commit_id(); host = socket.gethostname()
    try:
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        with open(os.path.join(TOOLS, "test-results", "history.jsonl"), "a", encoding="utf-8") as f:
            for cmd, st, dt, out, where in final:
                if st == "CUT": continue
                f.write(json.dumps({"test": test_name(cmd), "st": st, "machine": where.split(">")[0], "where": where,
                                    "rc": rerun_of.get(key(cmd), (0, False))[0],   # of the first run
                                    "secs": round(dt, 1),
                                    "rerun": rerun_of.get(key(cmd), (0, False))[1], "flaky": st == "FLAKY",
                                    "log_fail": st == "FAIL" and key(cmd) in logfail,
                                    "quarantined": test_name(cmd).split(" ")[0].lower() in qset,
                                    "commit": c, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "run": rid, "host": host,
                                    "partial": len(sys.argv) > 1 and any(not a.startswith("--") for a in sys.argv[1:]),
                                    **run_times(cmd),
                                    **({"setup": SETUP[key(cmd)]} if key(cmd) in SETUP else {}),
                                    **({"why": why(st, out)} if st != "PASS" else {})})
                        + "\n")
    except OSError as e: print("history.jsonl not written: %s" % e)

def lint_summary():
    """tests/lint_tests.py on the tests of this run (no game, ~2 s); prints its findings, never stops the run."""
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    r = subprocess.run([sys.executable, os.path.join(HERE, "lint_tests.py")] + names, cwd=TOOLS, capture_output=True, text=True)
    rows = [l for l in r.stdout.splitlines() if l.startswith("FINDING") or l.startswith("ALLOW-ERR")]
    if rows: print("lint (tests/lint_tests.py, not blocking):\n  " + "\n  ".join(rows), flush=True)

def must(cmd):
    """A C47_TEST_MUST test: queued first, never cut by the budget."""
    return os.path.basename(cmd[0])[:-3].lower() in MUST
DEADLINE = None                                               # set in main() when BUDGET: no test starts after it
CUT = -1                                                      # the rc of a job the budget kept from starting

class Progress:
    """Live counts for test-results/status.json (shipstatus.py): running tests, done / total, last result."""
    def __init__(self, total, skipped):
        self.lock = threading.Lock(); self.running = []; self.done = 0; self.total = total
        self.counts = {"pass": 0, "fail": 0}; self.last = ""
        try: open(os.path.join(TOOLS, "test-results", "live_results.txt"), "w").close()
        except OSError: pass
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

    def end(self, name, rc, dt, rerun=False, out=None, where="pc"):
        with self.lock:
            if name in self.running: self.running.remove(name)
            if not rerun: self.done += 1
            self.counts["pass" if rc == 0 else "fail"] += 0 if rerun else 1
            self.last = "%s %s %.0f s%s" % ("PASS" if rc == 0 else "FAIL", name, dt, " (re-run alone)" if rerun else "")
            self._live("%s %s [%s]" % (time.strftime("%H:%M"), self.last, where), None if rc == 0 else out)
        self._write()

    def _live(self, line, out):
        """test-results/live_results.txt: one line per result while the run goes on, a failure with its last lines (the
        summary comes only at the end; a run stopped half way would leave nothing)."""
        try:
            with open(os.path.join(TOOLS, "test-results", "live_results.txt"), "a", encoding="utf-8") as f:
                f.write(line + "\n" + "".join("    | %s\n" % l[:240] for l in (out or [])[-12:]))
        except OSError: pass

PROGRESS = None

def key(cmd):
    """A job's name in pass_cache.json / status.json: the test file, or "re/smoke.py C1_4" for a per-level job."""
    if len(cmd) == 1: return cmd[0]
    return cmd[0] + " " + (cmd[1] if cmd[0].startswith("re") else cmd[-1])   # a RUN_ALL_SPLIT part: "tests\\test_x.py C1_4"

def over_budget():
    return DEADLINE is not None and time.time() >= DEADLINE

RETRY_RESERVE = float(os.environ.get("C47_TEST_RETRY_RESERVE", "180"))
RETRY_CAP = float(os.environ.get("C47_TEST_RETRY_CAP", "300"))
RISK_DAYS = 3.0

def budget_plan(budget, reserve=None, cap=None):
    """(seconds until no new test starts, seconds until no solo re-run starts), both from the start of the test step;
    (0, 0) = no budget. The reserve is kept only when at least 60 s of starts remain."""
    reserve = RETRY_RESERVE if reserve is None else reserve; cap = RETRY_CAP if cap is None else cap
    if not budget: return 0, 0
    start = budget - reserve if budget - reserve >= 60 else budget
    return start, budget + cap

UNFIT_DAYS = 14.0
def history_rows(days=UNFIT_DAYS, now=None):
    """history.jsonl rows of the last `days`, oldest first: this checkout's and the main checkout's (a new worktree has none)."""
    import json
    now = time.time() if now is None else now; out = []; dirs = [os.path.dirname(TOOLS)]
    try:
        import remote
        if os.path.normcase(os.path.normpath(remote._main_checkout())) != os.path.normcase(os.path.normpath(dirs[0])):
            dirs.insert(0, remote._main_checkout())
    except Exception: pass
    for d in dirs:
        try: ls = open(os.path.join(d, "tools", "test-results", "history.jsonl"), encoding="utf-8").read().splitlines()[-20000:]
        except OSError: continue
        for l in ls:
            try:
                r = json.loads(l); r["at"] = time.mktime(time.strptime(r.get("date", ""), "%Y-%m-%d %H:%M:%S"))
            except ValueError: continue
            if now - r["at"] <= days * 86400: out.append(r)
    return sorted(out, key=lambda r: r["at"])

def laptop_unfit(rows):
    """{test name: why} of tests that are wasted on the laptop: their last run there showed a gap in its setup (ledger
    "setup"), or their last two there failed and then passed on this PC. A later pass there clears a test."""
    bad = {}; n = {}
    for r in rows:
        t = r.get("test", "")
        if r.get("setup"): bad[t] = r["setup"]
        elif r.get("machine") != "laptop": continue
        elif r.get("st") == "PASS": bad.pop(t, None); n[t] = 0
        elif r.get("st") == "FLAKY":
            n[t] = n.get(t, 0) + 1
            if n[t] >= 2: bad[t] = "failed there and passed here %d times in a row" % n[t]
    return bad

def pc_secs(rows):
    """{test name: median seconds of its last 5 passes on this PC, time queued for a game slot left out}."""
    import statistics
    got = {}
    for r in rows:
        if r.get("st") == "PASS" and r.get("machine") == "pc" and r.get("secs") and not r.get("rerun"):
            got.setdefault(r["test"], []).append(max(0.0, r["secs"] - r.get("queued", 0)))
    return {t: statistics.median(v[-5:]) for t, v in got.items()}
EXPECT = {}                                                   # pc_secs, set in main()

def history_risk(path=None, days=RISK_DAYS, now=None):
    """{test name (history.jsonl "test"): {"bad": FAIL + FLAKY rows within `days`, "secs": its last recorded run}}."""
    import json
    path = path or os.path.join(TOOLS, "test-results", "history.jsonl")
    now = time.time() if now is None else now
    out = {}
    try: rows = open(path, encoding="utf-8").read().splitlines()[-20000:]
    except OSError: return out
    for l in rows:
        try: r = json.loads(l)
        except ValueError: continue
        try: age = now - time.mktime(time.strptime(r.get("date", ""), "%Y-%m-%d %H:%M:%S"))
        except ValueError: continue
        e = out.setdefault(r.get("test", ""), {"bad": 0, "secs": None})
        if r.get("secs"): e["secs"] = r["secs"]
        if age <= days * 86400 and r.get("st") in ("FAIL", "FLAKY") and not r.get("quarantined"): e["bad"] += 1
    return out

def run_order(cmd, passes, risk, is_must=None, long_first=False):
    """Sort key of a job (see the module doc, "Order")."""
    k = key(cmd); p = passes.get(k) or {}; r = risk.get(test_name(cmd)) or {}
    secs = float(p.get("secs") or r.get("secs") or EXPECT.get(test_name(cmd)) or 60.0)
    if (must(cmd) if is_must is None else is_must): return (0, 0, secs, k)
    if long_first: return (1, 0, -secs, k)                                    # no budget: only the end counts
    if not p or r.get("bad"): return (1, -int(r.get("bad", 0)), secs, k)     # riskiest first
    return (2, int(float(p.get("t", 0)) // 3600), secs, k)                     # least recently passed first

def retry_order(row):
    """Sort key of a first-run result (cmd, rc, dt, out, where) for the solo re-runs: laptop failures, then this PC's,
    shortest first; results that need no re-run keep their place after them."""
    cmd, rc, dt, out, where = row
    if rc in (0, CUT): return (2, 0.0)
    return (0 if where == "laptop" else 1, dt)

# Test-install state guard (2026-12-21: test_options_menus left its item-key swap in the TEST Hitman.cfg and 7 later
# item tests of the nightly failed with swapped keys). The files every test shares are snapshotted when run_all starts;
# whenever no test runs on this PC they are compared, put back if changed, and the tests that ended since the last
# clean check are named in a "LEAK: " line (a FAIL(log) through LOG_DENY). With one test in between it is that test.
GAME_DIR = os.environ.get("C47_GAME", os.path.join(os.path.dirname(TOOLS), "build", "Hitman Codename 47 TEST"))
def _state_files():
    return [os.path.join(GAME_DIR, "Hitman.cfg")] + sorted(glob.glob(os.path.join(GAME_DIR, "scripts", "*.ini")))
def _snapshot():
    out = {}
    for f in _state_files():
        try: out[f] = open(f, "rb").read()
        except OSError: pass
    return out
def _games_running():
    """Any hitman.exe on this PC (other sessions' games too: theirs may change the cfg on purpose mid-run)."""
    try:
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hitman.exe", "/NH"], capture_output=True, text=True, timeout=20)
        return "hitman.exe" in r.stdout.lower()
    except Exception: return True
STATE = {"ref": None, "running": set(), "since": [], "lock": threading.Lock()}
def state_guard(name):
    """Called as a local test ends. Returns a LEAK line for that test, or None."""
    with STATE["lock"]:
        STATE["running"].discard(name); STATE["since"].append(name)
        ref = STATE["ref"]
        if ref is None or STATE["running"] or _games_running(): return None
        now = _snapshot(); changed = [f for f in set(ref) | set(now) if ref.get(f) != now.get(f)]
        suspects = STATE["since"]; STATE["since"] = []
        if not changed: return None
        for f in changed:
            try:
                if f in ref: open(f, "wb").write(ref[f])
                else: os.remove(f)
            except OSError: pass
        names = ", ".join(os.path.relpath(f, GAME_DIR) for f in changed)
        line = "LEAK: %s changed in the test install and was put back (tests since the last clean check: %s)" % (
            names, ", ".join(suspects))
        print(line, flush=True)
        return line if len(suspects) == 1 else None

TEST_CAP = float(os.environ.get("C47_TEST_CAP", "10800"))   # per test, queued time included: 3 h (a slot that never frees)
SLOT_INFO = os.environ.get("C47_SLOT_INFO_DIR", "J:/GameDev/C47/tools/test-results/slots")   # headless.py's _slot_info

import remote_agent                                         # stdlib only (it also runs on the laptop)
OwnClock = remote_agent.OwnClock                            # a test's own time (queued time left out), shared with the laptop
def slot_state(pid): return remote_agent.slot_state(SLOT_INFO, pid)

MEM_FREE_GB = float(os.environ.get("C47_MEM_FREE", "4"))              # start nothing here below this; 0 = off
MEM_LOCK = threading.Lock()

def free_gb():
    """Free physical memory of this PC in GB (999 when it can't be read)."""
    try:
        import ctypes
        class MS(ctypes.Structure):
            _fields_ = [("len", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in
                        ("total", "avail", "tpage", "apage", "tvirt", "avirt", "ext")]
        m = MS(); m.len = ctypes.sizeof(m)
        return m.avail / 2**30 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else 999.0
    except Exception: return 999.0

def wait_memory(cap=600, settle=4.0):
    """Holds a start back while the PC is short of memory: 12-24 seven game-free level tests (1-2 GB each) started together
    beside the Linux lanes and left 0.7 GB of 31; Windows stopped another session's run. One start at a time, a few seconds
    apart, so the next one sees what the last one took. Gives up waiting after `cap` s (then it runs anyway)."""
    if MEM_FREE_GB <= 0: return 0.0
    t0 = time.time()
    with MEM_LOCK:
        if free_gb() < MEM_FREE_GB + 4: time.sleep(settle)
        while free_gb() < MEM_FREE_GB and time.time() - t0 < cap: time.sleep(2)
    return time.time() - t0

TIMES = {}                    # job key -> [{"where", "start", "secs", "queued"}, ...], one per run of it (ledger, summary)
def timed(cmd, where, t0, queued=0.0):
    TIMES.setdefault(key(cmd), []).append({"where": where, "start": t0, "secs": time.time() - t0, "queued": queued})

SETUP = {}                    # job key -> the laptop setup gap that kept it from running there
SECOND = {}                   # job key -> its failed laptop row (cmd, rc, dt, out, where); it ran again here in the main pass
def laptop_row(cmd, rc, dt, out, alone=False):
    """What to do with a laptop result: the row when it stands, None = run the test again now (see "Re-runs" above)."""
    row = (cmd, rc, dt, out, "laptop")
    if rc != 0:
        import remote
        gap = remote.setup_failure("\n".join(out))
        if gap: SETUP[key(cmd)] = gap[:160]; return None
    if alone or (rc == 0 and (no_run(out) or log_denied(cmd, out) is None)): return row
    SECOND[key(cmd)] = row; return None

SHARED = set()                # job keys of the RUN_ALONE tests whose first run here shares the PC (--share)

def share_ok():
    """Test names (test_x) in tests/SHARE_OK.txt."""
    try: ls = open(os.path.join(HERE, "SHARE_OK.txt"), encoding="utf-8").read().splitlines()
    except OSError: return set()
    return {l.split("#")[0].strip() for l in ls} - {""}

def owner_stopped(out):
    """The test did not end by itself: the owner started his game (headless._OwnerStop)."""
    return any(l.strip() == ownergame.STOPPED for l in out)

def run_local(cmd, rerun=False):
    """One test on this PC. Stopped because the owner started to play = not run: it starts again (and waits in headless until his game has
    closed), up to 5 times or until the budget ends; then a CUT row, never a FAIL."""
    for _ in range(5):
        r = run_local1(cmd, rerun)
        if r[1] == CUT or not owner_stopped(r[3]): return r
        print("%s: stopped, the owner is playing; it runs again after his game" % key(cmd), flush=True)
    return r[0], CUT, r[2], r[3] + [ownergame.STOPPED + " (not run)"], r[4]

def run_local1(cmd, rerun=False):
    if not rerun and over_budget() and not must(cmd):
        return cmd, CUT, 0.0, ["not started: the test budget of %d s was used up" % BUDGET], "-"
    wait_memory()
    t0 = time.time()
    if PROGRESS: PROGRESS.start(key(cmd))
    env = dict(os.environ); env.setdefault("C47_CRASHLOG", "1")        # a game that dies reports where (headless)
    # a RUN_ALONE test is alone here whatever the caller's shell says, except in the shared first run (--share)
    env.pop("C47_ALONE", None); env.pop("C47_SHARED_FIRST", None)
    if key(cmd) in SHARED and not rerun: env["C47_SHARED_FIRST"] = "1"
    env["C47_AUTO_LAPTOP"] = "0"                # run_all places its tests itself (headless.py would hand a busy RUN_ALONE one on)
    with STATE["lock"]: STATE["running"].add(key(cmd))
    # the timeout counts the test's OWN time, not time queued for a game slot or for a ship's lock (remote_agent.run_own:
    # headless's live slot state + its "waited N s" lines). 2026-12-21 a graphics sweep beside 3 helpers had 4 "hung"
    # tests that had queued most of 900 s; 12-23 4 of 10 nightly "failures" were pure slot waits, logged as "0 s queued"
    # (headless prints its "waited N s" line only once the slot is GOT, so a test killed while still queued had none).
    mark = env["C47_OWNER_MARK"] = os.path.join(SLOT_INFO, "owner_%d_%d" % (os.getpid(), threading.get_ident()))   # a stopped game leaves it (headless._OwnerStop)
    info = {}; t1 = time.time()
    rc, raw = remote_agent.run_own([sys.executable] + cmd, TOOLS, env, TIMEOUT, TEST_CAP, SLOT_INFO, info=info)
    timed(cmd, "pc", t1, info.get("queued", 0.0))
    import locale
    so = raw.decode(locale.getpreferredencoding(False), "replace").replace("\r\n", "\n")
    out = (so or "").strip().splitlines()
    leak = state_guard(key(cmd))
    if leak: out.append(leak)
    if os.path.exists(mark):
        os.remove(mark)
        if not owner_stopped(out): out.append(ownergame.STOPPED)
    if PROGRESS and owner_stopped(out): PROGRESS.drop(key(cmd))
    elif PROGRESS: PROGRESS.end(key(cmd), rc, time.time() - t0, rerun, out)
    return cmd, rc, time.time() - t0, out, "pc"

WAIT = object()               # next_alone: nothing for this PC's RUN_ALONE chain right now

class Dispatch:
    """Sends each job to the PC or the laptop, whichever has a free game slot first. Laptop slots: remote.Slots
    (named mutexes shared by every session here). PC slots: headless.py's, peeked with remote.local_free_slots();
    a job started here holds back one free slot for 10 s, until its game has taken a real one."""
    def __init__(self, remote, gate=None, linux=None):
        self.linux = linux    # LinuxLanes or None
        self.remote = remote; self.lock = threading.Lock(); self.recent = []; self.paused = False; self.busy_until = 0
        self.gate = gate      # with a test budget: the remote module, so PC-only starts wait for a free slot HERE
        # set while the RUN_ALONE chain runs on this PC: no parallel job STARTS here meanwhile (only on the laptop).
        # 2026-12-05: headless.py's all-slots claim is per game, so a parallel job slipped in between the games of one
        # RUN_ALONE test (and the ship had 0 laptop runs: everything shared the PC) - controller_menus, garrote_action,
        # graphics_resolution failed in the ship and passed alone
        self.alone_running = threading.Event()
        self.rank = {}        # job key -> its place in the run order (set by main); jobs not in it count as first
        self.waiting = {}     # job key -> may it go to the laptop (jobs inside run(), not started yet)

    def queue(self, jobs, may_remote=lambda j: True):
        """The run order: every job is waiting from here on (registered before any thread starts, so a job whose
        thread came up late still counts as ahead)."""
        with self.lock:
            self.rank = {key(j): i for i, j in enumerate(jobs)}
            self.waiting = {key(j): bool(self.remote is not None and may_remote(j)) for j in jobs}

    def ahead(self, cmd, laptop):
        """True while a job earlier in the run order waits for the same kind of slot: every waiting job may take a PC
        slot, only the laptop-able ones a laptop slot. The head of the queue always may, so nothing deadlocks."""
        r = self.rank.get(key(cmd), -1)
        with self.lock:
            return any(self.rank.get(k, -1) < r for k, rem in self.waiting.items() if k != key(cmd) and (rem or not laptop))

    def free_here(self):
        """Claims a start on this PC when one of its game slots is free (minus starts of the last 10 s)."""
        g = self.remote or self.gate
        with self.lock:
            now = time.time(); self.recent = [t for t in self.recent if now - t < 10]
            if g.local_free_slots() - len(self.recent) > 0:
                self.recent.append(now); return True
        return False

    def run(self, cmd, may_go_remote):
        with self.lock: self.waiting[key(cmd)] = bool(may_go_remote and self.remote is not None)
        try:
            row = self._run(cmd, may_go_remote)
            # the budget ran out before its second go: the laptop's failure stands (and is re-run like any other)
            return SECOND.pop(key(cmd)) if row[1] == CUT and key(cmd) in SECOND else row
        finally:
            with self.lock: self.waiting.pop(key(cmd), None)

    def _started(self, cmd):
        with self.lock: self.waiting.pop(key(cmd), None)

    def _run(self, cmd, may_go_remote):
        while True:
            if over_budget() and not must(cmd): return run_local(cmd)   # -> a CUT row (not started)
            if self.linux and key(cmd) not in SECOND:          # failed on Windows: only Windows can clear it
                row = self.linux.try_job(cmd, lambda: self._started(cmd))
                if row is not None: return row
            with self.lock: self.waiting[key(cmd)] = bool(may_go_remote and self.remote is not None and not self.paused)
            here_ok = not self.alone_running.is_set()                     # a RUN_ALONE test owns this PC right now
            # the run order counts when slots are handed out here (a budget, or the laptop); without either every job
            # starts at once and queues in headless.py (nothing is cut, so the order does not matter)
            ordered = self.remote is not None or (DEADLINE is not None and self.gate is not None)
            here_ok = here_ok and not (ordered and self.ahead(cmd, False))   # ... or an earlier job waits for a slot
            # the owner paused the laptop (closing its lid): the rest runs here, queued on this PC's slots
            if self.remote is None or not may_go_remote or self.paused:
                if not here_ok: time.sleep(0.5); continue
                # without a budget the test waits for its slot inside headless.py; with one it waits here, so a test
                # still queued when the budget runs out is CUT instead of started
                # (with Linux lanes it waits here too: a lane may be free before a slot of this PC is)
                if (DEADLINE is None and not self.linux) or self.gate is None or self.free_here(): self._started(cmd); return run_local(cmd)
                time.sleep(0.5); continue
            if here_ok and self.free_here(): self._started(cmd); return run_local(cmd)
            # a ship holds ship.lock: no laptop start either (this run's PC tests wait for it inside headless.py)
            i = self.remote.Slots.try_take() if time.time() >= self.busy_until and not self.ahead(cmd, True) \
                and not self.remote.ship_locked() else None
            if i is not None:
                self._started(cmd)
                try:
                    t0 = time.time()
                    if PROGRESS: PROGRESS.start("laptop:" + key(cmd))
                    try:
                        try: rc, text = self.remote.run_test(cmd, TIMEOUT, slot=i, expect=EXPECT.get(test_name(cmd)))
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
                    timed(cmd, "laptop", t0)
                    row = laptop_row(cmd, rc, time.time() - t0, text.strip().splitlines())
                    if row is None: may_go_remote = False; continue
                    if PROGRESS: PROGRESS.end(key(cmd), rc, time.time() - t0, out=text.strip().splitlines(), where="laptop")
                    return row
                finally: self.remote.Slots.give(i)
            time.sleep(0.5)

class LinuxLanes:
    """The Linux lanes this run holds (tools/lanes.py): a pool of free lanes and the tests that may use them."""
    def __init__(self, mod, lanes):
        self.mod = mod; self.free = list(lanes); self.n = len(lanes); self.lock = threading.Lock()
        self.ok = mod.ok_tests(); self.back = []        # tests handed back to Windows: (key, why)
        self.alone_left = lambda: False                 # RUN_ALONE tests a lane could take are still queued (set by main)

    def may(self, cmd): return cmd[0] in self.ok

    def take(self):
        with self.lock: return self.free.pop() if self.free else None

    def give(self, lane):
        with self.lock: self.free.append(lane)

    def run(self, cmd, lane):
        """A result row when the test passed in the lane, else None: it must run on Windows (and never here again)."""
        t0 = time.time(); k = key(cmd)
        if PROGRESS: PROGRESS.start("linux:" + k)
        try:
            try: rc, text = self.mod.run_test(cmd, min(TIMEOUT, max(600, 2.5 * EXPECT.get(test_name(cmd), 0))), lane)
            except self.mod.Busy: rc, text = None, "the lane was taken by another program"
            except Exception as e: rc, text = 125, "lane run failed: %s" % e
        finally:
            if PROGRESS: PROGRESS.drop("linux:" + k)
        out = text.strip().splitlines(); dt = time.time() - t0; timed(cmd, "linux", t0)
        if rc == 0 and not no_run(out) and log_denied(cmd, out) is None:
            if PROGRESS: PROGRESS.end(k, 0, dt, where="linux")
            return cmd, 0, dt, out, "linux"
        with self.lock:
            self.ok.discard(cmd[0]); self.back.append((k, "exit %s: %s" % (rc, out[-1][:100] if out else "no output")))
        try:
            d = os.path.join(TOOLS, "test-results", "failed"); os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "linux_" + os.path.basename(k).replace(".py", "").replace(" ", "_").replace("/", "_") + ".txt"),
                      "w", encoding="utf-8") as f: f.write(text)
        except OSError: pass
        return None

    def try_job(self, cmd, started):
        """For a parallel job: run it in a free lane, once no RUN_ALONE test wants one. None = run it elsewhere."""
        if not self.may(cmd) or self.alone_left() or self.mod_locked(): return None
        lane = self.take()
        if lane is None: return None
        try: started(); return self.run(cmd, lane)
        finally: self.give(lane)

    def mod_locked(self):
        import remote
        return remote.ship_locked()

def setup_linux(cmds):
    """LinuxLanes when WSL lanes are there, free and synced to this checkout, and a test of this run may use them."""
    try:
        import lanes
        ok = lanes.ok_tests()
        # the sync costs about a minute, so a handful of tests is quicker without (C47_LINUX set: the lanes were asked for)
        if sum(c[0] in ok for c in cmds) < (1 if os.environ.get("C47_LINUX") else 8): return None
        have = lanes.claim()
        if not have: return None
        secs = lanes.sync(have)
        print("Linux lanes %s ready (synced in %d s)" % (" ".join(have), secs), flush=True)
        return LinuxLanes(lanes, have)
    except Exception as e:
        print("Linux lanes not used: %s" % e, flush=True); return None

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

def stale_plugins():
    """Plugins whose Rust source (or plugins/common) is newer than the built mod/assets/plugins/<name>.asi.
    2026-12-21: three movement tests were judged on a 07:01 c47turn.asi after three merges changed its source -
    the tests load the BUILT plugin, so a merge without tools/build_plugins.py is not tested at all."""
    root = os.path.dirname(TOOLS)
    def newest(d):
        ts = [os.path.getmtime(p) for p in glob.glob(os.path.join(d, "src", "**", "*.rs"), recursive=True)]
        ts += [os.path.getmtime(p) for p in glob.glob(os.path.join(d, "Cargo.toml"))]
        return max(ts, default=0)
    common = newest(os.path.join(root, "plugins", "common"))
    out = []
    for asi in glob.glob(os.path.join(root, "mod", "assets", "plugins", "*.asi")):
        name = os.path.basename(asi)[:-4]
        src = os.path.join(root, "plugins", name)
        if os.path.isdir(src) and max(newest(src), common) > os.path.getmtime(asi): out.append(name)
    for src in glob.glob(os.path.join(root, "plugins", "c47*")):     # a new plugin never built (Antigravity review)
        name = os.path.basename(src)
        if name != "c47load" and os.path.exists(os.path.join(src, "Cargo.toml")) \
                and not os.path.exists(os.path.join(root, "mod", "assets", "plugins", name + ".asi")):
            out.append(name + " (never built)")
    return sorted(out)

def stale_test_install():
    """Inputs of tools/build_mod.py newer than the TEST install it last wrote (its _c47_build_manifest.json).
    2026-12-21: test_walk_feet read the TEST install's scripts/c47turn.ini from 07:25 - StrafeRightClip=0, no
    SneakLegs - after the strafe-right and sneak merges, and failed on a slide main had fixed; tests that load the
    shipped inis / levels judge whatever build_mod last wrote, so a merge without a build_mod run is not tested."""
    root = os.path.dirname(TOOLS)
    man = os.path.join(root, "build", "Hitman Codename 47 TEST", "_c47_build_manifest.json")
    if not os.path.exists(man): return ["no test install (run python tools/build_mod.py)"]
    built = os.path.getmtime(man)
    ins = [os.path.join(TOOLS, "build_mod.py"), os.path.join(root, "mod", "features.ini")]
    ins += glob.glob(os.path.join(root, "mod", "assets", "plugins", "*.asi"))
    for d in ("handmade", "test-setup"):
        ins += [p for p in glob.glob(os.path.join(root, "mod", d, "**", "*"), recursive=True) if os.path.isfile(p)]
    return sorted(os.path.relpath(p, root) for p in ins if os.path.exists(p) and os.path.getmtime(p) > built)

def main():
    if "--hold" not in sys.argv: return run()
    import shiplock
    lock = os.environ.get("C47_SHIP_LOCK", "J:/GameDev/C47/tools/test-results/ship.lock")      # the one headless.py looks at
    if not shiplock.acquire(lock): sys.exit("--hold: pid %s holds %s already" % (shiplock.live_pid(lock), lock))
    os.environ["C47_SHIP_RUN"] = "1"                           # this run's own tests do not wait for it
    try: run()
    finally: shiplock.release(lock)

def run():
    stale = stale_plugins()
    if stale and "--stale-ok" not in sys.argv:
        sys.exit("STALE plugins (source newer than the built .asi): %s - run python tools/build_plugins.py first "
                 "(or pass --stale-ok to test the old build on purpose)" % ", ".join(stale))
    stale = stale_test_install()
    if stale and "--stale-ok" not in sys.argv:
        sys.exit("STALE test install (newer than the last tools/build_mod.py run): %s - run python tools/build_mod.py "
                 "first (or pass --stale-ok to test the old install on purpose)" % ", ".join(stale[:8]) + (" ..." if len(stale) > 8 else ""))
    files = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    names = [a.lower().replace(".py", "") for a in sys.argv[1:] if not a.startswith("--")]
    if names:
        files = [f for f in files if any(n in os.path.basename(f).lower() for n in names)]
        if not files: sys.exit("no test matches %s" % " ".join(names))
    try: worktree_env()
    except Exception as e: print("worktree_env failed: %s" % e)
    # C47_TEST_EXCLUDE: known failures, not run; their row keeps the last recorded result (previous last_run.txt)
    try: lint_summary()
    except Exception as e: print("lint_tests failed: %s" % e)
    STATE["ref"] = _snapshot()                       # the test install's shared state, put back after a leak
    known = [f for f in files if os.path.basename(f)[:-3].lower() in EXCLUDE]
    files = [f for f in files if f not in known]
    prev = []
    try: prev = open(os.path.join(TOOLS, "test-results", "last_run.txt"), encoding="utf-8").read().splitlines()
    except OSError: pass
    def last_of(f):
        tag = os.path.join("tests", os.path.basename(f))
        row = next((l for l in prev if tag in l and l[:5].strip() in ("PASS", "FAIL", "FLAKY", "KNOWN", "CUT", "SKIP")), "")
        return row.split("| ", 1)[1] if row.startswith("KNOWN") else ("last run: " + " ".join(row.split()[:3]) + " | " + row.split("| ", 1)[-1] if row else "no earlier result")
    # RUN_ALONE = True: one at a time, all slots. RUN_ALONE = "timing": the same, unless C47_GATES=1 - then it joins
    # the parallel batch (on this PC) and headless.py only keeps timing tests apart (one slot + the timing gate)
    gates = os.environ.get("C47_GATES") == "1"
    def alone_mode(f):
        for l in open(f, encoding="utf-8").read().splitlines():
            if l.startswith("RUN_ALONE = True"): return "all"
            if l.startswith("RUN_ALONE = \""): return "gate" if gates else "all"
        return None
    # RUN_ALL_SPLIT = [[args], ...] (one line, a Python literal): the test runs as one job PER entry, `test.py *args`,
    # each with its own 900 s timeout and its own PASS / FAIL row (2026-12-15: test_playthrough_messy's 3 levels took
    # ~16 min as one job and only ever hit the timeout; per level each is ~5 min). The last arg names the part.
    import ast
    def parts(f):
        rel = os.path.relpath(f, TOOLS)
        for l in open(f, encoding="utf-8").read().splitlines():
            if l.startswith("RUN_ALL_SPLIT = "): return [[rel] + list(a) for a in ast.literal_eval(l.split("=", 1)[1].split("#")[0].strip())]
        return [[rel]]
    alone = [c for f in files if alone_mode(f) == "all" for c in parts(f)]
    jobs = [c for f in files if alone_mode(f) != "all" for c in parts(f)]
    t0 = time.time()
    remote = None
    try:
        import remote as _r
        rows = history_rows(); unfit = laptop_unfit(rows); EXPECT.update(pc_secs(rows))
        fit = lambda c: test_name(c) not in unfit
        movable = [j for j in jobs if _r.local_only(j[0]) is None and fit(j)]
        # RUN_ALONE tests the laptop can run (no LOCAL_ONLY / Contracts / golden / screenshot-without-runner reason):
        # the laptop is a second "alone" lane - it runs them one at a time holding ALL its slots (2026-12-22: 217 of
        # 420 tests were RUN_ALONE and all of them queued on this PC). env C47_ALONE_LAPTOP=0: this PC only, as before.
        alone_movable = [c for c in alone if _r.local_only(c[0], alone_ok=True) is None and fit(c)] \
            if os.environ.get("C47_ALONE_LAPTOP", "1") != "0" else []
    except Exception: movable = []; alone_movable = []
    remote = setup_remote(movable + alone_movable)
    may = {key(j) for j in movable} if remote else set()              # by job: a split test may go part by part
    may_alone = {key(c) for c in alone_movable} if remote else set()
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
        for j in jobs + alone:
            fps[key(j)] = F.of(j[0], levels=[level_of[key(j)]] if key(j) in level_of else None)[0]
        F.save()
    except Exception as e:
        print("testdeps failed (%s): running everything" % e, flush=True); testdeps = None; fps = {}
    if testdeps and "--skip-unchanged" in sys.argv:
        keep = lambda k: not testdeps.unchanged_since_pass(passes, k, fps.get(k))
        skipped = [key(j) for j in jobs + alone if not keep(key(j))]
        jobs = [j for j in jobs if keep(key(j))]; alone = [c for c in alone if keep(key(c))]
        if skipped:
            def short(s):                     # test_free_look -> free_look, "re\smoke.py C1_4" -> smoke:C1_4
                s = os.path.basename(s.split(" ")[0]).replace(".py", "").replace("test_", "").replace("_check", "") + \
                    (":" + os.path.basename(s.split(" ")[1]).replace(".zip", "") if " " in s else "")
                return s
            print("skipped %d unchanged since their last pass: %s" % (len(skipped), " ".join(map(short, skipped))), flush=True)
    if "--dry" in sys.argv:                    # what would run (no game): the alone chain (first, unless the laptop runs the jobs), then the jobs
        risk = history_risk(); order = lambda c: run_order(c, passes if testdeps else {}, risk)
        jobs.sort(key=order); alone.sort(key=order)
        for c in alone: print("alone  %s%s" % (key(c), "  (PC or laptop)" if key(c) in may_alone else ""))
        for j in jobs: print("job    %s" % key(j))
        for f in known: print("known  %s" % os.path.relpath(f, TOOLS))
        print("%d jobs, %d alone, %d skipped, %d known%s" % (len(jobs), len(alone), len(skipped), len(known),
              ", budget %d s" % BUDGET if BUDGET else "")); return
    global PROGRESS, DEADLINE
    risk = history_risk()
    order = lambda c: run_order(c, passes if testdeps else {}, risk, long_first=not BUDGET)
    jobs.sort(key=order); alone.sort(key=order)          # must-run, risky, least recently passed; shortest first (no budget: longest)
    retry_deadline = None
    if BUDGET:
        start_s, retry_s = budget_plan(BUDGET)
        DEADLINE = time.time() + start_s; retry_deadline = time.time() + retry_s
        print("test budget: no test starts after %d s, solo re-runs until %d s (%d to run)" % (start_s, retry_s,
              len(jobs) + len(alone)), flush=True)
    PROGRESS = Progress(len(jobs) + len(alone), len(skipped))
    gate = None
    if BUDGET:
        try:
            import remote as gate
        except Exception: gate = None
    linux = setup_linux(alone + jobs)
    if linux and gate is None:
        import remote as gate                            # free_here(): the jobs wait for a slot or a lane in Dispatch
    alone_keys = {key(c) for c in alone}                 # their re-runs are alone, also those of the shared ones
    SHARED.clear()
    if "--share" in sys.argv or os.environ.get("C47_SHARE") == "1":
        # what a lane may run stays in the alone queue: it is alone there and costs this PC no slot
        listed = share_ok(); share = [c for c in alone if test_name(c).split(" ")[0] in listed and not (linux and linux.may(c))]
        SHARED.update(map(key, share))
        alone = [c for c in alone if key(c) not in SHARED]; jobs = sorted(jobs + share, key=order)
        print("%d RUN_ALONE tests share this PC in their first run" % len(share), flush=True)
    d = Dispatch(remote, gate, linux)
    d.queue(jobs, lambda j: key(j) in may)
    res = []; alone_res = []
    # The RUN_ALONE tests: ONE queue in run order, two lanes - this PC (alone_chain, every test) and, with the laptop
    # up, the laptop (laptop_alone_lane, only may_alone tests, holding all 4 laptop slots). A test the laptop hands
    # back (paused / busy / failed there lately) goes back to the PC chain, or, once that chain has finished, to
    # `leftover`, run here one at a time after the parallel batch (nothing else of this run going then).
    alone_q = list(alone); qlock = threading.Lock(); pc_chain_done = [False]; leftover = []; alone_laptop = set()
    def next_alone(laptop):
        with qlock:
            if linux and not laptop and DEADLINE is None:               # first what only Windows can run
                for i, c in enumerate(alone_q):
                    if not linux.may(c): return alone_q.pop(i)
                if alone_q and d.waiting: return WAIT
            if linux and laptop:                                        # the laptop too: what no lane can take first
                for i, c in enumerate(alone_q):
                    if key(c) in may_alone and not linux.may(c): return alone_q.pop(i)
            for i, c in enumerate(alone_q):
                if not laptop or key(c) in may_alone: return alone_q.pop(i)
            if not laptop: pc_chain_done[0] = True                      # under the lock: give_back sees it at once
        return None
    def give_back(c):
        with qlock:
            if pc_chain_done[0]: leftover.append(c); return
            alone_q.insert(0, c)
        if linux and linux.may(c):                                      # the lane threads may have ended already
            t = threading.Thread(target=linux_alone_lane); lin_threads.append(t); t.start()
    def laptop_eligible():
        with qlock: return any(key(c) in may_alone for c in alone_q)
    def alone_chain():                                                  # the RUN_ALONE tests, one at a time, here
        d.alone_running.set()                                           # no parallel job starts on this PC meanwhile
        try:
            while True:
                c = next_alone(False)
                if c is None: break
                if c is WAIT:
                    # only tests a lane can take are left: this PC's four slots do more with the parallel jobs, so those
                    # go first here (the lanes take the RUN_ALONE ones meanwhile)
                    d.alone_running.clear(); time.sleep(0.5); continue
                if not d.alone_running.is_set():
                    d.alone_running.set()
                    while STATE["running"]: time.sleep(0.5)             # jobs of this run still going here end first
                alone_res.append(run_local(c))
        finally: d.alone_running.clear()
    def laptop_alone_lane():
        stop = lambda: d.paused or not laptop_eligible() or over_budget()       # past the budget: CUT rows come from the PC chain
        while not stop():
            if remote.ship_locked(): time.sleep(5); continue            # a ship owns every game slot (PC and laptop)
            got = remote.Slots.take_all(stop)                           # all 4 laptop slots, on THIS thread
            if got is None: return
            try:
                c = next_alone(True)
                if c is None: return
                t0 = time.time()
                if PROGRESS: PROGRESS.start("laptop:" + key(c))
                try:
                    try: rc, text = remote.run_test(c, TIMEOUT, slot=got[0], alone=True, expect=EXPECT.get(test_name(c)))
                    finally:
                        if PROGRESS: PROGRESS.drop("laptop:" + key(c))
                except remote.Paused as e:
                    if not d.paused: print("%s: the rest runs on this PC" % e, flush=True)
                    d.paused = True; give_back(c); return
                except remote.Skip:
                    may_alone.discard(key(c)); give_back(c); continue    # failed there lately: this PC only
                except remote.Busy:
                    give_back(c); time.sleep(30); continue              # laptop full with a stray run: PC for now
                except Exception as e: rc, text = 125, "laptop run failed: %s" % e
                timed(c, "laptop", t0)
                row = laptop_row(c, rc, time.time() - t0, text.strip().splitlines(), alone=True)
                if row is None: may_alone.discard(key(c)); give_back(c); continue    # its setup, not the test: as if not run
                if PROGRESS: PROGRESS.end(key(c), rc, time.time() - t0, out=text.strip().splitlines(), where="laptop")
                alone_laptop.add(key(c))
                alone_res.append(row)
            finally: remote.Slots.give_all(got)
    def linux_alone_lane():
        while not over_budget():
            if remote_mod_locked(): time.sleep(5); continue
            ln = linux.take()
            if ln is None:                                              # all lanes busy: wait while one is wanted
                if not alone_left(): return
                time.sleep(1); continue
            try:
                with qlock:
                    i = next((i for i, c in enumerate(alone_q) if linux.may(c)), None)
                    c = alone_q.pop(i) if i is not None else None
                if c is None: return
                row = linux.run(c, ln)
                if row is None: give_back(c)
                else: alone_res.append(row)
            finally: linux.give(ln)
    remote_mod_locked = linux.mod_locked if linux else None
    lin_threads = []
    def alone_left():
        with qlock: return any(linux.may(c) for c in alone_q)
    if linux:
        linux.alone_left = alone_left
        lin_threads = [threading.Thread(target=linux_alone_lane) for _ in range(linux.n)]
        for t in lin_threads: t.start()
    lane = None
    if (remote or linux) and alone:
        # with the laptop: the RUN_ALONE chain starts at once here while the laptop runs the parallel tests; PC slots
        # take parallel jobs only after the chain (d.alone_running), so each RUN_ALONE test is really alone here
        th = threading.Thread(target=alone_chain); th.start()
        if remote and may_alone:
            lane = threading.Thread(target=laptop_alone_lane); lane.start()
    else:
        # this PC only: the RUN_ALONE chain FIRST, with nothing else of this run going, then the parallel batch
        # (2026-12-05: run after the batch they were always CUT by the budget)
        th = None
        alone_chain()
    if jobs:
        with ThreadPoolExecutor(len(jobs)) as ex:
            res = list(ex.map(lambda j: d.run(j, key(j) in may), jobs))
    if th: th.join()
    if lane: lane.join()
    for t in lin_threads: t.join()
    for c in leftover: alone_res.append(run_local(c))                   # handed back after the chain ended
    res += alone_res
    t_main = time.time() - t0
    # a failure under the full parallel load is run again HERE, calmly (module doc, "Re-runs"): passing then = FLAKY
    # (reported, not fatal); failing again = a real FAIL. Several agents share the game slots, so load flakes happen; a
    # test that fails on the laptop and passes here shows up as FLAKY "laptop>pc".
    qmap = quarantined(); qset = set(qmap)
    isq = lambda cmd: test_name(cmd).split(" ")[0].lower() in qset
    final = []; logfail = {}; rerun_of = {}
    def guard(cmd, rc, out):
        """rc 0 + a LOG_DENY line -> rc 3 with "FAIL(log): <line>" appended (the run is then treated as a failure)."""
        if rc != 0: return rc, out
        bad = log_denied(cmd, out)
        if bad is None: return rc, out
        logfail[key(cmd)] = bad
        return 3, out + ["FAIL(log): the test passed but its output says: " + bad[:160]]
    def guarded(row):
        cmd, rc, dt, out, where = row
        if rc == CUT: return row
        rc, out = guard(cmd, rc, out); return cmd, rc, dt, out, where
    res = sorted(map(guarded, res), key=retry_order)   # re-runs: laptop failures first, then this PC's; shortest first (Q39)
    def save_failed(cmd, out, where):
        # the whole output of the failed run, for diagnosis (the summary line keeps only its last line)
        try:
            os.makedirs(os.path.join(TOOLS, "test-results", "failed"), exist_ok=True)
            with open(os.path.join(TOOLS, "test-results", "failed", os.path.basename(key(cmd)).replace(".py", "").replace(" ", "_").replace("/", "_") + ".txt"),
                      "w", encoding="utf-8") as f: f.write("(ran on the %s)\n" % where + "\n".join(out) + "\n")
        except OSError: pass
    again = {}                                             # job key -> (rc, secs, out) of its calm re-run, or None (no time left)
    def rerun(cmd):
        # past the test budget + the re-run time: no re-run (a hung test cost 2 x 900 s that way, 2026-12-03). It stays a
        # FAIL - it did fail; the next ship runs it again
        if retry_deadline is not None and time.time() >= retry_deadline: again.setdefault(key(cmd), None); return
        _, rc2, dt2, out2, _ = run_local(cmd, rerun=True)
        logfail.pop(key(cmd), None); rc2, out2 = guard(cmd, rc2, out2)
        again[key(cmd)] = (rc2, dt2 + (again.get(key(cmd)) or (0, 0.0))[1], out2)
    for cmd, rc, dt, out, where in res:
        if rc not in (0, CUT): save_failed(cmd, out, where)
    todo = [cmd for cmd, rc, dt, out, where in res if rc not in (0, CUT) and not isq(cmd)]
    beside = [c for c in todo if key(c) not in alone_keys]; solo = [c for c in todo if key(c) in alone_keys]
    if len(beside) > 1:
        with ThreadPoolExecutor(max(1, int(os.environ.get("C47_RERUN_PAR", "3")))) as ex: list(ex.map(rerun, beside))
        beside = [c for c in beside if (again[key(c)] or (0,))[0] == 124]     # timed out beside others: once more alone
    for c in beside + solo: rerun(c)
    t_again = time.time() - t0 - t_main
    for cmd, rc, dt, out, where in res:
        if rc == CUT: final.append((cmd, "CUT", dt, out, where)); continue
        k = key(cmd); first = SECOND.get(k)                # its failed laptop run, when it ran again in the main pass
        rerun_of[k] = (first[1] if first else rc, bool(first))
        if first: dt += first[2]; where = "laptop>" + where; save_failed(cmd, first[3], "laptop")
        if rc == 0 and no_run(out):
            final.append((cmd, "NORUN", dt, out + ["(exit 0 but it did not test anything here: %s)" % no_run(out)[:120]], where)); continue
        bad = first[3] if first else out                   # the output of the run that failed first
        def flaky_row(secs, w):
            crashes = [l for l in bad if l.startswith("CRASHLOG")][:1]
            at = w.split(">")[0]
            return (cmd, "FLAKY", secs, bad + ["(failed on the %s, passed %s here: " % (at, "alone" if k in alone_keys else "again") +
                                               (bad[-1] if bad else "") + (" | " + crashes[0] if crashes else "") + ")"], w)
        if rc == 0:
            final.append(flaky_row(dt, where) if first else (cmd, "PASS", dt, out, where)); continue
        if k not in again:                                 # quarantined: no re-run, it never blocks
            final.append((cmd, "FAIL", dt, out, where)); continue
        if again[k] is None:
            final.append((cmd, "FAIL", dt, out + ["(not re-run alone: the test budget of %d s + %d s for re-runs was used up)"
                                                  % (BUDGET, RETRY_CAP)], where)); continue
        if again[k][0] == CUT:                             # its re-run never got through beside the owner's game: not judged
            final.append((cmd, "CUT", dt, again[k][2], where)); continue
        rc2, dt2, out2 = again[k]; rerun_of[k] = (rerun_of[k][0], True); w = where + ">pc"
        final.append(flaky_row(dt + dt2, w) if rc2 == 0 else (cmd, "FAIL", dt + dt2, out2, w))
    fails = 0; lines = []; qlines = []
    for cmd, st, dt, out, where in final:
        if isq(cmd) and st in ("FAIL", "FLAKY"):
            # quarantined: still run and shown (in its own block below), never counted as a failure of the run
            qlines.append("QFAIL %5.1f s  %-9s %s  | %s%s" % (dt, where, " ".join(cmd), "(flaky) " if st == "FLAKY" else "",
                                                               out[-1] if out else ""))
            continue
        fails += st == "FAIL"
        shown = "FAIL(log)" if st == "FAIL" and key(cmd) in logfail else st
        lines.append("%-5s %5.1f s  %-9s %s  | %s" % (shown, dt, where, " ".join(cmd), out[-1] if out else ""))
        if st == "FAIL": lines.append("      " + "\n      ".join([l for l in out if l.startswith("CRASHLOG")][:1] + out[-8:]))
    if testdeps:                    # remember what passed, with the inputs it passed with; a FAIL forgets its pass
        passes = testdeps.load_passes()                 # re-read: another run may have recorded since we started
        for cmd, st, dt, out, where in final:
            if st == "FAIL": passes.pop(key(cmd), None)
            elif st in ("CUT", "NORUN"): continue                  # not run: its last pass (if any) stays as it was
            elif fps.get(key(cmd)): passes[key(cmd)] = {"fp": fps[key(cmd)], "t": time.time(), "secs": round(dt, 1), "st": st}
        testdeps.save_passes(passes)
        for s in skipped:
            e = passes.get(s, {})
            lines.append("SKIP  %5.1f s  %-9s %s  | unchanged since its %s of %s" % (
                e.get("secs", 0), "-", s, e.get("st", "PASS"), time.strftime("%m-%d %H:%M", time.localtime(e.get("t", 0)))))
    for f in known:
        lines.append("KNOWN %5.1f s  %-9s %s  | %s" % (0, "-", os.path.relpath(f, TOOLS), last_of(f)))
    cut = sum(st == "CUT" for _, st, _, _, _ in final)
    flaky = sum(st == "FLAKY" and not isq(c) for c, st, _, _, _ in final)
    norun = sum(st == "NORUN" for _, st, _, _, _ in final)
    if qlines:
        lines.append("quarantined (tests/QUARANTINE.txt: run and shown, not blocking; %d of them failed or were flaky):" % len(qlines))
        lines += qlines
    if norun: lines.append("%d NORUN: exit 0 without testing anything here (SKIP: ...); not counted as passed" % norun)
    if flaky: lines.append("%d flaky (passed when re-run alone)" % flaky)
    if known: lines.append("%d known failures not run (C47_TEST_EXCLUDE)" % len(known))
    if cut: lines.append("%d CUT: not started, the test budget of %d s was used up (they run on the next ship)" % (cut, BUDGET))
    if skipped: lines.append("%d skipped (inputs unchanged since they passed; --full runs them)" % len(skipped))
    nl = sum(w.startswith("laptop") for _, _, _, _, w in res)
    nx = sum(w == "linux" for _, _, _, _, w in res); nax = sum(r[4] == "linux" for r in alone_res)
    na = len(alone_laptop); nah = len(alone) - na - nax
    if linux and linux.back:
        lines.append("%d not passed in a Linux lane, so judged on Windows (take repeat ones off tests/LINUX_OK.txt):" % len(linux.back))
        lines += ["      %s | %s" % b for b in linux.back]
    if SETUP:
        lines.append("%d could not run on the laptop (a gap in its setup), so judged here; kept off it for %d days:" % (len(SETUP), UNFIT_DAYS))
        lines += ["      %s | %s" % kv for kv in sorted(SETUP.items())]
    lines.append("%d of %d passed in %.0f s (%d on the laptop, %d in Linux lanes, %d on this PC; RUN_ALONE: %d on the laptop, %d in Linux lanes, %d here)" % (
        len(res) - fails - cut - norun - len(qlines), len(res) - cut, time.time() - t0, nl, nx, len(res) - cut - nl - nx, na, nax, nah))
    lines.append("time: main pass %.0f s, re-runs %.0f s (%d tests); tests on this PC spent %.0f s queued for game slots" % (
        t_main, t_again, len(again), sum(t["queued"] for ts in TIMES.values() for t in ts)))
    ledger(final, rerun_of, qset, logfail)
    # PASS rows go only to the file below unless --verbose: ~100 of them cost every agent tokens on each run
    print("\n".join(lines if "--verbose" in sys.argv else [l for l in lines if not l.startswith(("PASS ", "SKIP "))]))
    try:
        import shipstatus
        shipstatus.update("tests", running=[], result="%d FAIL" % fails if fails else ("%d CUT" % cut if cut else "OK"),
                          finished=time.strftime("%Y-%m-%d %H:%M:%S"), flaky=flaky)
    except Exception: pass
    # also on disk: a piped / backgrounded run (| tail) otherwise loses the FAIL lines and the exit code
    name = "last_run_wide.txt" if os.environ.get("C47_WIDE") == "1" else "last_run.txt"
    if names: name = name.replace("last_run", "last_run_some")         # a partial run never stands in for the full one
    try:
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        with open(os.path.join(TOOLS, "test-results", name), "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")
    except OSError: pass
    sys.exit(1 if fails or cut or known else 0)        # cut / known: the suite didn't fully run, so never green

if __name__ == "__main__":
    main()
