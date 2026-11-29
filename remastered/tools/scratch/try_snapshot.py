"""Scratch: quicksave/quickload by memory snapshot (feasibility). Lockstep holds the game between frames, so:
  1. snapshot every writable PRIVATE region (minus thread stacks and headless' own control memory) + the writable
     sections of the game's own DLLs
  2. 47 walks for a while
  3. write the snapshot back, run frames: does the game survive, and is 47 back where he was?
python scratch/try_snapshot.py [--no-private] [--level C1_2]"""
import ctypes, os, struct, sys, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, inject
import numpy as np
k32 = ctypes.windll.kernel32
OUT = os.path.join(TOOLS, "test-results", "snapshot"); os.makedirs(OUT, exist_ok=True)

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]

def writable_regions(h, maxaddr=0x7fff0000):
    import mem; a = 0x10000; m = mem.MEMORY_BASIC_INFORMATION(); out = []
    while a < maxaddr and k32.VirtualQueryEx(h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0
        if m.State == 0x1000 and m.Protect & 0xCC and not m.Protect & 0x100:     # RW / WC / ERW / EWC, no guard
            out.append((base, m.RegionSize, m.Type, m.AllocationBase or 0))
        a = base + m.RegionSize
    return out

class CTX(ctypes.Structure):          # WOW64_CONTEXT, only the fields we need (full size 0x2cc)
    _fields_ = [("ContextFlags", wintypes.DWORD), ("pad", ctypes.c_byte * 0xc0), ("Esp", wintypes.DWORD), ("rest", ctypes.c_byte * 0x208)]

def stack_pointers(pid):
    out = []
    for tid in inject.threads(pid):
        h = k32.OpenThread(0x0008, False, tid)
        c = CTX(); c.ContextFlags = 0x00010001                                   # CONTROL
        if h and k32.Wow64GetThreadContext(h, ctypes.byref(c)): out.append(c.Esp)
        if h: k32.CloseHandle(h)
    return out

level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
CRASH = []
g = headless.Game("C1_HongKong/%s.zip" % level, lock=True, cmds=["god 1"], crash=CRASH)
try:
    g.advance(2)
    mods = g.p.modules()
    own = ("hitmandlc.dlc", "system.dll", "enginedata.dll", "globals.dll", "gsc.dll", "locale.dll", "hitman.exe")
    own_ranges = []
    for n in own:
        if n in mods:
            import pe_util
            path = os.path.join(headless.GAME, {"hitmandlc.dlc": "HitmanDlc.dlc", "system.dll": "system.dll"}.get(n, n))
            if not os.path.exists(path):
                path = next((os.path.join(headless.GAME, f) for f in os.listdir(headless.GAME) if f.lower() == n), None)
            if path: own_ranges.append((mods[n], mods[n] + pe_util.Bin(path).pe.OPTIONAL_HEADER.SizeOfImage))
    esps = stack_pointers(g.pid)
    keep_out = [g.remote.mem, g._waits, g._budget]
    regs = []
    for base, size, typ, abase in writable_regions(g.p.h):
        if any(base <= e < base + size for e in esps): continue                   # a thread's stack
        if any(base <= k < base + size for k in keep_out if k): continue          # headless control memory
        if typ == 0x1000000:                                                       # image: only the game's own DLLs
            if not any(lo <= base < hi for lo, hi in own_ranges): continue
        elif typ != 0x20000: continue                                              # mapped files: leave
        if "--no-private" in sys.argv and typ == 0x20000: continue
        regs.append((base, size, typ))
    if "--engine" in sys.argv:          # private regions: only those holding engine objects (object table pointers)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        ptrs = raw[(raw != 0) & (raw != 0xffffffff)].astype(np.int64)
        tab = g.p.u32(g._sysmem() + 0xd)
        def holds(base, size): return bool(np.any((ptrs >= base) & (ptrs < base + size))) or base <= tab < base + size
        regs = [r for r in regs if r[2] != 0x20000 or holds(r[0], r[1])]
        priv = [r for r in regs if r[2] == 0x20000]
        for i, r in enumerate(priv): print("  private %d: %08x %7d KB" % (i, r[0], r[1] // 1024))
        if "--only" in sys.argv:                                   # bisect: only these private regions
            keep = [int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")]
            regs = [r for r in regs if r[2] != 0x20000] + [priv[i] for i in keep]
    print("snapshot regions: %d, %.0f MB" % (len(regs), sum(r[1] for r in regs) / 1e6))
    p0 = np.array(g.hero_pos()); t0 = g.time()
    g.shot(os.path.join(OUT, "1_saved.png"))
    tw = time.time(); snap = {}
    for base, size, typ in regs:
        try: snap[base] = g.p.read(base, size)
        except OSError: pass
    print("saved %d regions in %.1f s; 47 at %s, game time %.1f" % (len(snap), time.time() - tw, np.round(p0), t0))
    g.hold("forward", 3.0); g.turn(400); g.advance(1.0)
    p1 = np.array(g.hero_pos()); print("played on: 47 at %s, game time %.1f" % (np.round(p1), g.time()))
    g.shot(os.path.join(OUT, "2_later.png"))
    tw = time.time(); bad = 0
    for base, data in snap.items():
        try: g.p.write(base, data)
        except OSError: bad += 1
    print("restored in %.1f s (%d failed)" % (time.time() - tw, bad))
    g.step(5)
    alive = g.alive()
    p2 = np.array(g.hero_pos()) if alive else None
    print("after restore: alive %s, 47 at %s, game time %.1f" % (alive, np.round(p2) if p2 is not None else None, g.time() if alive else -1))
    if alive:
        g.shot(os.path.join(OUT, "3_restored.png"))
        g.hold("forward", 1.0); g.advance(2.0)
        print("plays on after restore: alive %s, 47 at %s" % (g.alive(), np.round(g.hero_pos())))
        g.shot(os.path.join(OUT, "4_after.png"))
finally:
    g.close()
    time.sleep(1)
    mods = mods if "mods" in dir() else {}
    for e in [e for e in CRASH if not e.get("first_chance", True) or e.get("exit") is not None][:4]:
        a = e.get("addr")
        owner = max(((n, b) for n, b in mods.items() if a and b <= a), key=lambda x: x[1], default=("?", 0)) if a else ("?", 0)
        print("CRASH", {k: (hex(v) if isinstance(v, int) else v) for k, v in e.items() if k in ("code", "addr", "exit")}, "in %s+%x" % (owner[0], (a or 0) - owner[1]))
