"""Scratch: the object behind the scripts' COM.GetSceneInt / SetSceneInt (gsc.dll natives 0xfbf1dbc / 0xfbf1dad:
mov eax,[ecx] ; jmp [eax+0x14 / 0x30]). Trace the GetSceneInt native in C1_4 (guards poll scene ints), print ecx,
its vtable (module+offset), the vfunc 0x14 / 0x30 targets and the first argument block."""
import os, sys, threading, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    mods = g.p.modules()
    def where(a):
        for n, b in mods.items():
            if b <= a < b + 0x100000 if n == "gsc.dll" else b <= a < b + 0x300000: return "%s+%x" % (n, a - b)
        return hex(a)
    gsc = mods["gsc.dll"]; native = gsc + (int(sys.argv[1], 16) if len(sys.argv) > 1 else 0xfbf1d8f) - 0x0fbf0000
    print("gsc.dll base %08x, native %08x (%s)" % (gsc, native, where(native)))
    calls = []
    t = threading.Thread(target=lambda: calls.extend(watch.trace_calls(g.pid, native, nargs=2, secs=3.0, deref=(0, 16))))
    t.start(); time.sleep(0.3)
    for _ in range(60): g.step(2)
    t.join()
    print("calls", len(calls))
    seen = set()
    for ret, args, ecx, blk in calls[:200]:
        if ecx in seen: continue
        seen.add(ecx)
        vt = g.p.u32(ecx)
        name = ""
        try: name = g.p.cstr(struct.unpack("<I", blk[:4])[0], 40)
        except Exception: pass
        print("ecx %08x vt %s  0x14 -> %s  0x30 -> %s | ret %s | arg0 %08x first name %r" % (
            ecx, where(vt), where(g.p.u32(vt + 0x14)), where(g.p.u32(vt + 0x30)), where(ret), args[0], name))
finally:
    g.close()
