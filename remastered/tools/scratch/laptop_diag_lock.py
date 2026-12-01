"""tools/scratch/laptop_diag_lock.py - laptop diagnostic (sent over ssh, run with the runner checkout's tools): one game at a time, slot check bypassed.
Prints how far startup gets for a normal and a lockstep game, and on a stall: the game's CPU time, frame counters,
window, threads (faulthandler dumps every 30 s).
Usage (Git Bash; the laptop has the checkout synced in C:\\GameDev\\C47-slots\\<name>):
    ssh c47laptop "C:\\GameDev\\C47\\python\\python.exe -" < tools/scratch/laptop_diag_lock.py
Prepend a line `import os; os.environ["DIAG_CRASHLOG"]="0"` (and/or DIAG_TOOLS) to change the switches.
2026-12-01: C47_CRASHLOG=1 -> the 2nd (lockstep) game stalled without a window; =0 -> both started in ~5 s."""
import ctypes, os, sys, time
from ctypes import wintypes
os.environ["C47_NO_SLOTS"] = "1"
import faulthandler; faulthandler.dump_traceback_later(30, repeat=True)
CL = os.environ.get("DIAG_CRASHLOG", "1"); os.environ["C47_CRASHLOG"] = CL; print("C47_CRASHLOG", CL, flush=True)
TOOLS = os.environ.get("DIAG_TOOLS", r"C:\GameDev\C47-slots\runner\tools")
sys.path.insert(0, os.path.join(TOOLS, "re")); os.chdir(TOOLS)
import headless, struct
k32 = ctypes.windll.kernel32

def cpu(h):
    c, e, k, u = (wintypes.FILETIME() for _ in range(4))
    k32.GetProcessTimes(wintypes.HANDLE(h), ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u))
    f = lambda t: (t.dwHighDateTime << 32 | t.dwLowDateTime) / 1e7
    return round(f(k), 2), round(f(u), 2)

orig = headless.Game._startup
def wrapped(self, timeout):
    t0 = time.time()
    try:
        r = orig(self, timeout); print("  startup ok in %.1f s" % (time.time() - t0), flush=True); return r
    except Exception as e:
        print("  startup FAILED after %.1f s: %r" % (time.time() - t0, e), flush=True)
        try:
            h = self.hproc if hasattr(self, "hproc") else getattr(self, "_hproc", None)
            print("  attrs:", sorted(k for k in vars(self) if not k.startswith("__"))[:60], flush=True)
            print("  alive", self.alive(), "hwnd", self.hwnd, "desk", self.desk, flush=True)
            for name in ("_waits", "_budget"):
                a = getattr(self, name, None)
                if a: print("  %s = %d" % (name, struct.unpack("<i", self.p.read(a, 4))[0]), flush=True)
            ph = getattr(self.p, "h", None) or getattr(self.p, "handle", None)
            if ph:
                a = cpu(ph); time.sleep(3); b = cpu(ph); print("  cpu kernel/user", a, "->", b, "(3 s)", flush=True)
            print("  windows", headless.windows_of(self.pid, self.desk), flush=True)
        except Exception as e2: print("  (diag error %r)" % e2, flush=True)
        raise
headless.Game._startup = wrapped

for lock in (False, True):
    print("== Game C1_4 lock=%s" % lock, flush=True)
    t0 = time.time()
    try:
        g = headless.Game("C1_4", cmds=["god 1"], lock=lock, timeout=75)
        if lock: g.step(30)
        print("  ready + %s in %.1f s, game time %.2f" % ("30 frames" if lock else "running", time.time() - t0, g.time()), flush=True)
        g.close()
    except Exception as e:
        print("  ERROR %r" % e, flush=True)
