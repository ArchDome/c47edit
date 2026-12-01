"""Scratch (suspicion meter: which zone is 47 in?): the scripts' Com object (Com.GetSceneInt / SetSceneInt). gsc.dll's
natives call it through thunks (`mov eax,[ecx]; jmp [eax+N]`): GetSceneInt = vfunc 0x14 (thunk 0fbf1dbc), SetSceneInt
= vfunc 0x30 (0fbf1dad). Breaks on the GetSceneInt thunk in C1_4 and prints ecx (the Com object), its vtable and
which module holds the vtable / the two functions, plus the names asked for.
usage: python com_probe.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
os.environ["C47_CRASHLOG"] = "0"          # trace_calls attaches its own debugger
import headless, watch

g = headless.Game("C1_HongKong/C1_4.zip", lock=False, cmds=["god 1"])
try:
    import time; time.sleep(3)
    mods = g.p.modules(); gsc = mods["gsc.dll"]
    calls = []
    for off in (0x0fbf1dad, 0x0fbf1dbc):
        calls += watch.trace_calls(g.pid, gsc + (off - 0x0fbf0000), nargs=2, secs=12.0, max_hits=40)
        print("thunk %x: %d calls so far" % (off, len(calls)))
    where = lambda a: next(("%s+%x" % (n, a - b) for n, b in sorted(mods.items(), key=lambda kv: -kv[1]) if a >= b), "?")
    seen = set()
    for ret, args, ecx in calls:
        if ecx in seen: continue
        seen.add(ecx); vt = g.p.u32(ecx)
        print("com %#x vtable %#x (%s) get %#x (%s) set %#x (%s) ret %s" % (ecx, vt, where(vt), g.p.u32(vt + 0x14),
              where(g.p.u32(vt + 0x14)), g.p.u32(vt + 0x30), where(g.p.u32(vt + 0x30)), where(ret)))
    names = set()
    for ret, args, ecx in calls:
        for a in args:
            try:
                s = g.p.cstr(a, 40)
                if s and s.isprintable(): names.add(s)
            except Exception: pass
    print(len(calls), "calls; names:", sorted(names)[:30])
finally:
    g.close()
