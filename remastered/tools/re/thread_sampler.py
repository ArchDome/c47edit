"""Sampling profiler for a 32-bit game thread (load-speed lane, 2026-12-08): every `period` s the thread is suspended, its
EIP read (Wow64GetThreadContext) plus the first `depth` stack dwords that point into a loaded module (return-address
heuristic), then resumed. report() -> hot modules + offsets of EIP, and which modules appear anywhere on the sampled
stacks (e.g. how often c47menu.asi code is under the engine during a level load).

    s = Sampler(g.p, tid); s.start(); ...; s.stop(); print(s.report(modules))
"""
import ctypes, threading, time, collections, struct
from ctypes import wintypes
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

class WOW64_CONTEXT(ctypes.Structure):
    _fields_ = [("ContextFlags", wintypes.DWORD), ("pad", ctypes.c_ubyte * (0xB8 - 4)), ("Eip", wintypes.DWORD),
                ("SegCs", wintypes.DWORD), ("EFlags", wintypes.DWORD), ("Esp", wintypes.DWORD), ("rest", ctypes.c_ubyte * 0x200)]

k32.OpenThread.restype = wintypes.HANDLE
k32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.SuspendThread.argtypes = [wintypes.HANDLE]; k32.ResumeThread.argtypes = [wintypes.HANDLE]
try: SUSPEND = k32.Wow64SuspendThread
except AttributeError: SUSPEND = k32.SuspendThread       # Wine has no Wow64SuspendThread (Linux test lanes, 2026-12-24)
SUSPEND.argtypes = [wintypes.HANDLE]
k32.Wow64GetThreadContext.argtypes = [wintypes.HANDLE, ctypes.POINTER(WOW64_CONTEXT)]

class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long), ("dwFlags", wintypes.DWORD)]

def threads(pid):
    """Thread ids of pid, oldest first as the snapshot lists them (the first is the main thread)."""
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(4, 0); te = THREADENTRY32(); te.dwSize = ctypes.sizeof(te); out = []
    ok = k32.Thread32First(snap, ctypes.byref(te))
    while ok:
        if te.th32OwnerProcessID == pid: out.append(te.th32ThreadID)
        ok = k32.Thread32Next(snap, ctypes.byref(te))
    k32.CloseHandle(snap); return out

class Sampler:
    def __init__(self, proc, tid, period=0.002, depth=256):
        self.p = proc; self.h = k32.OpenThread(0x0002 | 0x0008 | 0x0040, False, tid)   # SUSPEND_RESUME | GET_CONTEXT | QUERY
        self.period = period; self.depth = depth; self.samples = []; self._stop = threading.Event(); self.on = threading.Event()

    def _run(self):
        ctx = WOW64_CONTEXT()
        while not self._stop.is_set():
            if not self.on.is_set(): time.sleep(0.001); continue
            if SUSPEND(self.h) == 0xFFFFFFFF: break
            try:
                ctx.ContextFlags = 0x00010001                    # WOW64_CONTEXT_CONTROL
                if k32.Wow64GetThreadContext(self.h, ctypes.byref(ctx)):
                    try: stk = self.p.read(ctx.Esp, self.depth * 4)
                    except OSError: stk = b""
                    self.samples.append((ctx.Eip, struct.unpack("<%dI" % (len(stk) // 4), stk)))
            finally:
                k32.ResumeThread(self.h)
            time.sleep(self.period)

    def start(self): self.t = threading.Thread(target=self._run, daemon=True); self.t.start()
    def stop(self): self._stop.set(); self.t.join(2)

    def report(self, modules, top=12):
        """modules: {name: base}. Sizes are guessed from the next base (good enough for attribution)."""
        bases = sorted((b, n) for n, b in modules.items())
        def where(a):
            lo = None
            for b, n in bases:
                if b <= a: lo = (b, n)
                else: break
            if lo and a - lo[0] < 0x2000000: return lo[1], a - lo[0]
            return None, a
        n = len(self.samples); eip = collections.Counter(); emod = collections.Counter(); onstack = collections.Counter(); firstp = collections.Counter(); chains = collections.Counter()
        for e, stk in self.samples:
            m, off = where(e); emod[m] += 1; eip[(m, off & ~0xf)] += 1
            chain = [(m, off)] if m and m.endswith(".asi") else []
            seen = {m}; first = m.endswith(".asi") if m else False
            if first: firstp[(m, off & ~0xf)] += 1
            for v in stk:
                if v < 0x10000: continue
                mm, oo = where(v)
                if mm and mm.endswith(".asi"):
                    seen.add(mm)
                    if len(chain) < 4: chain.append((mm, oo))
                    if not first: firstp[(mm, oo)] += 1; first = True
            if chain: chains[tuple(chain)] += 1
            for s in seen:
                if s: onstack[s] += 1
        lines = ["%d samples" % n, "EIP by module: " + ", ".join("%s %d%%" % (m, 100 * c // max(n, 1)) for m, c in emod.most_common(8)),
                 "plugin code anywhere on the stack: " + (", ".join("%s %d%%" % (m, 100 * c // max(n, 1)) for m, c in onstack.most_common() if m.endswith(".asi")) or "none"),
                 "top plugin frames: " + ", ".join("%s+%#x %d" % (m, o, c) for (m, o), c in firstp.most_common(top)),
                 "top plugin chains: " + " | ".join(" < ".join("%s+%#x" % (m[:-4], o) for m, o in ch) + " x%d" % c for ch, c in chains.most_common(8)),
                 "hot EIPs: " + ", ".join("%s+%#x %d" % (m, o, c) for (m, o), c in eip.most_common(top))]
        return "\n".join(lines)
