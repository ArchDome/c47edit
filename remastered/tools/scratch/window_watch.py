"""Log every window that opens or takes the front, with its program and the programs that started it.  window_watch.py [seconds]
Only looks; closes nothing."""
import ctypes as C, ctypes.wintypes as W, sys, time
u = C.WinDLL("user32"); k = C.WinDLL("kernel32")
class PE(C.Structure): _fields_ = [("n", W.DWORD), ("u", W.DWORD), ("pid", W.DWORD), ("h", C.c_size_t), ("m", W.DWORD), ("t", W.DWORD), ("pp", W.DWORD), ("p", C.c_long), ("f", W.DWORD), ("exe", W.WCHAR * 260)]
k.CreateToolhelp32Snapshot.restype = C.c_void_p
seen = {}
def snap():
    h = C.c_void_p(k.CreateToolhelp32Snapshot(2, 0)); e = PE(); e.n = C.sizeof(e); ok = k.Process32FirstW(h, C.byref(e))
    while ok: seen[e.pid] = (e.exe, e.pp); ok = k.Process32NextW(h, C.byref(e))
    k.CloseHandle(h)
def cmd(pid):
    k.OpenProcess.restype = C.c_void_p; h = k.OpenProcess(0x1000, False, pid)
    if not h: return ""
    b = C.create_unicode_buffer(600); n = W.DWORD(600); k.QueryFullProcessImageNameW(C.c_void_p(h), 0, b, C.byref(n)); k.CloseHandle(C.c_void_p(h)); return b.value
def chain(p):
    out = []
    for _ in range(9):
        if p not in seen: break
        out.append("%s(%d)" % (seen[p][0], p)); q = seen[p][1]
        if q == p or q == 0: break
        p = q
    return " <- ".join(out)
def wins():
    r = {}
    @C.WINFUNCTYPE(C.c_bool, W.HWND, W.LPARAM)
    def cb(h, l):
        if u.IsWindowVisible(h):
            c = C.create_unicode_buffer(90); t = C.create_unicode_buffer(90); p = W.DWORD(); u.GetClassNameW(h, c, 90); u.GetWindowTextW(h, t, 90); u.GetWindowThreadProcessId(h, C.byref(p)); r[h] = (p.value, c.value, t.value)
        return True
    u.EnumWindows(cb, 0); return r
end = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 50); snap(); old = wins(); fg = u.GetForegroundWindow(); n = 0
con = ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "PseudoConsoleWindow")
print(time.strftime("%H:%M:%S"), "watching", len(old), "windows", flush=True)
while time.time() < end:
    time.sleep(0.03); n += 1
    if n % 3 == 0: snap()
    now = wins(); f = u.GetForegroundWindow()
    for h, (p, c, t) in now.items():
        if h not in old: snap(); print(time.strftime("%H:%M:%S"), "NEW", "CONSOLE" if c in con else "", c, "|", t[:60] if c in con else "", "|", chain(p), "|", cmd(p), flush=True)
    if f != fg and f:
        p = W.DWORD(); u.GetWindowThreadProcessId(f, C.byref(p)); snap(); print(time.strftime("%H:%M:%S"), "FRONT", chain(p.value), flush=True)
    old, fg = now, f
