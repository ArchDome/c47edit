"""Scratch: after a full-memory restore (try_snapshot.py's selection) the game quits with exit code 1. Who calls
ExitProcess? Trace it (execution breakpoint) with a raw stack dump; map stack values to modules."""
import ctypes, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, watch, pe_util
import numpy as np
from try_snapshot_lib import select_regions

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    mods = g.p.modules()
    k32 = mods["kernel32.dll"]
    kb = pe_util.Bin(r"C:\Windows\SysWOW64\kernel32.dll")
    ep = k32 + (kb.exports["ExitProcess"] - kb.base)
    regs = select_regions(g)
    snap = {b: g.p.read(b, n) for b, n, t in regs}
    g.hold("forward", 2.0)
    res = []
    t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, ep, nargs=1, secs=8.0, deref=(-1, 4 * 64))))
    t.start(); time.sleep(0.8)
    for b, d in snap.items():
        try: g.p.write(b, d)
        except OSError: pass
    try: g.step(5)
    except Exception as e: print("step:", type(e).__name__)
    t.join()
    def owner(a):
        best = None
        for n, b in mods.items():
            if b <= a < b + 0x800000 and (best is None or b > best[1]): best = (n, b)
        return ("%s+%x" % (best[0], a - best[1])) if best else None
    for ret, args, ecx, stk in res[:2]:
        print("ExitProcess(%d) called from %s" % (args[0], owner(ret)))
        vals = struct.unpack("<64I", stk)
        print("  stack:", [o for o in (owner(v) for v in vals) if o and not o.startswith(("kernel", "ntdll"))][:16])
    print("calls:", len(res))
finally:
    g.close()
