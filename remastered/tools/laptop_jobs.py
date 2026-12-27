"""Laptop job runner: runs remote.py's tests inside a SIGNED-IN Windows session on the laptop, so their screenshots work.

Why: tests sent over ssh run in session 0's non-interactive window station - no desktop for the graphics card, so
every capture came out empty (973-byte PNGs) and the 147 tests that take screenshots had to stay on the PC.

How: the test account (c47runner) signs in on the laptop once (then the owner switches back to their own account;
the session keeps running). This script starts at that sign-in (a .vbs in c47runner's Startup folder, made by
`python remote.py runner-install`) and watches C:\\GameDev\\C47-slots\\jobs:
  - every 2 s it rewrites jobs\\runner.json {pid, session, t}: remote_agent.py hands a test to it only while that is
    fresh (< 10 s old); otherwise the agent runs the test itself as before (no screenshots).
  - <id>.job.json {argv, cwd, env, timeout, cap, slots} -> renamed <id>.running, the test runs (no window; its games
    use the hidden desktop like on the PC), then <id>.out (its output) and <id>.rc (exit code) appear; the agent reads
    and deletes them. A test whose OWN time passes `timeout` (time queued for a game slot left out: its headless state
    files in `slots`), or whose whole time passes `cap`, is killed (its games die with headless.py's job object).
    Keep that in step with remote_agent.py run_own / OwnClock (this file runs on its own, without that module).
Runs with the laptop's own Python (C:\\GameDev\\C47\\python\\pythonw.exe). One runner per session (a named mutex).
"""
import ctypes, json, os, re, subprocess, sys, threading, time

JOBS = sys.argv[1] if len(sys.argv) > 1 else r"C:\GameDev\C47-slots\jobs"     # argv: a test folder
NO_WINDOW = 0x08000000


def session_id():
    sid = ctypes.c_ulong()
    ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
    return sid.value


def heartbeat():
    while True:
        try:
            tmp = os.path.join(JOBS, "runner.json.tmp")
            with open(tmp, "w") as f:
                json.dump({"pid": os.getpid(), "session": session_id(), "t": time.time()}, f)
            os.replace(tmp, os.path.join(JOBS, "runner.json"))
        except OSError:
            pass
        time.sleep(2)


WAITED = re.compile(rb"waited (\d+) s for (?:a game slot|\d+ game slot)")    # headless.py, a wait that ended

def slot_state(slot_dir, pid):
    """headless.py's live state file for `pid` (_slot_info): "waiting", "waiting-ship", "playing" or None."""
    try:
        with open(os.path.join(slot_dir, "%d.json" % pid)) as f: return json.load(f).get("state")
    except (OSError, ValueError): return None


def run_job(jid, job):
    base = os.path.join(JOBS, jid)
    rc, out = 125, b""
    try:
        env = dict(os.environ); env.update(job.get("env", {}))
        timeout = job.get("timeout", 300); cap = max(job.get("cap") or timeout, timeout)
        slots = job.get("slots") or os.path.join(os.path.dirname(JOBS), "slotinfo")
        env["C47_SLOT_INFO_DIR"] = slots; os.makedirs(slots, exist_ok=True)
        t0 = time.time()
        p = subprocess.Popen(job["argv"], cwd=job["cwd"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=env, creationflags=NO_WINDOW)
        chunks, rep, polled = [], [0.0], 0.0
        def pump():
            for l in p.stdout:
                chunks.append(l)
                m = WAITED.search(l)
                if m: rep[0] += float(m.group(1))
        th = threading.Thread(target=pump, daemon=True); th.start()
        last = t0
        while True:
            th.join(1)
            if not th.is_alive(): p.wait(); rc = p.returncode; break
            now = time.time()
            if (slot_state(slots, p.pid) or "").startswith("waiting"): polled += now - last
            last = now; queued = max(polled, rep[0]); own = now - t0 - queued
            why = ("its own time passed %d s" % timeout if own > timeout else
                   "queued + run time passed the %d s cap" % cap if now - t0 > cap else None)
            if why:
                p.kill(); th.join(10); rc = 124
                chunks.append(("\nTIMEOUT after %d s in the laptop's signed-in session (%s; %d s of its own, %d s "
                               "queued for game slots)" % (now - t0, why, own, queued)).encode())
                break
        out = b"".join(chunks)
        try: os.remove(os.path.join(slots, "%d.json" % p.pid))
        except OSError: pass
    except Exception as e:
        out = ("laptop job runner could not start the test: %r" % e).encode()
    try:
        with open(base + ".out", "wb") as f: f.write(out or b"")
        with open(base + ".rc.tmp", "w") as f: f.write(str(rc))
        os.replace(base + ".rc.tmp", base + ".rc")          # .rc last: the agent waits for it
    finally:
        try: os.remove(base + ".running")
        except OSError: pass


def main():
    os.makedirs(JOBS, exist_ok=True)
    k = ctypes.windll.kernel32; k.CreateMutexW.restype = ctypes.c_void_p
    k.CreateMutexW(None, True, "Local\\C47LaptopJobRunner")
    if k.GetLastError() == 183: return                       # ERROR_ALREADY_EXISTS: one runner is enough
    threading.Thread(target=heartbeat, daemon=True).start()
    while True:
        for n in sorted(os.listdir(JOBS)):
            if not n.endswith(".job.json"): continue
            jid = n[:-len(".job.json")]
            try:
                os.replace(os.path.join(JOBS, n), os.path.join(JOBS, jid + ".running"))
                job = json.load(open(os.path.join(JOBS, jid + ".running")))
            except (OSError, ValueError):
                continue
            threading.Thread(target=run_job, args=(jid, job), daemon=True).start()
        time.sleep(0.3)


if __name__ == "__main__":
    main()
