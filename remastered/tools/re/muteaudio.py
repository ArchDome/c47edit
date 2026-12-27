"""Mute ONE process's Windows audio session (Core Audio through ctypes: no pip, no downloads).

A headless test game that keeps its sound (sound=True: Sound.dll / counters / the death jingle) must not be audible to the
owner. mute_pid(pid) sets ISimpleAudioVolume::SetMute(TRUE) on every audio session of exactly that process id on the default
render endpoint; start_muter(pid, hproc) does it on a daemon thread (every 0.5 s for the first 20 s - the session appears when
the game plays its first sound - then every 2 s) until the process ends. It never touches the system master volume, the
default device, or any other process. Escape hatch: environment C47_TEST_AUDIBLE=1 (nothing is muted). While a recorder
holds the pid (hold(pid), tools/procloop.py) the muter leaves it alone: a process loopback records what is left after the
session's mute, so muting in between cuts the recording into pieces (footstep test, 2026-12-24).

    python tools/re/muteaudio.py --selftest      starts a silent tone player in a child process and checks IsMuted for its pid
"""
import ctypes, os, sys, threading, time
from ctypes import wintypes

HRESULT = ctypes.c_long


class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]


def guid(s):
    s = s.strip("{}").replace("-", "")
    g = GUID(); g.a = int(s[0:8], 16); g.b = int(s[8:12], 16); g.c = int(s[12:16], 16)
    for i in range(8): g.d[i] = int(s[16 + 2 * i:18 + 2 * i], 16)
    return g


CLSID_MMDeviceEnumerator = guid("BCDE0395-E52F-467C-8E3D-C4579291692E")
IID_IMMDeviceEnumerator = guid("A95664D2-9614-4F35-A746-DE8DB63617E6")
IID_IAudioSessionManager2 = guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F")
IID_IAudioSessionControl2 = guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D")
IID_ISimpleAudioVolume = guid("87CE5498-68D6-44E5-9215-6DA47EF883D8")

ole32 = ctypes.OleDLL("ole32") if os.name == "nt" else None
k32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None


def _fn(obj, index, *argtypes):
    """Method `index` of a COM object pointer (a c_void_p value): HRESULT f(this, *args)."""
    vt = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    return ctypes.WINFUNCTYPE(HRESULT, ctypes.c_void_p, *argtypes)(vt[index])


def _release(obj):
    if obj and obj.value: _fn(obj, 2)(obj)


def _check(hr, what):
    if hr < 0: raise OSError("%s failed: HRESULT %#x" % (what, hr & 0xffffffff))


class _Com:
    """CoInitializeEx for this thread (balanced in __exit__)."""
    def __enter__(self):
        hr = ole32.CoInitializeEx(None, 0)          # COINIT_MULTITHREADED; S_FALSE (1) = already initialised, still balanced
        self.ok = hr >= 0
        return self
    def __exit__(self, *a):
        if self.ok: ole32.CoUninitialize()


def _sessions(pid_filter=None):
    """[(pid, ISimpleAudioVolume pointer as c_void_p)] for the sessions of the default render endpoint. The caller releases
    the returned volume objects."""
    out = []
    enum = ctypes.c_void_p(); dev = ctypes.c_void_p(); mgr = ctypes.c_void_p(); se = ctypes.c_void_p()
    try:
        _check(ole32.CoCreateInstance(ctypes.byref(CLSID_MMDeviceEnumerator), None, 1 | 4,   # CLSCTX_INPROC_SERVER | LOCAL_SERVER
                                      ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(enum)), "CoCreateInstance(MMDeviceEnumerator)")
        _check(_fn(enum, 4, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(enum, 0, 1, ctypes.byref(dev)),   # eRender, eMultimedia
               "GetDefaultAudioEndpoint")
        _check(_fn(dev, 3, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
            dev, ctypes.byref(IID_IAudioSessionManager2), 23, None, ctypes.byref(mgr)), "Activate(IAudioSessionManager2)")
        _check(_fn(mgr, 5, ctypes.POINTER(ctypes.c_void_p))(mgr, ctypes.byref(se)), "GetSessionEnumerator")
        n = ctypes.c_int(0)
        _check(_fn(se, 3, ctypes.POINTER(ctypes.c_int))(se, ctypes.byref(n)), "GetCount")
        for i in range(n.value):
            ctl = ctypes.c_void_p(); ctl2 = ctypes.c_void_p(); vol = ctypes.c_void_p()
            try:
                if _fn(se, 4, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(se, i, ctypes.byref(ctl)) < 0: continue
                if _fn(ctl, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(
                        ctl, ctypes.byref(IID_IAudioSessionControl2), ctypes.byref(ctl2)) < 0: continue
                pid = wintypes.DWORD(0)
                if _fn(ctl2, 14, ctypes.POINTER(wintypes.DWORD))(ctl2, ctypes.byref(pid)) < 0: continue
                if pid_filter is not None and pid.value != pid_filter: continue
                if _fn(ctl, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(
                        ctl, ctypes.byref(IID_ISimpleAudioVolume), ctypes.byref(vol)) < 0: continue
                out.append((pid.value, vol))
            finally:
                _release(ctl2); _release(ctl)
    finally:
        _release(se); _release(mgr); _release(dev); _release(enum)
    return out


def mute_pid(pid):
    """Mute every audio session of `pid`. Returns the number of sessions now muted (0 = it has none yet)."""
    n = 0
    with _Com():
        for p, vol in _sessions(pid):
            try:
                if p != pid: continue                                   # (belt and braces: the filter already matched the pid)
                _check(_fn(vol, 5, wintypes.BOOL, ctypes.c_void_p)(vol, True, None), "SetMute")
                n += 1
            finally:
                _release(vol)
    return n


def unmute_pid(pid):
    """Un-mute every audio session of `pid` (Windows keeps a session's mute per program path between runs: a test game or
    python once muted stays muted, and a C47_TEST_AUDIBLE run or a process-loopback recording then gets silence).
    Returns the number of sessions now audible."""
    n = 0
    with _Com():
        for p, vol in _sessions(pid):
            try:
                if p != pid: continue
                _check(_fn(vol, 5, wintypes.BOOL, ctypes.c_void_p)(vol, False, None), "SetMute")
                n += 1
            finally:
                _release(vol)
    return n


def is_muted(pid):
    """True / False for the session(s) of `pid` (False if any is audible), None if it has no session."""
    state = None
    with _Com():
        for p, vol in _sessions(pid):
            try:
                m = wintypes.BOOL(0)
                if _fn(vol, 6, ctypes.POINTER(wintypes.BOOL))(vol, ctypes.byref(m)) >= 0:
                    state = bool(m.value) if state is None else (state and bool(m.value))
            finally:
                _release(vol)
    return state


IID_IAudioMeterInformation = guid("C02216F6-8C67-4B5B-9D00-D008E73E0064")


def peak_pid(pid):
    """The loudest peak (0..1) of `pid`'s audio sessions right now (IAudioMeterInformation::GetPeakValue on each session;
    tests: is a sound really coming out), None if it has no session. Muting does not stop the meter (it reads the
    session's own signal)."""
    best = None
    with _Com():
        enum = ctypes.c_void_p(); dev = ctypes.c_void_p(); mgr = ctypes.c_void_p(); se = ctypes.c_void_p()
        try:
            _check(ole32.CoCreateInstance(ctypes.byref(CLSID_MMDeviceEnumerator), None, 1 | 4,
                                          ctypes.byref(IID_IMMDeviceEnumerator), ctypes.byref(enum)), "CoCreateInstance(MMDeviceEnumerator)")
            _check(_fn(enum, 4, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(enum, 0, 1, ctypes.byref(dev)), "GetDefaultAudioEndpoint")
            _check(_fn(dev, 3, ctypes.POINTER(GUID), wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
                dev, ctypes.byref(IID_IAudioSessionManager2), 23, None, ctypes.byref(mgr)), "Activate(IAudioSessionManager2)")
            _check(_fn(mgr, 5, ctypes.POINTER(ctypes.c_void_p))(mgr, ctypes.byref(se)), "GetSessionEnumerator")
            n = ctypes.c_int(0)
            _check(_fn(se, 3, ctypes.POINTER(ctypes.c_int))(se, ctypes.byref(n)), "GetCount")
            for i in range(n.value):
                ctl = ctypes.c_void_p(); ctl2 = ctypes.c_void_p(); met = ctypes.c_void_p()
                try:
                    if _fn(se, 4, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(se, i, ctypes.byref(ctl)) < 0: continue
                    if _fn(ctl, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(ctl, ctypes.byref(IID_IAudioSessionControl2), ctypes.byref(ctl2)) < 0: continue
                    p = wintypes.DWORD(0)
                    if _fn(ctl2, 14, ctypes.POINTER(wintypes.DWORD))(ctl2, ctypes.byref(p)) < 0 or p.value != pid: continue
                    if _fn(ctl, 0, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p))(ctl, ctypes.byref(IID_IAudioMeterInformation), ctypes.byref(met)) < 0: continue
                    v = ctypes.c_float(0)
                    if _fn(met, 3, ctypes.POINTER(ctypes.c_float))(met, ctypes.byref(v)) >= 0: best = max(best or 0.0, v.value)
                finally:
                    _release(met); _release(ctl2); _release(ctl)
        finally:
            _release(se); _release(mgr); _release(dev); _release(enum)
    return best


def _alive(hproc):
    return k32.WaitForSingleObject(hproc, 0) == 0x102                       # WAIT_TIMEOUT: still running


_HELD = set(); _HOLD_LOCK = threading.Lock()


def hold(pid, on=True):
    """on: start_muter's thread stops muting `pid` (a mute pass under way ends first); off: it mutes again from its next
    pass (at most 2 s later)."""
    with _HOLD_LOCK: (_HELD.add if on else _HELD.discard)(pid)


def start_muter(pid, hproc):
    """Daemon thread: keep `pid` muted until it exits. No-op with C47_TEST_AUDIBLE=1 (returns None)."""
    if os.environ.get("C47_TEST_AUDIBLE") == "1" or os.name != "nt": return None
    def run():
        t0 = time.time()
        while _alive(hproc):
            try:
                with _HOLD_LOCK:
                    if pid not in _HELD: mute_pid(pid)
            except Exception: pass                                           # no audio device / no session yet: try again
            time.sleep(0.5 if time.time() - t0 < 20 else 2.0)
    th = threading.Thread(target=run, name="c47-mute-%d" % pid, daemon=True); th.start()
    return th


def _selftest():
    """A child process plays a (silent-level) tone for a few seconds through winmm/waveOut; the parent mutes exactly that pid and
    reads IsMuted back. Also checks that its own session (the parent, if any) was not muted by accident."""
    import subprocess
    child = subprocess.Popen([sys.executable, "-c", (
        "import ctypes, math, struct, time\n"
        "w = ctypes.WinDLL('winmm')\n"
        "class WF(ctypes.Structure): _fields_=[('t',ctypes.c_ushort),('ch',ctypes.c_ushort),('sr',ctypes.c_uint),('ab',ctypes.c_uint),"
        "('ba',ctypes.c_ushort),('bits',ctypes.c_ushort),('cb',ctypes.c_ushort)]\n"
        "wf = WF(1,1,11025,22050,2,16,0); h = ctypes.c_void_p()\n"
        "w.waveOutOpen(ctypes.byref(h), 0xFFFFFFFF, ctypes.byref(wf), 0, 0, 0)\n"
        "data = b''.join(struct.pack('<h', int(30*math.sin(i/11025*2*math.pi*220))) for i in range(11025*6))\n"
        "class HDR(ctypes.Structure): _fields_=[('d',ctypes.c_char_p),('bl',ctypes.c_uint),('br',ctypes.c_uint),('u',ctypes.c_void_p),"
        "('fl',ctypes.c_uint),('lo',ctypes.c_uint),('nx',ctypes.c_void_p),('rs',ctypes.c_void_p)]\n"
        "buf = ctypes.create_string_buffer(data); hd = HDR(ctypes.cast(buf, ctypes.c_char_p), len(data), 0, None, 0, 0, None, None)\n"
        "w.waveOutPrepareHeader(h, ctypes.byref(hd), ctypes.sizeof(hd)); w.waveOutWrite(h, ctypes.byref(hd), ctypes.sizeof(hd))\n"
        "time.sleep(8)\n")])
    ok = False; t0 = time.time(); before = None; n = 0
    try:
        while time.time() - t0 < 6 and not n:
            if before is None: before = is_muted(child.pid)
            n = mute_pid(child.pid)
            if not n: time.sleep(0.25)
        after = is_muted(child.pid)
        dt = time.time() - t0
        print("child pid %d: session before %s, muted %d session(s) after %.2f s, IsMuted now %s" % (child.pid, before, n, dt, after))
        me = is_muted(os.getpid())
        print("this process's own session (untouched): %s" % me)
        ok = n >= 1 and after is True and me is not True
    finally:
        child.kill()
    t1 = time.time(); is_muted(child.pid); print("one query takes %.3f s" % (time.time() - t1))
    print("PASS" if ok else "FAIL"); return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_selftest() if "--selftest" in sys.argv else 0)
