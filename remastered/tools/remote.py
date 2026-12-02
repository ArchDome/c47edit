"""Second test machine: the owner's laptop runs headless tests for tools/tests/run_all.py (4 more game slots).
Details: tools/re/HEADLESS.md, "Second machine (the laptop)".

  - ssh host alias c47laptop (env C47_REMOTE_HOST), a locked-down standard account with key login only. The laptop
    holds the runner bundle (tools/make_runner_bundle.py) at C:\\GameDev\\C47 with its own Python (python\\python.exe).
  - Every checkout (main, each worktree) gets its own folder there, C:\\GameDev\\C47-slots\\<checkout folder name>:
    sync() sends only the files that differ (size + whole-second mtime) in ONE tar stream over ssh; a new folder
    starts as a copy of the bundle made on the laptop itself. A sync with nothing to send takes about a second.
  - Laptop games are limited across every session on this PC by named mutexes Local\\C47LaptopSlot0..3 (one per
    test; env C47_REMOTE_SLOTS). On the laptop itself headless.py's own slots cap the games (a test with two games
    waits there for its second).
  - env C47_REMOTE=0: never use the laptop. Unreachable laptop = local only, silently.
  - tools/remote_agent.py is the laptop half; it is sent with every call, never installed there. It keeps
    C:\\GameDev\\C47-slots\\status.json current (busy slots, last 20 results) for the owner's window on the laptop
    (tools/laptop_viewer, copied to C47-slots\\viewer by every sync) and obeys its pause flag: Paused.
    env C47_SESSION: the sender name that window shows (default: the checkout folder name).

python remote.py sync          push this checkout's changed files to its laptop folder
python remote.py run tests/test_lockstep.py [args]   one test on the laptop (output, exit code, test-results back)
python remote.py list          checkout folders on the laptop (last sync)
python remote.py drop <name>   delete a checkout's laptop folder (e.g. after its worktree was removed)
"""
import ctypes, io, json, os, shutil, subprocess, sys, tarfile, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import remote_agent
from make_runner_bundle import PARTS, SKIP_DIRS

HOST = os.environ.get("C47_REMOTE_HOST", "c47laptop")
BASE = r"C:\GameDev\C47"                                  # the runner bundle on the laptop (and its Python)
PY = BASE + r"\python\python.exe"
SLOTS_DIR = r"C:\GameDev\C47-slots"
NAME = os.path.basename(os.path.normpath(C47))            # "C47" for the main checkout, else the worktree's name
ROOT = SLOTS_DIR + "\\" + NAME
N = int(os.environ.get("C47_REMOTE_SLOTS", "4"))
SESSION = os.environ.get("C47_SESSION", NAME)            # who sent a test, as the laptop window shows it
# runs the agent sent on stdin; no & | < > ^ or nested quotes, so cmd.exe (the laptop's ssh shell) passes it as is
BOOT = PY + " -c \"import sys;b=sys.stdin.buffer;n=int(b.readline());exec(compile(b.read(n),'c47agent','exec'))\""
# environment a test may depend on (headless / plugin switches); paths of this PC (C47_GAME) are left out
ENV_PREFIXES = ("C47_", "RR_", "C47GFX_")
ENV_SKIP = {"C47_GAME", "C47_REMOTE", "C47_REMOTE_HOST", "C47_REMOTE_SLOTS", "C47_SESSION", "C47_REMOTE_CRASHLOG"}
# synced on top of the runner bundle's parts: tests read build/release (test_dinner, re/place_near_post.py copies a
# release level into the TEST install) - the first ship over the laptop, 2026-12-01, failed 3 tests without it
SYNC_PARTS = PARTS + [os.path.join("build", "release")]
# files from beside the checkout, synced into C47-slots itself at the same relative place: re/testcopy.py imports
# c47_to_glb from <checkout>/../mind palace/tools (5 tests failed without it on the laptop, 2026-11-30)
SHARED = ["mind palace/tools/c47_to_glb.py"]
# a laptop test gets at most this long (the laptop agent shortens it further to 3x the test's last passing time
# there); a hung laptop test then costs minutes, not run_all's 15 (three 870 s timeouts in the 2026-12-01 ship)
REMOTE_TIMEOUT = int(os.environ.get("C47_REMOTE_TIMEOUT", "300"))
# tests that stay on this PC whatever their RUN_ALONE says (with the reason)
LOCAL_ONLY = {
    "test_remote_agent.py": "tests this PC's link to the laptop (with a fake laptop)",
    "test_testdeps.py": "needs the git checkout (the laptop's copy has no .git)",
}
# ... and every test that takes screenshots: over ssh the laptop's games run in a non-interactive window station and
# their captures come out empty (973-byte PNGs on 2026-11-30, test_anisotropy's shot missing on 2026-12-01)
SHOT_MARKS = (".shot(", "screenshot(", "menu_px(", "menu_cursor(", "PrintWindow")
k32 = ctypes.windll.kernel32
k32.CreateMutexW.restype = wintypes.HANDLE
k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.ReleaseMutex.argtypes = [wintypes.HANDLE]

def _ssh(*extra, timeout_connect=5):
    return [shutil.which("ssh") or "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=%d" % timeout_connect,
            "-o", "LogLevel=ERROR", "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=4", HOST] + list(extra)

_agent_src = None
def _agent_header(args):
    global _agent_src
    if _agent_src is None: _agent_src = open(os.path.join(HERE, "remote_agent.py"), "rb").read()
    a = dict(args); a.setdefault("root", ROOT)
    return b"%d\n" % len(_agent_src) + _agent_src + json.dumps(a).encode() + b"\n"

def _call(args, payload=None, timeout=120):
    """One agent call: returns its raw stdout. payload(stdin) may stream more input after the header."""
    p = subprocess.Popen(_ssh(BOOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    import threading
    box = {}
    def reader():
        box["out"] = p.stdout.read(); box["err"] = p.stderr.read()
    th = threading.Thread(target=reader, daemon=True); th.start()
    try:
        p.stdin.write(_agent_header(args))
        if payload: payload(p.stdin)
        p.stdin.close()
    except OSError: pass
    th.join(timeout)
    if th.is_alive():
        p.kill(); th.join(5)
        raise RuntimeError("laptop call %s timed out after %d s" % (args.get("mode"), timeout))
    p.wait()
    if p.returncode != 0 and not box.get("out"):
        raise RuntimeError("laptop call %s failed (ssh %d): %s" % (args.get("mode"), p.returncode,
                                                                  (box.get("err") or b"").decode("utf-8", "replace").strip()[-400:]))
    return box["out"], p.returncode

_avail = None
def enabled():
    """True when the laptop may be used: not switched off (C47_REMOTE=0) and it answers ssh within 3 s."""
    global _avail
    if os.environ.get("C47_REMOTE", "1") == "0": return False
    if _avail is None:
        try:
            r = subprocess.run(_ssh("exit", timeout_connect=3), stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
            _avail = r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            _avail = False
    return _avail

def local_only(test_rel):
    """Why a test must run on this PC (None = the laptop may run it): RUN_ALONE tests, the LOCAL_ONLY list and tests
    that take screenshots (SHOT_MARKS in their source)."""
    base = os.path.basename(test_rel)
    if base in LOCAL_ONLY: return LOCAL_ONLY[base]
    try: src = open(os.path.join(HERE, test_rel), encoding="utf-8").read()
    except OSError: return "not a file"
    if any(l.startswith(("RUN_ALONE = True", "RUN_ALONE = \"")) for l in src.splitlines()): return "RUN_ALONE"
    if any(m in src for m in SHOT_MARKS): return "takes screenshots (empty over ssh)"
    return None

def _shared_local(rel):
    return os.path.join(os.path.dirname(C47), *rel.split("/"))

def _named_mutex(name):
    return k32.CreateMutexW(None, False, name)

def sync(verbose=True):
    """Make this checkout's laptop folder match it (synced parts only). One sync at a time per checkout.
    Returns a short status line; raises RuntimeError when the laptop could not be brought up to date."""
    lock = _named_mutex("Local\\C47LaptopSync_" + NAME)
    k32.WaitForSingleObject(lock, 600000)
    try:
        t0 = time.time()
        skip = sorted(SKIP_DIRS)
        mine = remote_agent.walk(C47, SYNC_PARTS, set(skip)); src = {}
        for rel in SHARED:
            p = _shared_local(rel)
            if os.path.isfile(p):
                st = os.stat(p); k = remote_agent.SHARED + rel
                mine[k] = [st.st_size, int(st.st_mtime)]; src[k] = p
        raw, _ = _call({"mode": "manifest", "base": BASE, "parts": SYNC_PARTS, "skip": skip, "shared": SHARED}, timeout=600)
        r = json.loads(raw)
        if r.get("paused"): raise Paused("laptop paused by its owner (lid closing): this PC only")
        theirs = r["files"]
        send = sorted(k for k, v in mine.items() if theirs.get(k) != v)
        delete = sorted(k for k in theirs if k not in mine)
        nbytes = sum(mine[k][0] for k in send)
        if send or delete:
            def payload(w):
                with tarfile.open(fileobj=w, mode="w|") as tf:
                    for k in send: tf.add(src.get(k) or os.path.join(C47, k), k, recursive=False)
            raw, _ = _call({"mode": "extract", "delete": delete}, payload, timeout=900)
            res = json.loads(raw)
            if res["errors"]:
                raise RuntimeError("laptop sync: %d file(s) not written, e.g. %s" % (len(res["errors"]), res["errors"][0]))
        msg = "laptop sync %s: %d file(s) sent (%.1f MB), %d deleted%s in %.1f s" % (
            NAME, len(send), nbytes / 1e6, len(delete), ", folder seeded from the bundle" if r.get("seeded") else "", time.time() - t0)
        if verbose: print(msg, flush=True)
        return msg
    finally:
        k32.ReleaseMutex(lock)

def remote_env():
    e = {k: v for k, v in os.environ.items() if k.startswith(ENV_PREFIXES) and k not in ENV_SKIP}
    # NO crash catcher on the laptop (C47_REMOTE_CRASHLOG=1 to force it): with headless.py's debugger thread
    # (watch.catch_crash) attached, laptop games sometimes never open their window - a lockstep game then waits for
    # frame 1 until the test times out. Found 2026-12-01 with tools/scratch/laptop_diag_lock.py: a normal game then a
    # lockstep game in one process, C47_CRASHLOG=1 -> the 2nd stalled (45 s "granting a frame", no window);
    # C47_CRASHLOG=0 -> both started in 5 s. Every "stall since ~22:00" run had it on. A laptop failure is re-run on
    # this PC, with the crash catcher, so crash reports aren't lost.
    e["C47_CRASHLOG"] = "1" if os.environ.get("C47_REMOTE_CRASHLOG") == "1" else "0"
    return e

class Paused(RuntimeError):
    """The owner pressed "Pause, I'm closing the laptop" in the laptop window: no new syncs or tests go there."""

class Busy(RuntimeError):
    """The laptop's own game slots are all taken by something remote.py didn't send (e.g. a run_all started there):
    nothing ran; try this PC."""

class Skip(RuntimeError):
    """This test failed or hung on the laptop within the last C47_REMOTE_BAD_FOR seconds (6 h; status.json "bad"):
    nothing ran; it belongs on this PC for now. A pass on the laptop clears it."""

def run_test(argv, timeout=900, slot="?"):
    """Run one test (argv relative to tools/, e.g. ["tests/test_lockstep.py"]) in this checkout's laptop folder.
    Returns (exit code, output text). Its new files under tools/test-results are copied back here. `slot` (the
    Slots index) is what the laptop window shows it under. Raises Paused when the laptop is paused, Busy when its
    game slots are held by something else (nothing ran in both cases). The test gets at most REMOTE_TIMEOUT there."""
    argv = [a.replace("/", "\\") for a in argv]
    t = max(60, min(timeout, REMOTE_TIMEOUT) - 30)
    env = remote_env(); env.setdefault("C47_SLOT_WAIT", "60")    # never sit 600 s on a laptop slot
    raw, ssh_rc = _call({"mode": "run", "argv": argv, "env": env, "timeout": t,
                         "slot": slot, "checkout": NAME, "session": SESSION}, timeout=t + 90)
    if raw.startswith(b"C47AGENT-PAUSED"): raise Paused("laptop paused by its owner (lid closing)")
    if raw.startswith(b"C47AGENT-BUSY"): raise Busy("laptop game slots held by another run there")
    if raw.startswith(b"C47AGENT-SKIP"): raise Skip("failed on the laptop lately: runs on this PC")
    nl = raw.find(b"\n")
    if not raw.startswith(b"C47AGENT ") or nl < 0:
        return 125, "laptop run gave no result (ssh exit %d): %s" % (ssh_rc, raw[:400].decode("utf-8", "replace"))
    rc, n = (int(x) for x in raw[9:nl].split())
    text = raw[nl + 1:nl + 1 + n].decode("utf-8", "replace")
    try:
        with tarfile.open(fileobj=io.BytesIO(raw[nl + 1 + n:]), mode="r:") as tf:
            for m in tf:
                if not m.isfile(): continue
                t = remote_agent._inside(HERE, m.name)
                os.makedirs(os.path.dirname(t), exist_ok=True)
                with open(t, "wb") as f: f.write(tf.extractfile(m).read())
                os.utime(t, (m.mtime, m.mtime))
    except (tarfile.TarError, OSError, ValueError) as e:
        text += "\n(laptop results not copied back: %s)" % e
    return rc, text.replace("\r\n", "\n")

class Slots:
    """The laptop's game slots as named mutexes on THIS PC (shared by every session and worktree here). A mutex
    belongs to the thread that took it: take and give back on the same thread. A dead holder's slot frees itself."""
    _h = None
    @classmethod
    def try_take(cls):
        """Index of a slot now held by this thread, or None when all are busy."""
        if cls._h is None: cls._h = [_named_mutex("Local\\C47LaptopSlot%d" % i) for i in range(N)]
        for i, h in enumerate(cls._h):
            if k32.WaitForSingleObject(h, 0) in (0, 0x80): return i
        return None
    @classmethod
    def give(cls, i):
        if i is not None: k32.ReleaseMutex(cls._h[i])

def local_free_slots():
    """How many of this PC's headless game slots (headless.py _Slots, Local\\C47HeadlessPlace%d) are free right now
    (a quick take-and-give-back of each)."""
    n = int(os.environ.get("C47_SLOTS", "4")); free = 0
    for i in range(n):
        h = _named_mutex("Local\\C47HeadlessPlace%d" % i)
        if k32.WaitForSingleObject(h, 0) in (0, 0x80): free += 1; k32.ReleaseMutex(h)
        k32.CloseHandle(h)
    return free

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    try:
        if a[0] == "sync": sync(); return
        if a[0] == "run" and len(a) > 1:
            sync()
            i = None
            while i is None:
                i = Slots.try_take()
                if i is None: time.sleep(0.5)
            try: rc, text = run_test(a[1:], slot=i)
            finally: Slots.give(i)
            print(text); sys.exit(rc)
    except (Paused, Busy, Skip) as e: sys.exit(str(e))
    if a[0] == "forget":                    # clear the "failed on the laptop lately" marks (after fixing the cause)
        raw, _ = _call({"mode": "forget", "tests": a[1:]}); print(raw.decode()); return
    if a[0] == "list":
        raw, _ = _call({"mode": "list", "root": SLOTS_DIR})
        for n, t in sorted(json.loads(raw).items()): print("%-30s %s" % (n, time.strftime("%Y-%m-%d %H:%M", time.localtime(t))))
    elif a[0] == "drop" and len(a) == 2:
        _call({"mode": "drop", "root": SLOTS_DIR + "\\" + a[1]}); print("dropped", a[1])
    else: sys.exit(__doc__)

if __name__ == "__main__":
    main()
