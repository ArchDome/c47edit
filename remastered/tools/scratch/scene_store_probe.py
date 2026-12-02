"""Probe (saves, full save step 5): the engine's scene store (Com.Set/GetSceneInt / Float; EngineData CCOM).
[ZSysInterface+0x59]->vfunc 0x30() = the scene store (0x2c = the global one); its +4 is a list walked like the
lookup EngineData 0xff882b0 does: list vfunc 0x3c(&iter+4) = begin, vfunc 0x44(&iter) = next entry (0 = end).
Entry: +0 name length (with the 0), +4 type info (flags at +0x10), +8 value size, +0xc name, value after the name.
Prints every entry: name, type (EngineData-relative), flags, size, value - at the level start and after 20 s of
play, so the entries scripts change (scene ints / floats) show.
`scene_store_probe.py [level]` (default C1_4).
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def entries(g, store):
    p = g.p; lst = p.u32(store + 4)
    if not lst: return []
    it = g.remote.alloc(bytes(16))
    g.remote.call(p.u32(p.u32(lst) + 0x3c), (it,), this=lst)            # begin(&iter)
    out = []; ed = p.modules()["enginedata.dll"]
    for _ in range(4000):
        e = g.remote.call(p.u32(p.u32(lst) + 0x44), (it,), this=lst)     # entry = next(&iter); iter[0] == 0: past the end
        if p.u32(it) == 0 or not e: break
        try:
            nl, ty, sz = struct.unpack("<3I", p.read(e, 12))
            name = p.read(e + 12, max(nl - 1, 0)).decode("latin-1")
            val = p.read(e + 12 + nl, min(sz, 16))
            fl = p.u32(ty + 0x10) if ty else 0
            out.append((name, ty - ed if ty else 0, fl, sz, val))
        except OSError: out.append(("?", 0, 0, 0, b""))
    return out

def show(tag, es):
    print(tag, len(es), "entries")
    for name, ty, fl, sz, val in es:
        v = struct.unpack("<i", val[:4])[0] if sz == 4 else val.hex()
        f = struct.unpack("<f", val[:4])[0] if sz == 4 else None
        print("   %-34r type ed+%#x flags %#x size %d  int %s  float %s" % (name, ty, fl, sz, v, "%.3g" % f if f is not None else ""))

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"
    g = headless.Game(level, lock=True)
    try:
        g.advance(4)
        p = g.p; mgr = p.u32(g.sysinterface() + 0x59)
        scene = g.remote.call(p.u32(p.u32(mgr) + 0x30), (), this=mgr)
        glob = g.remote.call(p.u32(p.u32(mgr) + 0x2c), (), this=mgr)
        a = entries(g, scene); show("scene store at the start:", a)
        end = time.time() + 20
        while time.time() < end: g.step(1); time.sleep(0.02)
        a2 = entries(g, scene)
        d = dict((e[0], e) for e in a)
        print("changed / new after 20 s:")
        for e in a2:
            if e[0] not in d or d[e[0]][4] != e[4]: print("   ", e)
    finally:
        g.close()

if __name__ == "__main__":
    main()
