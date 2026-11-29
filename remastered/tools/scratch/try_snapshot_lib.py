"""Scratch helper: the memory a full snapshot covers - every writable PRIVATE region except thread stacks and
headless' own control memory, plus the writable sections of the game's own DLLs. -> [(base, size, type)]"""
import ctypes, os, sys
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, inject, mem, pe_util
k32 = ctypes.windll.kernel32

class CTX(ctypes.Structure):          # WOW64_CONTEXT up to Esp (offset 0xc4), padded to full size
    _fields_ = [("ContextFlags", wintypes.DWORD), ("pad", ctypes.c_byte * 0xc0), ("Esp", wintypes.DWORD), ("rest", ctypes.c_byte * 0x208)]

def stack_pointers(pid):
    out = []
    for tid in inject.threads(pid):
        h = k32.OpenThread(0x0008, False, tid)
        c = CTX(); c.ContextFlags = 0x00010001
        if h and k32.Wow64GetThreadContext(h, ctypes.byref(c)): out.append(c.Esp)
        if h: k32.CloseHandle(h)
    return out

def select_regions(g, maxaddr=0x7fff0000):
    mods = g.p.modules()
    own = ("hitmandlc.dlc", "system.dll", "enginedata.dll", "globals.dll", "gsc.dll", "locale.dll", "hitman.exe")
    files = {f.lower(): os.path.join(headless.GAME, f) for f in os.listdir(headless.GAME)}
    own_ranges = [(mods[n], mods[n] + pe_util.Bin(files[n]).pe.OPTIONAL_HEADER.SizeOfImage) for n in own if n in mods and n in files]
    esps = stack_pointers(g.pid)
    keep_out = [k for k in (g.remote.mem, getattr(g, "_waits", 0), getattr(g, "_budget", 0)) if k]
    a = 0x10000; m = mem.MEMORY_BASIC_INFORMATION(); out = []
    while a < maxaddr and k32.VirtualQueryEx(g.p.h, ctypes.c_void_p(a), ctypes.byref(m), ctypes.sizeof(m)):
        base = m.BaseAddress or 0; size = m.RegionSize
        if m.State == 0x1000 and m.Protect & 0xCC and not m.Protect & 0x100:
            ok = not any(base <= e < base + size for e in esps) and not any(base <= k < base + size for k in keep_out)
            if ok and m.Type == 0x1000000: ok = any(lo <= base < hi for lo, hi in own_ranges)
            elif ok: ok = m.Type == 0x20000
            if ok: out.append((base, size, m.Type))
        a = base + size
    return out
