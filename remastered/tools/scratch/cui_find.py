"""Probe (saves): how an object reaches its controller records (inventory component +4 = record, record +8 =
component): find the record from the hero, then the CUI (vtable 0x0feb1fb4) from the CUI's object the same way."""
import os, sys, struct
WT = r"J:\GameDev\C47-wt\walkthrough\tools"
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
import walk_c1_4 as W
W.ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
g, call = W.start_game()
try:
    g.advance(2)
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; h = g.hero()
    comp = g.p.u32(h + 0x714); print("comp %08x vt %08x" % (comp, g.p.u32(comp) - rb))
    rec = g.p.u32(comp + 4); print("rec %08x:" % rec, [hex(g.p.u32(rec + i)) for i in range(0, 0x30, 4)])
    def chains(o, target, depth=3, path=(), seen=None):
        seen = seen if seen is not None else set()
        if depth == 0 or o in seen: return
        seen.add(o)
        try: blk = g.p.read(o, 0x900 if not path else 0x80)
        except OSError: return
        for k in range(0, len(blk), 4):
            q = struct.unpack_from("<I", blk, k)[0]
            if q == target: print("  path", " -> ".join("+%#x" % x for x in path + (k,)))
            elif 0x01000000 < q < 0x7fff0000 and depth > 1: chains(q, target, depth - 1, path + (k,), seen)
    print("hero -> rec:"); chains(h, rec)
    o = g.obj(g.p.u32(comp + 0x28)); vc = 0x0feb1fb4 + rb
    print("cui obj %08x" % o)
    def find_vt(o, depth=3, path=(), seen=None):
        seen = seen if seen is not None else set()
        if depth == 0 or o in seen: return
        seen.add(o)
        try: blk = g.p.read(o, 0x900 if not path else 0x80)
        except OSError: return
        for k in range(0, len(blk), 4):
            q = struct.unpack_from("<I", blk, k)[0]
            if 0x01000000 < q < 0x7fff0000:
                try:
                    if g.p.u32(q) == vc: print("  CUI at", " -> ".join("+%#x" % x for x in path + (k,)), "= %08x +0x48 %08x +0x4c %08x hero ref %08x" % (q, g.p.u32(q + 0x48), g.p.u32(q + 0x4c), g.p.u32(h - 4)))
                except OSError: pass
                if depth > 1: find_vt(q, depth - 1, path + (k,), seen)
    find_vt(o)
    import mem, numpy as np
    for base, size, _t in mem.regions(g.p):
        if size > 64 << 20: continue
        try: b = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
        for i in np.nonzero(a == vc)[0]:
            q = base + 4 * int(i)
            try: print("  vt hit %08x: +4 %08x +0x48 %08x +0x4c %08x  (rec+8 -> %08x)" % (q, g.p.u32(q + 4), g.p.u32(q + 0x48), g.p.u32(q + 0x4c), g.p.u32(g.p.u32(q + 4) + 8)))
            except OSError: pass
    print("hero ref %08x, cui obj ref %08x" % (g.p.u32(h - 4), g.p.u32(comp + 0x28)))
    hits = []
    for base, size, _t in mem.regions(g.p):
        if size > 64 << 20: continue
        try: b = g.p.read(base, size)
        except OSError: continue
        a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
        for i in np.nonzero(a == vc)[0]: hits.append(base + 4 * int(i))
    cui = [q for q in hits if q > 0x10000000 or q < 0x0fc00000][0]; crec = g.p.u32(cui + 4)
    print("cui %08x rec %08x:" % (cui, crec), [hex(g.p.u32(crec + i)) for i in range(0, 0x30, 4)])
    for want in (cui, crec):
        for base, size, _t in mem.regions(g.p):
            if size > 64 << 20: continue
            try: b = g.p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[:len(b) // 4 * 4], dtype="<u4")
            for i in np.nonzero(a == want)[0]:
                q = base + 4 * int(i)
                near = [k for k in range(0, 0x1000, 4) if q - k >= 0 and q - k == o]
                print("   ptr to %08x at %08x%s" % (want, q, (" = cui obj+%#x" % (q - o)) if 0 <= q - o < 0x2000 else ""))
                if want == cui and q < 0x40000000 and q != crec + 8:
                    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
                    cands = sorted(int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)] if int(x) <= q)
                    if cands:
                        b0 = cands[-1]
                        try: nm = g.p.cstr(g.p.u32(b0 + 0x34), 40)
                        except OSError: nm = "?"
                        print("      owner object %08x '%s' vt %08x, offset %#x; ref %08x" % (b0, nm, g.p.u32(b0) - rb, q - b0, g.p.u32(b0 - 4)))
finally:
    g.close()
