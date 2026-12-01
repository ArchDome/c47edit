"""Scratch (playtest 004, "leave immediately" subtitle never went away): where does the HUD keep the subtitle?
Dialog.RemoveText (gsc.dll ~0xfbf...: DialogScript +0x77 'text up') sends MSG_WRITESUBTITLE(0) to the object
"rOSD"; IngameDisplay's handler (HitmanDlc 0xfd13d00) calls its vfunc 0x64(text) for it ([this+0x164] = the id).
C1_4 DefaultScene boot: find the object whose +0x164 is MSG_WRITESUBTITLE's id, call vfunc 0x64("probe"), then
vfunc 0x64(0), and print the dwords of the object that differ between the three snapshots."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc

g = headless.Game("C1_HongKong/C1_4.zip", lock=True)
try:
    g.advance(3)
    mid = tc._msg(g, "MSG_WRITESUBTITLE"); print("MSG_WRITESUBTITLE id %#x" % mid)
    # IngameDisplay's constructor (0xfd121a0) stores consecutive ids: +0x150 OSDADDOWNER, +0x154 OSDREMOWNER,
    # +0x164 WRITESUBTITLE - find that pattern in private memory (the window isn't in the object table)
    import mem
    a1, a2 = tc._msg(g, "MSG_OSDADDOWNER"), tc._msg(g, "MSG_OSDREMOWNER")
    osd = []
    for base, size, typ in mem.regions(g.p):
        if typ != 0x20000 or size > 64 << 20: continue
        try: buf = np.frombuffer(g.p.read(base, size), dtype="<u4")
        except OSError: continue
        for i in np.nonzero(buf == a1)[0]:
            if i + 5 < len(buf) and buf[i + 1] == a2 and i + 5 < len(buf) and buf[i + 5] == mid:
                osd.append(base + 4 * int(i) - 0x150)
    print("objects with +0x164 = id:", [hex(o) for o in osd])
    def flags():
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); out = {}
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            p = int(p)
            try: out[p] = g.p.u32(p + 0x3c)
            except OSError: pass
        return out
    for o in osd:
        f = g.p.u32(g.p.u32(o) + 0x64); print("  %#x vtable %#x vfunc 0x64 %#x" % (o, g.p.u32(o), f))
        fa = flags(); g.remote.call(f, (g.remote.alloc(b"probe subtitle\0"),), this=o); g.advance(0.3); fb = flags()
        g.remote.call(f, (0,), this=o); g.advance(0.3); fc = flags()
        for p in fa:
            if p in fb and p in fc and (fa[p] != fb[p] or fb[p] != fc[p]):
                nm = ""
                try: nm = g.p.cstr(g.p.u32(p + 0x34), 40)
                except OSError: pass
                print("   window %#x %r vt %#x flags %#x -> %#x -> %#x" % (p, nm, g.p.u32(p), fa[p], fb[p], fc[p]))
                if nm == "SubTitles":      # which fields follow the text? two different lines, then cleared
                    snaps = []
                    for txt in (b"first probe line\0", b"second, longer probe line\0", None):
                        g.remote.call(f, (g.remote.alloc(txt) if txt else 0,), this=o); g.advance(0.3)
                        snaps.append(np.frombuffer(g.p.read(p, 0x800), dtype="<u4").copy())
                    vt = g.p.u32(p); print("    SubTitles vfunc 0x214 %#x, 0x4e0 %#x" % (g.p.u32(vt + 0x214), g.p.u32(vt + 0x4e0)))
                    for i in np.nonzero((snaps[0] != snaps[1]) | (snaps[1] != snaps[2]))[0]:
                        v = [int(s[i]) for s in snaps]; t = ""
                        try: t = repr(g.p.cstr(v[1], 30)) if v[1] > 0x10000 else ""
                        except OSError: pass
                        print("     +%#05x %#010x %#010x %#010x %s" % (4 * i, v[0], v[1], v[2], t))
        s0 = np.frombuffer(g.p.read(o, 0x800), dtype="<u4").copy()
        g.remote.call(f, (g.remote.alloc(b"probe subtitle\0"),), this=o); g.advance(0.3)
        s1 = np.frombuffer(g.p.read(o, 0x800), dtype="<u4").copy()
        g.remote.call(f, (0,), this=o); g.advance(0.3)
        s2 = np.frombuffer(g.p.read(o, 0x800), dtype="<u4").copy()
        for i in np.nonzero((s0 != s1) | (s1 != s2))[0]:
            v = [int(s[i]) for s in (s0, s1, s2)]
            txt = ""
            try: txt = g.p.cstr(v[1], 30) if v[1] > 0x10000 else ""
            except OSError: pass
            print("    +%#05x  %#010x %#010x %#010x  %r" % (4 * i, v[0], v[1], v[2], txt))
finally:
    g.close()
