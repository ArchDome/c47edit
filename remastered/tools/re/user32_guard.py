"""Keep a test game's hands off the owner's real mouse and focus (2026-12-05: H2 / BM test runs clipped the owner's
cursor to a small box). The calls that reach OUTSIDE the game process - clipping or moving the shared cursor, taking
the foreground / focus / mouse capture - become no-ops at their entry in THIS game's copy of user32 (copy-on-write:
every other program keeps the real ones), so every caller in the game (exe, renderer, DLLs) is covered, unlike
import-table patching. Same stubs as headless.py (STUB_CODE / USER32_NOOPS).

    from user32_guard import guard
    guard(pid)          # right after ResumeThread: waits for user32 in the game (polls 1 ms), patches, returns the list
    check_clip()        # -> (clip rect, virtual screen rect), both in physical pixels; equal = nothing clipped
"""
import ctypes, os, struct, time
from ctypes import wintypes

STUBS = {
    "ClipCursor":          "b801000000c20400",   # mov eax,1 ; ret 4      (TRUE, cursor untouched)
    "SetCursorPos":        "b801000000c20800",   # mov eax,1 ; ret 8
    "SetForegroundWindow": "b801000000c20400",
    "BringWindowToTop":    "b801000000c20400",
    "SetActiveWindow":     "31c0c20400",         # xor eax,eax ; ret 4    (previous: none)
    "SetFocus":            "31c0c20400",
    "SetCapture":          "31c0c20400",
}

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
u32 = ctypes.WinDLL("user32", use_last_error=True)
va = ctypes.c_void_p
k32.OpenProcess.restype = wintypes.HANDLE
k32.VirtualProtectEx.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
k32.WriteProcessMemory.argtypes = [wintypes.HANDLE, va, ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, va, ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.FlushInstructionCache.argtypes = [wintypes.HANDLE, va, ctypes.c_size_t]
k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

class _ME32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("th32ModuleID", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                ("GlblcntUsage", wintypes.DWORD), ("ProccntUsage", wintypes.DWORD), ("modBaseAddr", ctypes.c_void_p),
                ("modBaseSize", wintypes.DWORD), ("hModule", ctypes.c_void_p), ("szModule", ctypes.c_wchar * 256),
                ("szExePath", ctypes.c_wchar * 260)]

def _user32_base(pid, timeout=30):
    t = time.time()
    while time.time() - t < timeout:
        snap = k32.CreateToolhelp32Snapshot(0x8 | 0x10, pid)            # SNAPMODULE | SNAPMODULE32
        if snap and snap != wintypes.HANDLE(-1).value:
            me = _ME32(); me.dwSize = ctypes.sizeof(me)
            ok = k32.Module32FirstW(wintypes.HANDLE(snap), ctypes.byref(me))
            while ok:
                if me.szModule.lower() == "user32.dll" and (me.modBaseAddr or 0) < 0x80000000:
                    k32.CloseHandle(wintypes.HANDLE(snap)); return me.modBaseAddr
                ok = k32.Module32NextW(wintypes.HANDLE(snap), ctypes.byref(me))
            k32.CloseHandle(wintypes.HANDLE(snap))
        time.sleep(0.001)
    raise TimeoutError("user32 not loaded in the game")

_EXPORTS = None
def _exports():
    """RVAs of the stubbed functions in the 32-bit user32 (the games are 32-bit)."""
    global _EXPORTS
    if _EXPORTS is None:
        import pefile
        path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "user32.dll")   # read only
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
        _EXPORTS = {e.name.decode(): e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name and e.name.decode() in STUBS}
        pe.close()
    return _EXPORTS

def guard(pid, timeout=30):
    """Patch the game's user32 entries (see module doc). Returns the names patched; raises if any write fails."""
    h = k32.OpenProcess(0x0008 | 0x0010 | 0x0020 | 0x0400, False, pid)    # VM_OPERATION | VM_READ | VM_WRITE | QUERY
    if not h: raise OSError("OpenProcess %d" % ctypes.get_last_error())
    try:
        base = _user32_base(pid, timeout); done = []
        for name, rva in _exports().items():
            code = bytes.fromhex(STUBS[name]); addr = base + rva
            old = wintypes.DWORD()
            if not k32.VirtualProtectEx(h, addr, len(code), 0x40, ctypes.byref(old)):
                raise OSError("VirtualProtectEx %s %d" % (name, ctypes.get_last_error()))
            n = ctypes.c_size_t()
            ok = k32.WriteProcessMemory(h, addr, code, len(code), ctypes.byref(n))
            k32.VirtualProtectEx(h, addr, len(code), old.value, ctypes.byref(old))
            if not ok: raise OSError("WriteProcessMemory %s %d" % (name, ctypes.get_last_error()))
            buf = ctypes.create_string_buffer(len(code))
            k32.ReadProcessMemory(h, addr, buf, len(code), ctypes.byref(n))
            if buf.raw != code: raise OSError("stub for %s did not stick" % name)
            done.append(name)
        k32.FlushInstructionCache(h, None, 0)
        return done
    finally:
        k32.CloseHandle(h)

def check_clip():
    """(clip rect, virtual screen rect) in physical pixels. A test run must leave them equal."""
    try: ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))   # per-monitor v2 for this thread
    except Exception: pass
    r = wintypes.RECT(); u32.GetClipCursor(ctypes.byref(r))
    g = u32.GetSystemMetrics
    vs = (g(76), g(77), g(76) + g(78), g(77) + g(79))
    return (r.left, r.top, r.right, r.bottom), vs

def release_clip():
    """ClipCursor(NULL) from our own process: frees the owner's cursor if something clipped it anyway."""
    return bool(u32.ClipCursor(None))

if __name__ == "__main__":
    print(check_clip())
