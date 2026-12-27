"""Holds the ship lock while the owner plays (any hitman.exe under J:/GameDev/C47/playtests/), so no new test game starts.
Lets go 60 s after the owner's last game closed (they often start it again at once). Never stops any process."""
import sys, time, ctypes, datetime
from ctypes import wintypes as w
sys.path.insert(0, "J:/GameDev/C47/tools")
import shiplock
L = "J:/GameDev/C47/tools/test-results/ship.lock"; ROOT = "j:\\gamedev\\c47\\playtests\\"
k = ctypes.WinDLL("kernel32"); ps = ctypes.WinDLL("psapi")
k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = (w.DWORD, w.BOOL, w.DWORD)
k.QueryFullProcessImageNameW.argtypes = (w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)); k.CloseHandle.argtypes = (w.HANDLE,)
def owner():
    a = (w.DWORD * 4096)(); n = w.DWORD(); ps.EnumProcesses(a, ctypes.sizeof(a), ctypes.byref(n))
    for pid in a[:n.value // 4]:
        h = k.OpenProcess(0x1000, False, pid)
        if not h: continue
        b = ctypes.create_unicode_buffer(1024); s = w.DWORD(1024)
        ok = k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(s)); k.CloseHandle(h)
        p = b.value.lower() if ok else ""
        if p.startswith(ROOT) and p.endswith("\\hitman.exe"): return pid
    return 0
def say(*x): print(datetime.datetime.now().strftime("%H:%M:%S"), *x, flush=True)
held = False; last = 0.0; seen = 0; end = time.time() + float(sys.argv[1]) * 3600
say("guard on")
try:
    while time.time() < end:
        pid = owner()
        if pid:
            last = time.time()
            if pid != seen: say("owner plays, pid", pid); seen = pid
            if not held and shiplock.acquire(L, tries=1): held = True; say("lock taken")
        elif held and time.time() - last > 60:
            shiplock.release(L); held = False; seen = 0; say("owner closed, lock let go")
        time.sleep(2)
finally:
    if held: shiplock.release(L)
    say("guard off")
