"""Static test (no game, ~2 s): ship.lock / backup.lock handling of tools/ship.py and tools/scheduled_backup.py
(tools/shiplock.py, tasks/QUEUE.md Q11). Nothing real runs: ship.run and scheduled_backup.run_cmd are replaced by
recorders before any check, and every lock lives in a private folder under tools/test-results.

Checks: a live lock (this process, or a sleeping child process it starts) makes ship's lock step and the backup's
refuse; a ship that starts during backup_local stops the push; ship waits for a live backup.lock and goes on once its
holder is gone; a stale lock (dead pid, or a pid younger than the lock = reused) is taken over; locks are released
after an exception; a lock is never released by a process that does not hold it.
`--stock` = the live-pid check broken (every holder looks dead, like the pre-Q11 ship that overwrote the lock):
expected FAIL. Sabotage for tests/mutate.py: env C47_SHIPLOCK_SABOTAGE=alive (same) or =release (release does
nothing).
"""
import os, shutil, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import shiplock, ship, scheduled_backup

MUTATE = [("env", "C47_SHIPLOCK_SABOTAGE", "alive"), ("env", "C47_SHIPLOCK_SABOTAGE", "release")]
TMP = os.path.join(TOOLS, "test-results", "ship_lock_test_%d" % os.getpid())   # J:, never C: (AGENTS.md rule 1)
SHIP_LOCK = os.path.join(TMP, "ship.lock"); BACKUP_LOCK = os.path.join(TMP, "backup.lock")
LOG = os.path.join(TMP, "scheduled_backup.log")

# never run a real ship step or backup, whatever a check does
calls = []
def fake_run(): calls.append("ship.run")
def fake_cmd(cmd): calls.append(cmd[1]); return 0, "stub"
ship.run = fake_run
ship.LOCK, ship.BACKUP_LOCK = SHIP_LOCK, BACKUP_LOCK
scheduled_backup.run_cmd = fake_cmd
scheduled_backup.LOCK, scheduled_backup.BACKUP_LOCK, scheduled_backup.LOG = SHIP_LOCK, BACKUP_LOCK, LOG

sab = "alive" if "--stock" in sys.argv else os.environ.get("C47_SHIPLOCK_SABOTAGE", "")
if sab == "alive":
    shiplock.pid_alive = lambda pid, since=None: False
    print("MUTATE applied: shiplock.pid_alive always False (every holder looks dead)", flush=True)
elif sab == "release":
    shiplock.release = lambda path: None
    print("MUTATE applied: shiplock.release does nothing", flush=True)

def sleeper():
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

def dead_pid():
    p = subprocess.Popen([sys.executable, "-c", "pass"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    p.wait(); return p.pid

def write_lock(path, pid, age=0.0):
    with open(path, "w") as f: f.write(str(pid))
    if age: t = time.time() - age; os.utime(path, (t, t))

def clear():
    del calls[:]
    for f in (SHIP_LOCK, BACKUP_LOCK, LOG):
        try: os.remove(f)
        except OSError: pass

def text(path):
    try: return open(path).read().strip()
    except OSError: return None

def logtext():
    return text(LOG) or ""

results = []
def check(name, ok, detail):
    results.append(ok); print("%-4s %-34s %s" % ("ok" if ok else "FAIL", name, detail), flush=True)

def ship_main():
    """ship.main() -> its SystemExit message, or None when it returned."""
    try: ship.main(); return None
    except SystemExit as e: return str(e.code)

def main():
    os.makedirs(TMP, exist_ok=True)
    me = os.getpid(); child = sleeper(); child2 = None
    try:
        time.sleep(0.2)
        gone = dead_pid()
        check("pid_alive", shiplock.pid_alive(me) and shiplock.pid_alive(child.pid) and not shiplock.pid_alive(gone),
              "self %d=%s child %d=%s exited %d=%s" % (me, shiplock.pid_alive(me), child.pid, shiplock.pid_alive(child.pid),
                                                      gone, shiplock.pid_alive(gone)))

        # 1. live ship.lock -> a second ship refuses and leaves the holder's lock alone
        for who, pid in (("self", me), ("child", child.pid)):
            clear(); write_lock(SHIP_LOCK, pid)
            msg = ship_main()
            check("ship refuses live lock (%s)" % who, msg is not None and "another ship" in msg and not calls
                  and text(SHIP_LOCK) == str(pid), "exit=%r calls=%s lock=%s" % (msg, calls, text(SHIP_LOCK)))

        # 2. live ship.lock -> the scheduled backup runs nothing and frees its own lock
        clear(); write_lock(SHIP_LOCK, child.pid); scheduled_backup.main()
        check("backup refuses live ship.lock", not calls and "skipped: ship.py is running" in logtext()
              and not os.path.exists(BACKUP_LOCK), "calls=%s log=%r" % (calls, logtext()))

        # 3. live backup.lock (another scheduled backup) -> skip
        clear(); write_lock(BACKUP_LOCK, child.pid); scheduled_backup.main()
        check("backup refuses live backup.lock", not calls and "another scheduled backup" in logtext()
              and text(BACKUP_LOCK) == str(child.pid), "calls=%s log=%r" % (calls, logtext()))

        # 4. the race of the review: a ship starts while backup_local runs -> no push
        clear()
        def cmd_ship_starts(cmd):
            calls.append(cmd[1])
            if cmd[1] == "backup_local.py": write_lock(SHIP_LOCK, child.pid)
            return 0, "stub"
        scheduled_backup.run_cmd = cmd_ship_starts
        try: scheduled_backup.main()
        finally: scheduled_backup.run_cmd = fake_cmd
        check("ship mid-backup stops the push", calls == ["backup_local.py"] and "skipped backup_to_fork.py" in logtext(),
              "calls=%s log=%r" % (calls, logtext().splitlines()[-1:]))

        # 5. ship waits for a live backup.lock: refuses after the wait limit, goes on once the holder is gone
        clear(); write_lock(BACKUP_LOCK, child.pid)
        ship.BACKUP_WAIT_S, ship.BACKUP_POLL_S = 0.3, 0.05
        t0 = time.time(); msg = ship_main(); dt = time.time() - t0
        check("ship waits on live backup.lock", msg is not None and "still holds" in msg and not calls
              and not os.path.exists(SHIP_LOCK), "exit=%r after %.2f s calls=%s" % (msg, dt, calls))
        child2 = sleeper(); time.sleep(0.2)
        clear(); write_lock(BACKUP_LOCK, child2.pid); ship.BACKUP_WAIT_S = 10
        threading.Timer(0.5, child2.terminate).start()
        t0 = time.time(); msg = ship_main(); dt = time.time() - t0
        check("ship goes on when backup ends", msg is None and calls == ["ship.run"] and 0.4 < dt < 5,
              "exit=%r after %.2f s calls=%s" % (msg, dt, calls))
        ship.BACKUP_WAIT_S, ship.BACKUP_POLL_S = 30 * 60, 5

        # 6. stale locks are taken over: dead pid, and a live pid younger than the lock (reused)
        held = []
        def run_records(): calls.append("ship.run"); held.append(text(SHIP_LOCK))
        ship.run = run_records
        try:
            stale = [("dead pid", gone, 0.0)] + ([("reused pid", me, 3600.0)] if sys.platform == "win32" else [])
            for why, pid, age in stale:
                clear(); del held[:]; write_lock(SHIP_LOCK, pid, age)
                msg = ship_main()
                check("ship takes stale lock (%s)" % why, msg is None and held == [str(me)] and not os.path.exists(SHIP_LOCK),
                      "exit=%r held-during-run=%s after=%s" % (msg, held, text(SHIP_LOCK)))
        finally: ship.run = fake_run
        clear(); write_lock(SHIP_LOCK, gone); write_lock(BACKUP_LOCK, gone)
        during = []
        def cmd_records(cmd): calls.append(cmd[1]); during.append(text(BACKUP_LOCK)); return 0, "stub"
        scheduled_backup.run_cmd = cmd_records
        try: scheduled_backup.main()
        finally: scheduled_backup.run_cmd = fake_cmd
        check("backup takes stale locks", calls == ["backup_local.py", "backup_to_fork.py"] and during == [str(me)] * 2
              and not os.path.exists(BACKUP_LOCK), "calls=%s backup.lock-during=%s" % (calls, during))

        # 7. released after an exception
        clear()
        def boom(*a): raise RuntimeError("boom")
        ship.run = boom
        try: ship.main(); raised = False
        except RuntimeError: raised = True
        finally: ship.run = fake_run
        check("ship releases after exception", raised and not os.path.exists(SHIP_LOCK), "raised=%s lock=%s" % (raised, text(SHIP_LOCK)))
        clear(); scheduled_backup.run_cmd = boom
        try: scheduled_backup.main(); raised = False
        except RuntimeError: raised = True
        finally: scheduled_backup.run_cmd = fake_cmd
        check("backup releases after exception", raised and not os.path.exists(BACKUP_LOCK), "raised=%s lock=%s" % (raised, text(BACKUP_LOCK)))

        # 8. atomic and owner-only: a second acquire fails; release never removes another holder's lock;
        #    a just-created lock with no pid yet counts as live, an old one as stale
        clear()
        a1 = shiplock.acquire(SHIP_LOCK); a2 = shiplock.acquire(SHIP_LOCK); shiplock.release(SHIP_LOCK)
        check("second acquire refused", a1 and not a2 and not os.path.exists(SHIP_LOCK), "first=%s second=%s" % (a1, a2))
        clear(); write_lock(SHIP_LOCK, child.pid); shiplock.release(SHIP_LOCK)
        check("release keeps others' lock", text(SHIP_LOCK) == str(child.pid), "lock=%s" % text(SHIP_LOCK))
        clear(); open(SHIP_LOCK, "w").close(); young = shiplock.state(SHIP_LOCK)
        t = time.time() - 60; os.utime(SHIP_LOCK, (t, t)); old = shiplock.state(SHIP_LOCK)
        check("empty lock: young live, old stale", young[0] == shiplock.LIVE and old[0] == shiplock.STALE,
              "young=%s old=%s" % (young, old))
    except Exception as e:                      # a check that crashes is a FAIL verdict, not a harness error
        import traceback; traceback.print_exc()
        check("no exception", False, repr(e))
    finally:
        for p in (child, child2):
            if p is not None and p.poll() is None: p.terminate(); p.wait()
        shutil.rmtree(TMP, ignore_errors=True)
    n = sum(results)
    print("checks: %d/%d ok" % (n, len(results)))
    print("PASS" if n == len(results) else "FAIL")
    return 0 if n == len(results) else 1

if __name__ == "__main__":
    sys.exit(main())
