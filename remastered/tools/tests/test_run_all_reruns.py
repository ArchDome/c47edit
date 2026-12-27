"""Unit test, no game (~25 s): what run_all does with failures (module doc, "Re-runs"; tasks/notes/faster-suite-1224.md).

run_all.main() itself runs on a throw-away tests folder of stub tests, with a fake laptop and two fake Linux lanes. Each stub
notes when it ran on "this PC" and fails its first N runs here. Checked: the verdict of every stub, how often it ran here,
that a laptop setup failure is judged by its run here (a real failure behind one stays a FAIL), that calm re-runs of tests
that are not RUN_ALONE overlap, that nothing ever overlaps a RUN_ALONE run on this PC, and that no lane is asked to clear a
Windows failure. With --share: a listed RUN_ALONE test's first run is beside others, its re-run alone. Then remote.py's own rules: setup_failure, start_modules, time_limit; and run_all.laptop_unfit.
exit 0 = all hold."""
import contextlib, io, json, os, shutil, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import remote, shiplock, shipstatus, run_all as R
LOG_OK = ["could not run on the laptop"]   # run_all's own summary line of the fake run, printed by this test (not a test error)

W = os.path.join(TOOLS, "test-results", "tmp_reruns"); T = os.path.join(W, "tests"); LOG = os.path.join(W, "ran")
STUB = '''RUN_ALONE = %r
import json, os, sys, time
t0 = time.time(); time.sleep(%r)
name = os.path.basename(__file__)[:-3]; log = %r
n = sum(x.startswith(name + ".") for x in os.listdir(log))          # one file per run: several stubs end at once
with open(os.path.join(log, "%%s.%%d.json" %% (name, os.getpid())), "w") as f: json.dump({"t": name, "a": t0, "b": time.time(),
    "shared": os.environ.get("C47_SHARED_FIRST"), "alone0": os.environ.get("C47_ALONE")}, f)
ok = n >= %r
print("PASS" if ok else "FAIL here"); sys.exit(0 if ok else 1)
'''
NOMOD = "Traceback (most recent call last):\nModuleNotFoundError: No module named 'matplotlib'"
# name: (RUN_ALONE, seconds, failing runs here, laptop (rc, output) or None = never goes there, lane rc or None = not on the
#        list, expected verdict, expected runs here)
S = {
 "a0_hold":       (True,  6.0, 0, None, None, "PASS", 1),              # keeps the PC chain busy while the laptop runs its own
 "lap_gap":       (False, 0.2, 0, (1, NOMOD), None, "PASS", 1),
 "lap_gap_real":  (False, 0.2, 9, (1, NOMOD), None, "FAIL", 2),
 "lap_gap_alone": (True,  0.5, 0, (1, NOMOD), None, "PASS", 1),
 "lap_gap_lane":  (True,  0.5, 9, (1, NOMOD), 0, "PASS", 0),           # never judged on Windows: a lane may take it
 "lap_flake":     (False, 0.2, 0, (1, "FAIL there"), None, "FLAKY", 1),
 "lap_real":      (False, 0.2, 9, (1, "FAIL there"), None, "FAIL", 2),
 "alone_flake":   (True,  0.5, 0, (1, "FAIL there"), None, "FLAKY", 1),
 "alone_real":    (True,  0.5, 9, (1, "FAIL there"), 0, "FAIL", 1),    # a lane would pass it: it must not be asked again
 "pc_flake1":     (False, 1.5, 1, None, None, "FLAKY", 2),
 "pc_flake2":     (False, 1.5, 1, None, None, "FLAKY", 2),
 "pc_flake3":     (False, 1.5, 1, None, None, "FLAKY", 2),
 "lane_only_bad": (False, 0.2, 0, None, 1, "PASS", 1),
 "share_ok":      (True,  2.0, 0, None, None, "PASS", 1),              # these three are in SHARE_OK.txt (--share)
 "share_flake":   (True,  2.0, 1, None, None, "FLAKY", 2),             # failed beside others, passed alone
 "share_real":    (True,  2.0, 9, None, None, "FAIL", 2),
 "quar":          (False, 0.2, 9, None, None, "QFAIL", 1),
}
name = lambda cmd: os.path.basename(cmd[0])[5:-3]

class FakeLanes:
    class Busy(Exception): pass
    ran = []
    def ok_tests(self): return {os.path.join("tests", "test_%s.py" % n) for n, s in S.items() if s[4] is not None and n not in ("alone_real", "lap_gap_lane")}
    def run_test(self, cmd, timeout, lane):
        self.ran.append(name(cmd)); time.sleep(0.2); rc = S[name(cmd)][4]; return rc, "PASS" if rc == 0 else "FAIL in the lane"

lap_ran = []; lanes_box = []; held = []; HOLD = os.path.join(W, "ship.lock")
def lap_run(cmd, timeout, slot="?", alone=False, expect=None):
    held.append(shiplock.live_pid(HOLD) == os.getpid())
    time.sleep(0.1); lap_ran.append(name(cmd))
    if name(cmd) in ("alone_real", "lap_gap_lane"): lanes_box[0].ok.add(cmd[0])        # on the lanes' list from now on
    return S[name(cmd)][3]
class Slots:
    lock = threading.Lock()
    @classmethod
    def try_take(c): return 0 if c.lock.acquire(blocking=False) else None
    @classmethod
    def give(c, i): c.lock.release()
    @classmethod
    def take_all(c, stop): c.lock.acquire(); return [0]
    @classmethod
    def give_all(c, got): c.lock.release()

def run_suite():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(T); os.makedirs(LOG)
    for n, s in S.items():
        with open(os.path.join(T, "test_%s.py" % n), "w") as f: f.write(STUB % (s[0], s[1], LOG, s[2]))
    with open(os.path.join(T, "QUARANTINE.txt"), "w") as f: f.write("test_quar 2026-12-24 stub\n")
    with open(os.path.join(T, "SHARE_OK.txt"), "w") as f: f.write("# stub\n" + "".join("test_%s  # why\n" % n for n in S if n.startswith("share_")))
    parallel_lap = [n for n, s in S.items() if s[3] and not s[0]]
    remote.local_only = lambda t, alone_ok=False: None if S[name([t])][3] and (alone_ok or not S[name([t])][0]) else "stub: PC only"
    remote.run_test = lap_run; remote.Slots = Slots; remote.ship_locked = lambda: False; remote._main_checkout = lambda: W
    remote.local_free_slots = lambda: 4 if all(n in lap_ran for n in parallel_lap) else 0      # the laptop gets its own first
    def setup_linux(cmds):
        lanes_box.append(R.LinuxLanes(FakeLanes(), ["1", "2"])); lanes_box[0].mod_locked = lambda: False; return lanes_box[0]
    R.setup_linux = setup_linux; R.setup_remote = lambda jobs: remote
    R.HERE = T; R.TOOLS = W; R.stale_plugins = R.stale_test_install = lambda: []; R.lint_summary = R.worktree_env = lambda: None
    R._games_running = lambda: True; R.MEM_FREE_GB = 0; R._snapshot = lambda: {}; R.SLOT_INFO = os.path.join(W, "slots")
    shipstatus.update = lambda *a, **k: None               # not this checkout's status.json
    sys.modules["testdeps"] = None                         # no fingerprints: run everything
    os.environ["C47_SHIP_LOCK"] = HOLD; os.environ.pop("C47_SHIP_RUN", None)
    argv, sys.argv = sys.argv, ["run_all.py", "--verbose", "--hold", "--share"]; os.environ["C47_ALONE"] = "0"; buf = io.StringIO(); code = None
    try:
        with contextlib.redirect_stdout(buf): R.main()
    except SystemExit as e: code = e.code
    finally: os.environ.pop("C47_ALONE"); sys.argv = argv; del sys.modules["testdeps"]
    return code, buf.getvalue()

def slots_taken(shared):
    """How many game slots headless takes for a RUN_ALONE test of a --hold run (its own mutexes, not the machine's)."""
    code = """import ctypes, os, sys
sys.path.insert(0, %r)
import headless
S = headless._Slots; RUN_ALONE = True; k = headless.k32; k.CreateMutexW.restype = ctypes.c_void_p
S._slots = [ctypes.c_void_p(k.CreateMutexW(None, False, None)) for _ in range(4)]; S._gate = ctypes.c_void_p(k.CreateMutexW(None, False, None))
print(len(S.acquire()))""" % os.path.join(TOOLS, "re")
    env = dict(os.environ, C47_SHIP_RUN="1", C47_AUTO_LAPTOP="0", C47_SLOTS="4", C47_SLOT_INFO_DIR=os.path.join(W, "slots")); env.pop("C47_SHARED_FIRST", None)
    if shared: env["C47_SHARED_FIRST"] = shared
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    return int(r.stdout.split()[-1]) if r.returncode == 0 and r.stdout.strip() else r.stderr[-300:]

def main():
    keep = remote.local_only, remote.setup_failure
    code, out = run_suite(); print(out); res = {}
    ran = sorted((json.load(open(os.path.join(LOG, x))) for x in os.listdir(LOG)), key=lambda r: r["a"])
    for n, s in S.items():
        row = next((l for l in out.splitlines() if "test_%s.py" % n in l and l.split()[0] in ("PASS", "FAIL", "FLAKY", "QFAIL", "NORUN", "CUT")), "none")
        runs = sum(r["t"] == "test_" + n for r in ran)
        res["%s: %s, %d run(s) here" % (n, s[5], s[6])] = row.split()[0] == s[5] and runs == s[6]
        if not res["%s: %s, %d run(s) here" % (n, s[5], s[6])]: print("   got", row, "| runs here", runs)
    over = lambda x, y: x is not y and x["a"] < y["b"] and y["a"] < x["b"]
    res["the run fails"] = code == 1
    last = [[r for r in ran if r["t"] == "test_pc_flake%d" % i][-1] for i in (1, 2, 3)]
    res["calm re-runs overlap"] = any(over(x, y) for x in last for y in last)
    alone = [r for r in ran if S[r["t"][5:]][0] and not r["shared"]]
    first = [r for r in ran if r["shared"]]
    res["--share: the listed tests' first runs, and only those, share"] = sorted(r["t"][5:] for r in first) == ["share_flake", "share_ok", "share_real"] \
        and all(r is next(x for x in ran if x["t"] == r["t"]) for r in first) and any(over(x, y) for x in first for y in ran)
    res["the caller's C47_ALONE=0 reaches no test"] = not any(r["alone0"] for r in ran)
    res["headless: one slot in a shared first run, else all four"] = slots_taken("1") == 1 and slots_taken(None) == 4
    res["nothing beside a RUN_ALONE run here"] = not any(over(x, y) for x in alone for y in ran)
    res["no lane clears a Windows failure"] = "alone_real" not in FakeLanes.ran and "lap_gap_lane" in FakeLanes.ran
    hist = [json.loads(l) for l in open(os.path.join(W, "test-results", "history.jsonl"))]
    res["--hold: the ship lock is held during the run, gone after"] = all(held) and bool(held) and not os.path.exists(HOLD)
    res["ledger: setup gap and run times"] = all(h.get("runs") for h in hist) and \
        {h["test"][5:] for h in hist if h.get("setup")} == {n for n in S if n.startswith("lap_gap")}
    unfit = R.laptop_unfit([dict(h, at=0) for h in hist])
    res["a setup gap keeps a test off the laptop"] = set(unfit) == {"test_" + n for n in S if n.startswith("lap_gap")}
    F = {"test": "t", "machine": "laptop", "st": "FLAKY"}; P = dict(F, st="PASS")
    res["two flakes in a row there do too, a pass clears"] = "t" in R.laptop_unfit([F, F]) and not R.laptop_unfit([F, P, F]) and not R.laptop_unfit([F, F, P])
    res["pc_secs leaves queued time out"] = R.pc_secs([{"test": "t", "st": "PASS", "machine": "pc", "secs": 100, "queued": 70}]) == {"t": 30}
    sf = remote.setup_failure
    res["setup_failure: only known gaps"] = bool(sf(NOMOD)) and bool(sf("FileNotFoundError: [Errno 2] No such file or directory: 'C:\\\\x\\\\other ioi games\\\\y.ZIP'")) \
        and sf("ModuleNotFoundError: No module named 'rr_new'") is None and sf("FAIL") is None and sf("TIMEOUT after 270 s") is None
    m = remote.start_modules("tests/test_crouch_pose.py")
    res["start_modules follows our modules"] = "matplotlib" in m and "matplotlib" not in remote.start_modules("tests/test_lockstep.py")
    res["time_limit follows the PC's time"] = remote.time_limit("tests/test_lockstep.py", 900) == remote.REMOTE_TIMEOUT - 30 \
        and remote.time_limit("tests/test_lockstep.py", 900, 200) == 470 and remote.time_limit("tests/test_lockstep.py", 900, 800) == 870
    for k, v in res.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()); print("PASS" if ok else "FAIL")
    if ok: shutil.rmtree(W, ignore_errors=True)
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
