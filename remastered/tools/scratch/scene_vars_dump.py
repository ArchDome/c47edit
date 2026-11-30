"""Scratch: dump the scene-variable table found via scene_value_scan.py. Each entry pointer p -> p+4 = record:
vtable (EngineData +0x37b48 int / +0x37b5c float / others?), dword 4, name (C string), value right after the name.
Finds the table by locating the RRPROBEA record (probe-patched C1_2 like scene_value_scan.py) and the pointer array."""
import os, sys, struct, re, zipfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, mem
level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip"
chapter = level.split("/")[0]
path, rel = headless.private_level(chapter)
shutil.copy2(os.path.join(headless.GAME, *level.split("/")), path)
z = zipfile.ZipFile(path); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
t = z.read(m).decode("latin-1"); z.close()
k = t.index("function RRBarkPoll() {"); k = t.index("\n", k) + 1
t = t[:k] + '\t\tCom.SetSceneFloat("RRPROBEA", 4321.5);\n' + t[k:]
testcopy.make(path, path, drop=("",), scripts={m: t.encode("latin-1")})
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1"])
    try:
        g.advance(8)
        ed = g.p.modules()["enginedata.dll"]
        regs = [r for r in mem.regions(g.p) if r[2] == 0x20000 and r[1] < 64 << 20]
        blobs = {}
        for base, size, *_ in regs:
            try: blobs[base] = g.p.read(base, size)
            except OSError: pass
        rec = None
        for b, d in blobs.items():
            for mm in re.finditer(re.escape(b"RRPROBEA\0"), d):
                a = b + mm.start()
                if g.p.u32(a - 8) == ed + 0x37b5c: rec = a - 8
        print("record", hex(rec))
        refs = [b + mm.start() for b, d in blobs.items() for mm in re.finditer(re.escape(struct.pack("<I", rec - 4)), d)]
        print("table refs", [hex(r) for r in refs])
        arr = refs[0]
        while g.p.u32(arr - 4) not in (0,) and g.p.u32(arr - 4) > 0x10000 and arr > refs[0] - 0x400: arr -= 4
        print("header before the array:", " ".join("%08x" % v for v in struct.unpack("<6I", g.p.read(arr - 24, 24))))
        count = g.p.u32(arr - 4)
        for delta in (-4, -8, -0xc, -0x10, -0x14):
            pat = struct.pack("<I", arr + delta)
            hits = [b + mm.start() for b, d in blobs.items() for mm in re.finditer(re.escape(pat), d)]
            if hits: print("pointer to array%+d at %s" % (delta, " ".join("%08x" % h for h in hits[:5])))
        mods = g.p.modules()
        for n, b in mods.items():                                  # module data pointing at it?
            try: d = g.p.read(b, 0x400000)
            except OSError: continue
            for delta in (-4, -8, -0xc, -0x10, -0x14):
                for mm in re.finditer(re.escape(struct.pack("<I", arr + delta)), d):
                    print("  module %s +%x -> array%+d" % (n, mm.start(), delta))
        si = g.sysinterface(); eng = g.p.u32(si + 0x59)
        scene = g.remote.call(g.p.u32(g.p.u32(eng) + 0x30), (), this=eng)
        holders = [b + mm.start() for b, d in blobs.items() for mm in re.finditer(re.escape(struct.pack("<I", arr - 12)), d)]
        print("scene object %08x (vt enginedata+%x), engine %08x; list holders %s" % (scene, g.p.u32(scene) - ed, eng,
              " ".join("%08x (scene%+#x, engine%+#x)" % (h, h - scene, h - eng) for h in holders)))
        i = 0
        while i < count:
            p = g.p.u32(arr + 4 * i)
            r = p + 4; vt = g.p.u32(r) - ed
            name = g.p.cstr(r + 8, 64); vaddr = r + 8 + len(name) + 1
            raw = g.p.read(vaddr, 4)
            val = struct.unpack("<f", raw)[0] if vt == 0x37b5c else struct.unpack("<i", raw)[0]
            print("  %-28s vt +%x  value %s" % (name, vt, val))
            i += 1
            if i > 400: break
        print(i, "entries")
    finally:
        g.close()
finally:
    os.remove(path)
