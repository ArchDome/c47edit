"""Keep test games silent for the owner: every audio session of a hitman.exe that runs from a test install is muted, on
EVERY active playback device (muteaudio.py looks at the default one only, every 0.5-2 s). Any other program, and the owner's own
game, is never touched. No sound recordings (procloop) while this runs: it mutes those too.
    python -u quiet_tests.py list      what has a sound session now, on which device
    python -u quiet_tests.py watch     mute, look again every 0.15 s; prints only what it had to mute"""
import ctypes, os, sys, time
from ctypes import wintypes
sys.path.insert(0, "J:/GameDev/C47/tools/re")
import muteaudio as M
P = ctypes.POINTER; V = ctypes.c_void_p
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = wintypes.HANDLE
k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, P(wintypes.DWORD)]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
def path_of(pid):
    h = k32.OpenProcess(0x1000, False, pid)
    if not h: return ""
    b = ctypes.create_unicode_buffer(1024); n = wintypes.DWORD(1024)
    ok = k32.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)); k32.CloseHandle(h)
    return b.value if ok else ""
def is_test(path):
    p = path.lower().replace("/", "\\")
    return p.startswith("j:\\gamedev\\c47") and p.endswith("\\hitman.exe") and "\\hitman codename 47 test\\" in p and "\\playtests\\" not in p
def each_session(f):
    """f(device number, pid, volume object, state) for every session on every active playback device."""
    enum = V(); col = V()
    M._check(M.ole32.CoCreateInstance(ctypes.byref(M.CLSID_MMDeviceEnumerator), None, 5, ctypes.byref(M.IID_IMMDeviceEnumerator), ctypes.byref(enum)), "enumerator")
    try:
        M._check(M._fn(enum, 3, ctypes.c_int, wintypes.DWORD, P(V))(enum, 0, 1, ctypes.byref(col)), "EnumAudioEndpoints")
        nd = wintypes.UINT(0); M._fn(col, 3, P(wintypes.UINT))(col, ctypes.byref(nd))
        for d in range(nd.value):
            dev, mgr, se = V(), V(), V()
            try:
                if M._fn(col, 4, wintypes.UINT, P(V))(col, d, ctypes.byref(dev)) < 0: continue
                if M._fn(dev, 3, P(M.GUID), wintypes.DWORD, V, P(V))(dev, ctypes.byref(M.IID_IAudioSessionManager2), 23, None, ctypes.byref(mgr)) < 0: continue
                if M._fn(mgr, 5, P(V))(mgr, ctypes.byref(se)) < 0: continue
                n = ctypes.c_int(0); M._fn(se, 3, P(ctypes.c_int))(se, ctypes.byref(n))
                for i in range(n.value):
                    c, c2, vol = V(), V(), V()
                    try:
                        if M._fn(se, 4, ctypes.c_int, P(V))(se, i, ctypes.byref(c)) < 0: continue
                        if M._fn(c, 0, P(M.GUID), P(V))(c, ctypes.byref(M.IID_IAudioSessionControl2), ctypes.byref(c2)) < 0: continue
                        pid = wintypes.DWORD(0); M._fn(c2, 14, P(wintypes.DWORD))(c2, ctypes.byref(pid))
                        st = ctypes.c_int(0); M._fn(c, 3, P(ctypes.c_int))(c, ctypes.byref(st))
                        if M._fn(c, 0, P(M.GUID), P(V))(c, ctypes.byref(M.IID_ISimpleAudioVolume), ctypes.byref(vol)) < 0: continue
                        f(d, pid.value, vol, st.value)
                    finally:
                        for o in (vol, c2, c): M._release(o)
            finally:
                for o in (se, mgr, dev): M._release(o)
    finally:
        M._release(col); M._release(enum)
def muted(vol):
    m = wintypes.BOOL(0); M._fn(vol, 6, P(wintypes.BOOL))(vol, ctypes.byref(m)); return bool(m.value)
def show(d, pid, vol, st): print("device %d pid %6d %s %s test=%s %s" % (d, pid, "playing" if st == 1 else "idle   ", "MUTED  " if muted(vol) else "audible", is_test(path_of(pid)), path_of(pid)))
def quiet(d, pid, vol, st):
    if muted(vol): return
    p = path_of(pid)
    if not is_test(p): return
    hr = M._fn(vol, 5, wintypes.BOOL, V)(vol, True, None)
    print(time.strftime("%H:%M:%S"), "muted" if hr >= 0 else "MUTE FAILED %#x" % (hr & 0xffffffff), "device", d, "pid", pid, p, flush=True)
# --- Windows calls us the moment a program opens a sound session (IAudioSessionNotification), before its first sound is mixed
IID_NOTE = M.guid("641DD20B-4D41-49CC-ABA3-174B9477BB08"); IID_UNK = M.guid("00000000-0000-0000-C000-000000000046")
def guid_eq(g, h): return bytes(g) == bytes(h)
QI = ctypes.WINFUNCTYPE(ctypes.c_long, V, P(M.GUID), P(V)); REF = ctypes.WINFUNCTYPE(wintypes.ULONG, V); MADE = ctypes.WINFUNCTYPE(ctypes.c_long, V, V)
def _qi(this, iid, out):
    if guid_eq(iid[0], IID_NOTE) or guid_eq(iid[0], IID_UNK): out[0] = this; return 0
    out[0] = None; return -2147467262
def _made(this, ctl):
    t = time.perf_counter(); c = V(ctl); c2, vol = V(), V()
    try:
        if M._fn(c, 0, P(M.GUID), P(V))(c, ctypes.byref(M.IID_IAudioSessionControl2), ctypes.byref(c2)) < 0: return 0
        pid = wintypes.DWORD(0); M._fn(c2, 14, P(wintypes.DWORD))(c2, ctypes.byref(pid)); p = path_of(pid.value)
        if not is_test(p): return 0
        if M._fn(c, 0, P(M.GUID), P(V))(c, ctypes.byref(M.IID_ISimpleAudioVolume), ctypes.byref(vol)) < 0: return 0
        was = muted(vol); hr = M._fn(vol, 5, wintypes.BOOL, V)(vol, True, None)
        LOG.append("%s new sound channel, pid %d, %s, hr %#x, %.1f ms: %s" % (time.strftime("%H:%M:%S"), pid.value, "was muted already" if was else "MUTED at once", hr & 0xffffffff, (time.perf_counter() - t) * 1000, p))
    except Exception as e: LOG.append("callback: %r" % e)
    finally: M._release(vol); M._release(c2)
    return 0
LOG = []
_f = (QI(_qi), REF(lambda t: 2), REF(lambda t: 1), MADE(_made))
_vt = (V * 4)(*[ctypes.cast(f, V) for f in _f]); _obj = (V * 1)(ctypes.addressof(_vt))
KEEP = []
def listen():
    """Register on every active playback device; the managers and enumerators stay alive in KEEP."""
    enum, col = V(), V()
    M._check(M.ole32.CoCreateInstance(ctypes.byref(M.CLSID_MMDeviceEnumerator), None, 5, ctypes.byref(M.IID_IMMDeviceEnumerator), ctypes.byref(enum)), "enumerator")
    M._check(M._fn(enum, 3, ctypes.c_int, wintypes.DWORD, P(V))(enum, 0, 1, ctypes.byref(col)), "EnumAudioEndpoints")
    nd = wintypes.UINT(0); M._fn(col, 3, P(wintypes.UINT))(col, ctypes.byref(nd))
    for d in range(nd.value):
        dev, mgr, se = V(), V(), V()
        if M._fn(col, 4, wintypes.UINT, P(V))(col, d, ctypes.byref(dev)) < 0: continue
        if M._fn(dev, 3, P(M.GUID), wintypes.DWORD, V, P(V))(dev, ctypes.byref(M.IID_IAudioSessionManager2), 23, None, ctypes.byref(mgr)) < 0: continue
        M._check(M._fn(mgr, 6, V)(mgr, ctypes.addressof(_obj)), "RegisterSessionNotification")
        M._fn(mgr, 5, P(V))(mgr, ctypes.byref(se)); n = ctypes.c_int(0); M._fn(se, 3, P(ctypes.c_int))(se, ctypes.byref(n))   # (starts the notices)
        KEEP.append((dev, mgr, se))
    M._release(col); M._release(enum); print(time.strftime("%H:%M:%S"), "listening on", len(KEEP), "playback devices", flush=True)
if __name__ == "__main__":
    with M._Com():
        if sys.argv[1:] == ["watch"]:
            listen()
            while True:
                try: each_session(quiet)
                except OSError as e: print(time.strftime("%H:%M:%S"), e, flush=True); time.sleep(2)
                while LOG: print(LOG.pop(0), flush=True)
                time.sleep(0.15)
        else: each_session(show)
