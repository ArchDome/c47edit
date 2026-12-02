"""tools/test-results/status.json - a small live status for a future dashboard, written by ship.py and
tests/run_all.py (read-modify-write, atomic replace; a reader never sees half a file):
  {"updated": "2026-12-02 14:03:11", "pid": 1234,
   "ship":  {"step": "test", "steps_done": ["plugins", "build"], "started": "...", "result": "running|OK|FAILED at test"},
   "tests": {"done": 40, "total": 64, "skipped": 70, "running": ["tests/test_x.py", ...], "slots_in_use": 3,
             "slots": 4, "pass": 39, "flaky": 1, "fail": 0, "last": "PASS tests/test_y.py 31 s"}}
"""
import json, os, threading, time
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-results")
PATH = os.path.join(RESULTS, "status.json")
_lock = threading.Lock()

def update(section, **fields):
    """Merge `fields` into status[section]; never raises (a status file must not break a ship)."""
    with _lock:
        try:
            try: st = json.load(open(PATH))
            except (OSError, ValueError): st = {}
            st.setdefault(section, {}).update(fields)
            st["updated"] = time.strftime("%Y-%m-%d %H:%M:%S"); st["pid"] = os.getpid()
            os.makedirs(RESULTS, exist_ok=True); tmp = PATH + ".%d.tmp" % os.getpid()
            with open(tmp, "w") as f: json.dump(st, f, indent=1)
            for _ in range(5):                    # a reader holding the file open on Windows: retry briefly
                try: os.replace(tmp, PATH); break
                except PermissionError: time.sleep(0.05)
            else: os.remove(tmp)
        except Exception: pass

def slots_in_use():
    """(in use, total) of this PC's headless game slots, or (None, total) if they can't be peeked."""
    n = int(os.environ.get("C47_SLOTS", "4"))
    try:
        import remote
        return n - remote.local_free_slots(), n
    except Exception: return None, n
