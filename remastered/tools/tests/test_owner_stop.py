"""The owner's game goes first (2026-12-25: a test game ran on for 6 minutes beside his playtest). No game: "ping" stands in for our
game and, under another name in another folder (C47_OWNER_GAME), for his - never a fake playtests\\hitman.exe, all sessions would stop.
 a. he starts while our game runs: our game is gone within 5 s, a program that is not ours lives on, the test's finally and atexit parts
    ran, its last line is ownergame.STOPPED, exit code 75; the same with a test that never gets out by itself (ended hard, < 35 s);
 b. he is playing already: a test waits, holds no game slot meanwhile, and goes on once his game has closed;
 c. run_all: a stopped test starts again and passes (never a FAIL); a test that only sees its child process fail, too; one that is stopped
    every time is CUT = not run; a real failure without him stays a failure.
--mutate: the watch is off (no C47_OWNER_GAME match) - a. must fail."""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
W = os.path.join(TOOLS, "test-results", "owner_stop_unit"); PING = os.path.join(os.environ["SystemRoot"], "System32", "PING.EXE")
OWNER = os.path.join(W, "c47-stand-in", "044 x", "c47owner.exe")
os.environ.update(C47_OWNER_GAME="c47-stand-in\\c47owner.exe", C47_OWNER_SETTLE="1", C47_SLOT_INFO_DIR=os.path.join(W, "slots"), C47_AUTO_LAPTOP="0")
os.environ.pop("C47_PLAYTEST_GAME_OK", None)
if "--mutate" in sys.argv: os.environ["C47_OWNER_GAME"] = "nobody\\c47owner.exe"
sys.path[:0] = [HERE, os.path.join(TOOLS, "re")]
OURS = r'''import atexit, os, subprocess, sys, time
sys.path[:0] = [%r, %r]
import headless as H
mode = sys.argv[1]; W = %r
def note(s): open(os.path.join(W, "notes.txt"), "a").write(s + "\n")
if mode == "wait":
    H._OwnerStop.wait(); print("went on"); sys.exit(0)
if mode == "real": print("FAIL"); sys.exit(1)
if mode == "parent":
    r = subprocess.run([sys.executable, __file__, "child"], capture_output=True, text=True); print("FAIL" if r.returncode else "PASS"); sys.exit(1 if r.returncode else 0)
if mode in ("again", "child") and os.path.exists(os.path.join(W, "second")): print("PASS"); sys.exit(0)
if mode in ("again", "child"): open(os.path.join(W, "second"), "w").close()
atexit.register(lambda: note("atexit"))
p = subprocess.Popen([%r, "-n", "120", "127.0.0.1"], stdout=subprocess.DEVNULL)
H._OwnerStop.add(p.pid, int(p._handle)); note("ours %%d" %% p.pid); print("playing", flush=True)
if mode in ("again", "child", "always"): subprocess.Popen([%r, "-n", "5", "127.0.0.1"], stdout=subprocess.DEVNULL)      # he starts now and plays ~4 s
try:
    while True:
        try: time.sleep(60)
        except KeyboardInterrupt:
            if mode != "stuck": raise
finally: note("finally")
''' % (os.path.join(TOOLS, "re"), TOOLS, W, PING, OWNER)

def alive(pid): return str(pid) in subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/NH"], capture_output=True, text=True).stdout
def notes():
    try: return open(os.path.join(W, "notes.txt")).read().split("\n")
    except OSError: return []
def owner(secs): return subprocess.Popen([OWNER, "-n", str(secs + 1), "127.0.0.1"], stdout=subprocess.DEVNULL)

def main():
    shutil.rmtree(W, ignore_errors=True); os.makedirs(os.path.dirname(OWNER)); os.makedirs(os.path.join(W, "slots")); shutil.copy2(PING, OWNER)
    py = os.path.join(W, "fake_test.py"); open(py, "w").write(OURS); res = {}; mine = []
    other = subprocess.Popen([PING, "-n", "300", "127.0.0.1"], stdout=subprocess.DEVNULL); mine.append(other)
    try:
        for mode, limit in (("run", 8), ("stuck", 35)):
            if os.path.exists(os.path.join(W, "notes.txt")): os.remove(os.path.join(W, "notes.txt"))
            t = subprocess.Popen([sys.executable, py, mode], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); mine.append(t)
            t.stdout.readline(); pid = next(int(l.split()[1]) for l in notes() if l.startswith("ours")); o = owner(60); mine.append(o); t0 = time.time()
            while alive(pid) and time.time() - t0 < 10: time.sleep(0.2)
            gone = time.time() - t0
            try: out = t.communicate(timeout=limit)[0].strip().splitlines()
            except subprocess.TimeoutExpired: t.kill(); out = ["(still running after %d s)" % limit]
            end = time.time() - t0; o.kill(); o.wait(); print("%s: our game gone after %.1f s, the test after %.1f s, rc %s, %s" % (mode, gone, end, t.returncode, out[-1:]), flush=True)
            res["a. %s: our game gone within 5 s" % mode] = gone < 5
            res["a. %s: ends with the line and exit code 75, no traceback" % mode] = t.returncode == 75 and out[-1:] == ["stopped: the owner is playing"] and not any("Traceback" in l for l in out)
            if mode == "run": res["a. run: its finally and its atexit parts ran"] = "finally" in notes() and "atexit" in notes()
            else: res["a. stuck: its atexit parts ran"] = "atexit" in notes()
        res["a. a program that is not ours lives on"] = other.poll() is None
        if "--mutate" in sys.argv: return res
        o = owner(6); mine.append(o); time.sleep(0.5); t0 = time.time(); r = subprocess.run([sys.executable, py, "wait"], capture_output=True, text=True); dt = time.time() - t0
        print("wait: went on after %.1f s: %s" % (dt, r.stderr.strip().splitlines()[-1:]))
        res["b. waits until his game has closed, then goes on"] = 5 < dt < 15 and "went on" in r.stdout and o.poll() is not None
        import run_all as R
        def ra(mode):
            if os.path.exists(os.path.join(W, "second")): os.remove(os.path.join(W, "second"))
            _, rc, dt, out, _ = R.run_local([py, mode]); print("run_all %s: rc %s after %.1f s, %s" % (mode, rc, dt, out[-1:]), flush=True); return rc, out
        res["c. stopped once: starts again and passes"] = ra("again")[0] == 0
        res["c. stopped in a child process: starts again and passes"] = ra("parent")[0] == 0
        rc, out = ra("always"); res["c. stopped every time: not run (CUT), no FAIL"] = rc == R.CUT and out[-1].startswith("stopped: the owner is playing")
        res["c. a real failure stays one"] = ra("real")[0] == 1
        return res
    finally:
        for p in mine:
            if p.poll() is None: p.kill(); p.wait()
        time.sleep(0.5); shutil.rmtree(W, ignore_errors=True)

if __name__ == "__main__":
    res = main()
    for k, v in res.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if all(res.values()) else "FAIL"); sys.exit(0 if all(res.values()) else 1)
