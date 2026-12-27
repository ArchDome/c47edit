"""Static test (no game; fake history, fake passes, fake game slots): run_all's ship test step keeps time for solo
re-runs and runs the riskiest tests first (Q39, Antigravity J4: the 041 quick ships cut test_t* .. test_w* every time
and never re-ran 4 laptop failures - 79.5% of laptop failures pass alone on the PC).
  budget_plan(900) = (720, 1200): no test starts after 720 s (180 s kept for re-runs), re-runs start until 1200 s;
     a budget too small for the reserve keeps all of it for starts;
  history_risk: FAIL + FLAKY rows of the last 3 days count (older or quarantined ones don't), last secs kept;
  run_order: must-run first; then no pass / recent failures, most failures first; then the oldest last pass (hours),
     shortest first - a test_w* not passed for a day runs before a test_a* that passed an hour ago;
  retry_order: laptop failures re-run before this PC's, shortest first;
  Dispatch: with one free slot and the jobs' threads started in REVERSE order, the slot is handed out in run order
     (before, the threads raced and the list order was only a hint); ahead() lets laptop-able jobs past a PC-only one
     for a laptop slot.
--stock: the old A-Z order, no reserve, no enforced turn (expected FAIL)."""
import json, os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import run_all as R

stock = "--stock" in sys.argv
if stock:                                             # the run_all of before Q39
    R.budget_plan = lambda b, reserve=None, cap=None: (b, b) if b else (0, 0)
    R.run_order = lambda c, passes, risk, is_must=None: (not (R.must(c) if is_must is None else is_must), R.key(c))
    R.Dispatch.ahead = lambda self, cmd, laptop: False
    R.retry_order = lambda row: 0
checks = {}
now = time.time()
W = os.path.join(TOOLS, "test-results", "tmp_run_order"); os.makedirs(W, exist_ok=True)

# budgets
checks["budget 900 -> starts 720, re-runs 1200"] = R.budget_plan(900, 180, 300) == (720, 1200)
checks["budget 200 -> no reserve"] = R.budget_plan(200, 180, 300)[0] == 200
checks["no budget"] = R.budget_plan(0) == (0, 0)

# history
date = lambda age_h: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - age_h * 3600))
rows = [("test_c", "FAIL", 2, 40), ("test_c", "FLAKY", 5, 41), ("test_d", "FLAKY", 1, 12), ("test_e", "FAIL", 24 * 5, 30),
        ("test_q", "FAIL", 1, 10), ("test_w", "PASS", 30, 20), ("test_a", "PASS", 1, 300)]
hist = os.path.join(W, "history.jsonl")
with open(hist, "w", encoding="utf-8") as f:
    for name, st, age, secs in rows:
        f.write(json.dumps({"test": name, "st": st, "date": date(age), "secs": secs, "quarantined": name == "test_q"}) + "\n")
risk = R.history_risk(hist, now=now)
print("  risk:", {k: v for k, v in sorted(risk.items())})
checks["risk counts recent failures"] = (risk.get("test_c", {}).get("bad"), risk.get("test_d", {}).get("bad")) == (2, 1)
checks["old / quarantined failures ignored"] = risk.get("test_e", {}).get("bad") == 0 and risk.get("test_q", {}).get("bad") == 0

# order
cmd = lambda n: [os.path.join("tests", n + ".py")]
passes = {R.key(cmd("test_a")): {"t": now - 3600, "secs": 300}, R.key(cmd("test_b")): {"t": now - 3600, "secs": 15},
          R.key(cmd("test_c")): {"t": now - 7200, "secs": 40}, R.key(cmd("test_d")): {"t": now - 600, "secs": 12},
          R.key(cmd("test_w")): {"t": now - 86400, "secs": 20}, R.key(cmd("test_x")): {"t": now - 86400, "secs": 200},
          R.key(cmd("test_m")): {"t": now - 60, "secs": 5}}
names = ["test_a", "test_b", "test_c", "test_d", "test_m", "test_new", "test_w", "test_x"]
R.MUST.clear(); R.MUST.add("test_m")
order = [os.path.basename(c[0])[:-3] for c in sorted((cmd(n) for n in names), key=lambda c: R.run_order(c, passes, risk))]
R.MUST.clear()
print("  run order:", " ".join(order))
want = ["test_m", "test_c", "test_d", "test_new", "test_w", "test_x", "test_b", "test_a"]
checks["must, risky, oldest pass, shortest"] = order == want

# retry order
res = [(cmd("p1"), 0, 50.0, [], "pc"), (cmd("f_pc_short"), 1, 20.0, [], "pc"), (cmd("f_lap_long"), 1, 300.0, [], "laptop"),
       (cmd("cut"), R.CUT, 0.0, [], "-"), (cmd("f_lap_short"), 1, 30.0, [], "laptop"), (cmd("f_pc_long"), 1, 90.0, [], "pc")]
ro = [os.path.basename(r[0][0])[:-3] for r in sorted(res, key=R.retry_order)][:4]
print("  re-run order:", " ".join(ro))
checks["laptop failures re-run first"] = ro == ["f_lap_short", "f_lap_long", "f_pc_short", "f_pc_long"]

# Dispatch: one PC slot, threads started in reverse run order
started = []; running = [0]; lk = threading.Lock()
def fake_run_local(c, rerun=False):
    if R.over_budget() and not R.must(c): return c, R.CUT, 0.0, [], "-"
    with lk: started.append(os.path.basename(c[0])[:-3]); running[0] += 1
    time.sleep(0.3)
    with lk: running[0] -= 1
    return c, 0, 0.3, ["PASS"], "pc"
R.run_local = fake_run_local
class Gate:
    @staticmethod
    def local_free_slots(): return 1
d = R.Dispatch(None, Gate)
def free_here():
    with lk:
        if running[0] == 0 and not getattr(d, "_claim", False): d._claim = True; return True
    return False
d.free_here = free_here
orig_started = R.Dispatch._started
def started_hook(self, c):
    orig_started(self, c)
    threading.Timer(0.05, lambda: setattr(d, "_claim", False)).start()   # the slot is "taken" by the game a moment later
d._started = lambda c: started_hook(d, c)
R.DEADLINE = time.time() + 120
jobs = [cmd("test_j%d" % i) for i in range(6)]
d.queue(jobs, lambda j: False)                         # as main(): all queued before any thread starts
ths = []
for j in reversed(jobs):
    th = threading.Thread(target=d.run, args=(j, False)); th.start(); ths.append(th); time.sleep(0.02)
for th in ths: th.join(60)
R.DEADLINE = None
print("  slot handed out in order:", " ".join(started))
checks["slots handed out in run order"] = started == ["test_j%d" % i for i in range(6)]
d2 = R.Dispatch(None); d2.rank = {"a": 0, "b": 1}; d2.waiting = {"a": False, "b": True}
checks["laptop job passes a PC-only one"] = (d2.ahead(["b"], True) is False and d2.ahead(["b"], False) is True)

try: os.remove(hist); os.rmdir(W)
except OSError: pass
for k, v in checks.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
ok = all(checks.values())
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
