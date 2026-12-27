"""Linux test lanes on this PC (WSL + Wine, tools/linux, tasks/notes/linux-wine.md) as extra workers for tests/run_all.py.

Each lane has its own Wine prefix, its own copy of the TEST install and its own hidden display, so a RUN_ALONE test is
alone in its lane while other lanes and this PC's own game slots keep working. Rendering is done by the CPU (llvmpipe).
- Only tests listed in tests/LINUX_OK.txt go there (they passed there; made by linux/lane_batch.sh over the whole suite).
- A lane's PASS counts. Anything else (fail, crash, timeout, a skip) proves nothing: the test then runs on Windows, and only
  that result counts, so a Linux difference can cost time but never a wrong FAIL.
- One run_all at a time uses the lanes (they share one copy of mod/ and plugins/); a second one runs without them.
env C47_LINUX=0 switches them off; C47_LINUX="3 4" uses only those lanes (default: 1 2 3 4, those that are set up).
"""
import ctypes, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
OK_LIST = os.path.join(HERE, "tests", "LINUX_OK.txt")
# --exec: with "--" a Linux shell expands $1, $n .. first, and every lane call ran with empty arguments (2026-12-24)
WSL = ["wsl.exe", "-d", "C47-Ubuntu", "-u", "c47", "--exec"]
PASS_ENV = ("C47_SHIP_RUN", "C47_IGNORE_SHIP_LOCK", "C47_CRASHLOG")     # handed on to the test in the lane
BUSY = 75                                                  # lane_run.sh: another program holds the lane
_mutex = None

class Busy(Exception): pass

def ok_tests():
    """Test files that may run on a lane: {"tests\\test_x.py", ...}."""
    try: ls = open(OK_LIST, encoding="utf-8").read().splitlines()
    except OSError: return set()
    names = [l.split("#")[0].strip() for l in ls]
    return {os.path.join("tests", n + ".py") for n in names if n}

def lin(path):
    """J:\\x\\y -> /mnt/j/x/y"""
    p = os.path.abspath(path); return "/mnt/" + p[0].lower() + p[2:].replace("\\", "/")

def _wsl(args, timeout):
    # wsl.exe sits outside the job: it is given its own hidden console, so nothing pops up on the owner's screen
    r = subprocess.run(WSL + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout, creationflags=0x08000000)
    return r.returncode, r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")

def claim():
    """The lanes this run may use, as a list ([] = none). Holds the machine-wide claim until this process ends."""
    global _mutex
    want = os.environ.get("C47_LINUX", "1 2 3 4").split()
    if want == ["0"] or not want or not ok_tests(): return []
    try: rc, out = _wsl(["bash", "-c", "ls -d ~/c47/lane*/prefix"], 60)
    except (OSError, subprocess.TimeoutExpired): return []
    have = [n for n in want if n.isdigit() and "/lane%s/prefix" % n in out]
    if not have: return []
    k = ctypes.WinDLL("kernel32"); k.CreateMutexW.restype = ctypes.c_void_p
    k.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    _mutex = k.CreateMutexW(None, False, "Local\\C47LinuxLanes")
    if k.WaitForSingleObject(_mutex, 0) not in (0, 0x80):
        print("Linux lanes not used: another test run has them", flush=True); return []
    return have

def sync(lanes):
    """Make the lanes match this checkout (tools, mod, plugins, TEST install). Returns seconds; raises RuntimeError."""
    t = time.time()
    rc, out = _wsl(["bash", lin(os.path.join(HERE, "linux", "lane_sync.sh")), lin(C47)] + lanes, 900)
    if rc: raise RuntimeError("lane_sync failed (%d): %s" % (rc, out.strip()[-400:]))
    return time.time() - t

def run_test(cmd, timeout, lane):
    """cmd like run_all's, ["tests\\test_x.py", args...]. Returns (exit code, output). Raises Busy when the lane is taken."""
    env = ["%s=%s" % (k, os.environ[k]) for k in PASS_ENV if os.environ.get(k)]
    sh = 'n=$1; t=$2; shift 2; timeout -k 10 "$t" bash ~/c47/bin/lane_run.sh "$n" "$@"; rc=$?; ' \
         '[ $rc = 124 ] || [ $rc = 137 ] && bash ~/c47/bin/lane_stop.sh "$n" >/dev/null 2>&1; exit $rc'
    try:
        rc, out = _wsl(["env", "C47_LANE_NOWAIT=1"] + env + ["bash", "-c", sh, "lane", lane, str(int(timeout)),
                        cmd[0].replace("\\", "/")] + [a.replace("\\", "/") for a in cmd[1:]], timeout + 60)
    except subprocess.TimeoutExpired: return 124, "the lane did not answer in %d s" % (timeout + 60)
    if rc == BUSY: raise Busy("lane %s is taken" % lane)
    return rc, "\n".join(l for l in out.splitlines() if not l.startswith("lane %s: " % lane))
