"""Scratch: who writes MouseConCam's position (+8)? Watch while 47 turns (lockstep frames from the main thread);
print the writers with HitmanDlc return addresses on the stack, and disassemble the first caller."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch, pe_util
import numpy as np

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    cam = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
        except OSError: pass
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc")); rel = lambda a: a - dlc + b.base
    print("MouseConCam %x vtable %x" % (cam, rel(g.p.u32(cam))))
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, cam + 8, size=4, kind="w", secs=3.0, stack=48)))
    t.start(); time.sleep(1.0)
    for _ in range(20): g.turn(40); g.step(2)
    t.join()
    for (eip, stk), n in sorted(res.items(), key=lambda kv: -kv[1])[:4]:
        owner = max(((nm, bs) for nm, bs in mods.items() if bs <= eip), key=lambda x: x[1])
        rets = [hex(rel(v)) for v in stk if dlc <= v < dlc + 0x300000]
        print("writer %s+%x x%d  HitmanDlc on stack: %s" % (owner[0], eip - owner[1], n, rets[:12]))
finally:
    g.close()
