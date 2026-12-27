"""Is the owner playing right now? owner_game() = the pid of a hitman.exe that runs from a playtests/ folder, else 0 (about 5 ms).
headless.py waits for that game to close before a test game starts and ends its own games when it appears; run_all.py reads STOPPED in
a test's output as "not run". C47_OWNER_GAME="folder\\program.exe" names a stand-in (tests/test_owner_stop.py: never a fake
playtests\\hitman.exe, every other session's tests would stop for it). C47_PLAYTEST_GAME_OK=1 (a test on the owner's word in his folder): 0."""
import ctypes, os
from ctypes import wintypes

STOPPED = "stopped: the owner is playing"      # the line a stopped test ends with
EXIT = 75                                      # ... and its exit code (EX_TEMPFAIL: try again later)
_k = ctypes.WinDLL("kernel32") if os.name == "nt" else None      # its own handle: no argtypes shared with the other modules

class _PE(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD), ("heap", ctypes.c_size_t), ("module", wintypes.DWORD),
                ("threads", wintypes.DWORD), ("parent", wintypes.DWORD), ("pri", ctypes.c_long), ("flags", wintypes.DWORD), ("exe", ctypes.c_wchar * 260)]
if _k:
    _k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE; _k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    _k.Process32FirstW.argtypes = _k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PE)]
    _k.OpenProcess.restype = wintypes.HANDLE; _k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    _k.CloseHandle.argtypes = [wintypes.HANDLE]

def _path(pid):
    h = _k.OpenProcess(0x1000, False, pid)                        # PROCESS_QUERY_LIMITED_INFORMATION
    if not h: return ""
    try:
        b = ctypes.create_unicode_buffer(1024); n = wintypes.DWORD(1024)
        return b.value if _k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)) else ""
    finally: _k.CloseHandle(h)

def owner_game():
    if not _k or os.environ.get("C47_PLAYTEST_GAME_OK") == "1": return 0
    folder, exe = os.environ.get("C47_OWNER_GAME", "playtests\\hitman.exe").lower().rsplit("\\", 1)
    s = _k.CreateToolhelp32Snapshot(0x2, 0)
    if not s or s == ctypes.c_void_p(-1).value: return 0
    try:
        e = _PE(); e.size = ctypes.sizeof(e); ok = _k.Process32FirstW(s, ctypes.byref(e))
        while ok:
            if e.exe.lower() == exe and folder in _path(e.pid).lower().split("\\")[:-2]: return e.pid      # ...\playtests\044 ...\hitman.exe
            ok = _k.Process32NextW(s, ctypes.byref(e))
    finally: _k.CloseHandle(s)
    return 0

if __name__ == "__main__": print("the owner plays, pid %d" % owner_game() if owner_game() else "the owner is not playing")
