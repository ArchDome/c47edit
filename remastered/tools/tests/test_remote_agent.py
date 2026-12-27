"""tests/test_remote_agent.py - end-to-end check of remote.py + remote_agent.py + the laptop window WITHOUT the laptop: the "ssh" command is
replaced by this PC's Python running the same bootstrap, and the laptop folders by a scratch folder in
re/headless_runs. Covers: sync (seed + delta), status.json slots while tests run, recent results, pause refusing new
tests and syncs, viewer headlines (busy / just arrived / safe / paused), a lost slot, results copied back, run_all's
dispatcher falling back to this PC on pause. No game slots, ~15 s; stays on this PC (remote.LOCAL_ONLY)."""
import json, os, shutil, sys, threading, time
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKE = os.path.join(TOOLS, "re", "headless_runs", "remote_fake_%d" % os.getpid())
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "laptop_viewer"))
import remote, remote_agent
import subprocess

class lv:
    """The laptop window (tools/laptop_viewer/laptop_viewer.ps1): its -Once mode prints what it would show. The pause
    flag is written the way its buttons write it."""
    PS1 = os.path.join(TOOLS, "laptop_viewer", "laptop_viewer.ps1")
    @staticmethod
    def status_file(d): return os.path.join(d, "status.json")
    @staticmethod
    def pause_file(d): return os.path.join(d, "_control", "pause.flag")
    @staticmethod
    def read_status(d):
        with open(lv.status_file(d), encoding="utf-8") as f: return json.load(f)
    @staticmethod
    def set_pause(d, on):
        p = lv.pause_file(d)
        if on: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("paused\n")
        elif os.path.exists(p): os.remove(p)
    @staticmethod
    def view(_st, paused, now):
        assert paused == os.path.exists(lv.pause_file(SL))
        r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", lv.PS1, "-Dir", SL,
                            "-Once", "-Offset", "%.1f" % (now - time.time())], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=60)
        if r.returncode: raise SystemExit("laptop_viewer.ps1 -Once failed: " + r.stderr[-800:])
        return json.loads(r.stdout)

shutil.rmtree(FAKE, ignore_errors=True)
SL = os.path.join(FAKE, "C47-slots"); BASE = os.path.join(FAKE, "base")
os.makedirs(os.path.join(BASE, "tools")); open(os.path.join(BASE, "AGENTS.md"), "w").write("old base\n")
boot = remote.BOOT.split(' -c "', 1)[1][:-1]
remote._ssh = lambda *extra, timeout_connect=5: [sys.executable, "-c", boot]
remote.SYNC_PARTS = ["AGENTS.md", os.path.join("tools", "laptop_viewer"), os.path.join("tools", "remote.py")]
os.environ["C47_AGENT_FREE"] = "4"              # the fake laptop's game slots: free (this PC's may be busy)
remote.BASE = BASE; remote.SLOTS_DIR = SL; remote.ROOT = os.path.join(SL, remote.NAME)
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

print(remote.sync()); print(remote.sync())
check("viewer copied", os.path.exists(os.path.join(SL, "viewer", "Laptop tests.bat")))
check("checkout synced", open(os.path.join(remote.ROOT, "AGENTS.md")).read() == open(os.path.join(os.path.dirname(TOOLS), "AGENTS.md")).read())
v = lv.view(lv.read_status(SL), False, time.time()); check("just synced = busy (quiet minute)", v["headline"].startswith("Busy: tests just arrived"), v["headline"])
v = lv.view(lv.read_status(SL), False, time.time() + 61); check("a minute later = safe", v["headline"] == "Safe to close", v["headline"])

# two fake tests in two slots
tdir = os.path.join(remote.ROOT, "tools", "tests"); os.makedirs(tdir, exist_ok=True)
open(os.path.join(tdir, "test_fake_a.py"), "w").write(
    "import os,time\nos.makedirs('test-results',exist_ok=True)\nopen('test-results/fake_a.png','wb').write(b'png')\ntime.sleep(4)\nprint('PASS')\n")
open(os.path.join(tdir, "test_fake_b.py"), "w").write("import time\ntime.sleep(3)\nprint('broken');print('FAIL')\nraise SystemExit(1)\n")
res = {}
def go(t, i):
    res[t] = remote.run_test(["tests/" + t], timeout=120, slot=i)
ths = [threading.Thread(target=go, args=("test_fake_a.py", 0)), threading.Thread(target=go, args=("test_fake_b.py", 2))]
for t in ths: t.start()
time.sleep(2)
st = lv.read_status(SL); v = lv.view(st, False, time.time())
check("2 slots busy", sorted(st["slots"]) == ["0", "2"], str(v["slots"]))
check("busy headline", v["headline"].startswith("Busy: 2 tests running"), v["headline"])
for t in ths: t.join()
check("fake_a PASS back", res["test_fake_a.py"][0] == 0 and "PASS" in res["test_fake_a.py"][1])
check("fake_b FAIL back", res["test_fake_b.py"][0] == 1)
check("screenshot copied back", os.path.exists(os.path.join(TOOLS, "test-results", "fake_a.png")))
os.remove(os.path.join(TOOLS, "test-results", "fake_a.png"))
st = lv.read_status(SL)
check("slots free, 2 recent", not st["slots"] and ([r["result"] for r in st["recent"]] == ["FAIL", "PASS"] or
      [r["result"] for r in st["recent"]] == ["PASS", "FAIL"]), str(st["recent"]))
check("durations learned from passes only", set(st["durations"]) == {"test_fake_a.py"}, str(st["durations"]))

# pause: a running test finishes, new tests and syncs are refused
th = threading.Thread(target=go, args=("test_fake_a.py", 1)); th.start(); time.sleep(1.5)
check("pause written", lv.set_pause(SL, True) is None)
v = lv.view(lv.read_status(SL), True, time.time()); check("paused + running = red", v["headline"].startswith("Paused, finishing: 1 test"), v["headline"])
try: remote.run_test(["tests/test_fake_b.py"], timeout=120, slot=3); check("new test refused", False)
except remote.Paused: check("new test refused", True)
try: remote.sync(verbose=False); check("sync refused", False)
except remote.Paused: check("sync refused", True)
th.join(); check("running test finished", res["test_fake_a.py"][0] == 0)
v = lv.view(lv.read_status(SL), True, time.time()); check("paused + drained = safe", v["headline"] == "Safe to close (paused)", v["headline"])
check("resume", lv.set_pause(SL, False) is None and not os.path.exists(lv.pause_file(SL)))

# a lost test (its ssh died): ignored once past its deadline
st = lv.read_status(SL); st["slots"]["3"] = {"test": "test_lost.py", "start": time.time() - 2000, "deadline": time.time() - 5}
json.dump(st, open(lv.status_file(SL), "w"))
v = lv.view(lv.read_status(SL), False, time.time() + 120); check("lost slot ignored", v["headline"] == "Safe to close", v["headline"])

# run_all's dispatcher falls back to this PC when the laptop pauses mid-run
sys.path.insert(0, os.path.join(TOOLS, "tests")); import run_all
shared = remote._shared_local(remote.SHARED[0])
if os.path.isfile(shared):
    check("shared file synced next to the checkouts", os.path.isfile(os.path.join(SL, *remote.SHARED[0].split("/"))))
check("screenshot tests stay here", remote.local_only("tests/test_anisotropy.py") is not None and
      remote.local_only("tests/test_lockstep.py") is None, str(remote.local_only("tests/test_anisotropy.py")))
os.environ["C47_AGENT_FREE"] = "0"              # a stray run holds the laptop's game slots
try: remote.run_test(["tests/test_fake_a.py"], timeout=120, slot=0); check("busy laptop refuses", False)
except remote.Busy: check("busy laptop refuses", True)
os.environ["C47_AGENT_FREE"] = "4"
st = lv.read_status(SL); check("busy refusal left no slot", not st["slots"], str(st["slots"]))
try: remote.run_test(["tests/test_fake_b.py"], timeout=120, slot=0); check("failed-here test skipped", False)
except remote.Skip: check("failed-here test skipped", True)
raw, _ = remote._call({"mode": "forget", "tests": ["test_fake_b"]})
check("forget clears the mark", json.loads(raw)["forgotten"] == ["test_fake_b.py"] and not lv.read_status(SL).get("bad"), raw)
check("laptop games run without the crash catcher", remote.remote_env()["C47_CRASHLOG"] == "0")
check("laptop tests never hand themselves on", remote.remote_env()["C47_AUTO_LAPTOP"] == "0")

# RUN_ALONE tests on the laptop (2026-12-22, test-throughput): the agent starts one only when ALL its headless slots are
# free (need = 4) and shows it in slots 0..3; remote.Slots.take_all / try_take_all take every laptop slot here, and
# the gate keeps single-slot takers off while an exclusive taker collects (private mutex names: the real laptop slots
# may be busy with real tests right now)
check("RUN_ALONE may go to the laptop only with alone_ok", remote.local_only("tests/test_alert_levels.py") == "RUN_ALONE"
      and remote.local_only("tests/test_alert_levels.py", alone_ok=True) is None)
os.environ["C47_AGENT_FREE"] = "3"
try: remote.run_test(["tests/test_fake_a.py"], timeout=120, slot=0, alone=True); check("alone: refused with 3 of 4 free", False)
except remote.Busy: check("alone: refused with 3 of 4 free", True)
os.environ["C47_AGENT_FREE"] = "4"
th = threading.Thread(target=lambda: res.__setitem__("alone", remote.run_test(["tests/test_fake_a.py"], timeout=120, slot=0, alone=True)))
th.start(); time.sleep(2)
st = lv.read_status(SL); check("alone: shown in all 4 slots", sorted(st["slots"]) == ["0", "1", "2", "3"], str(sorted(st["slots"])))
th.join(); check("alone: PASS back, slots free", res["alone"][0] == 0 and not lv.read_status(SL)["slots"])
try: os.remove(os.path.join(TOOLS, "test-results", "fake_a.png"))
except OSError: pass
S = remote.Slots
S._h = [remote._named_mutex("Local\\C47TestLaptopSlot%d_%d" % (i, os.getpid())) for i in range(remote.N)]
S._gate = remote._named_mutex("Local\\C47TestLaptopGate_%d" % os.getpid())
def in_thread(fn):
    box = {}; t = threading.Thread(target=lambda: box.setdefault("r", fn())); t.start(); t.join(); return box.get("r")
got = S.try_take_all()
check("try_take_all: all 4", got == list(range(remote.N)), str(got))
check("... others get none", in_thread(S.try_take) is None and in_thread(S.try_take_all) is None)
S.give_all(got)
hold = threading.Event(); one = {}
def holder():                                     # a single-slot test that runs on
    one["i"] = S.try_take(); hold.wait(10); S.give(one["i"])
tb = threading.Thread(target=holder); tb.start(); time.sleep(0.3)
check("try_take_all: none while one slot is busy", in_thread(S.try_take_all) is None)
ta_res = {}
ta = threading.Thread(target=lambda: ta_res.setdefault("got", S.take_all()) and S.give_all(ta_res["got"])); ta.start(); time.sleep(1)
check("take_all waits for the busy slot", ta.is_alive())
check("... and keeps single takers off meanwhile", in_thread(S.try_take) is None)
hold.set(); tb.join(); ta.join(5)
check("take_all got all 4 once it came free", not ta.is_alive() and sorted(ta_res.get("got") or []) == list(range(remote.N)), str(ta_res))
hold.clear(); tb = threading.Thread(target=holder); tb.start(); time.sleep(0.3)
t_stop = time.time() + 1
check("take_all gives up on stop(), holding nothing", in_thread(lambda: S.take_all(lambda: time.time() > t_stop)) is None
      and in_thread(S.try_take) is not None)
hold.set(); tb.join()
check("all free again", in_thread(lambda: (lambda g: (S.give_all(g), g)[1])(S.try_take_all())) == list(range(remote.N)))
lv.set_pause(SL, True)
run_all.run_local = lambda cmd: (cmd, 0, 0.0, ["PASS"], "pc")
remote.local_free_slots = lambda: 0
class FakeSlots:                                  # the real laptop slots may be busy with real tests right now
    @staticmethod
    def try_take(): return 3
    @staticmethod
    def give(i): pass
remote.Slots = FakeSlots
d = run_all.Dispatch(remote); r = d.run(["tests/test_fake_a.py"], True)
check("dispatch: paused -> pc", r[4] == "pc" and d.paused)
lv.set_pause(SL, False)
shutil.rmtree(FAKE, ignore_errors=True)
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
