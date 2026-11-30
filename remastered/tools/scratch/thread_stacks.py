"""Scratch: where are a (hung) game's threads? For each thread of PID: EIP and the stack words that point into a
module (rough call stack, innermost first). python scratch/thread_stacks.py PID [words=200]"""
import ctypes, os, struct, sys
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from inject import threads

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
class WOW64_CONTEXT(ctypes.Structure):
    _fields_ = [("ContextFlags", wintypes.DWORD), ("dr", wintypes.DWORD * 6), ("fl", ctypes.c_byte * 112),
                ("gs", wintypes.DWORD), ("fs", wintypes.DWORD), ("es", wintypes.DWORD), ("ds", wintypes.DWORD),
                ("Edi", wintypes.DWORD), ("Esi", wintypes.DWORD), ("Ebx", wintypes.DWORD), ("Edx", wintypes.DWORD),
                ("Ecx", wintypes.DWORD), ("Eax", wintypes.DWORD), ("Ebp", wintypes.DWORD), ("Eip", wintypes.DWORD),
                ("SegCs", wintypes.DWORD), ("EFlags", wintypes.DWORD), ("Esp", wintypes.DWORD), ("SegSs", wintypes.DWORD),
                ("ext", ctypes.c_byte * 512)]
k32.OpenThread.restype = wintypes.HANDLE

pid = int(sys.argv[1]); words = int(sys.argv[2]) if len(sys.argv) > 2 else 200
from mem import Proc
proc = Proc(pid)
mods = sorted(proc.modules().items(), key=lambda kv: kv[1])
def where(a):
    best = None
    for n, b in mods:
        if b <= a: best = (n, b)
    if best and a - best[1] < 0x800000: return "%s+%x" % (best[0], a - best[1])
    return None
for tid in threads(pid):
    h = k32.OpenThread(0x001F03FF, False, tid)
    if not h: continue
    k32.Wow64SuspendThread(h)
    c = WOW64_CONTEXT(); c.ContextFlags = 0x00010007
    if k32.Wow64GetThreadContext(h, ctypes.byref(c)):
        try: st = proc.read(c.Esp, words * 4)
        except OSError: st = b""
        frames = [w for w in struct.unpack("<%dI" % (len(st) // 4), st) if where(w)]
        print("thread %d eip %s" % (tid, where(c.Eip) or hex(c.Eip)))
        print("   " + "  ".join(where(w) for w in frames[:14]))
    k32.ResumeThread(h); k32.CloseHandle(h)
