"""Scratch: where are scene floats stored? C1_2 test copy whose Guard.sdl RRBarkPoll (small talk poll, runs in idle
loops) first does Com.SetSceneFloat("RRPROBEA", 4321.5) and Com.SetSceneInt("RRPROBEB", 7654321). Scan private
memory for both values; dump the neighbourhood (names nearby? links?)."""
import os, sys, struct, re, zipfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, mem
path, rel = headless.private_level("C1_HongKong")
shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), path)
z = zipfile.ZipFile(path); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
t = z.read(m).decode("latin-1"); z.close()
k = t.index("function RRBarkPoll() {"); k = t.index("\n", k) + 1
t = t[:k] + '\t\tCom.SetSceneFloat("RRPROBEA", 4321.5);\n\t\tCom.SetSceneInt("RRPROBEB", 7654321);\n' + t[k:]
testcopy.make(path, path, drop=("",), scripts={m: t.encode("latin-1")})
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1"])
    try:
        print("compiled", g.scripts); g.advance(8)
        regs = [r for r in mem.regions(g.p) if r[2] == 0x20000 and r[1] < 64 << 20]
        for label, pat in (("float 4321.5", struct.pack("<f", 4321.5)), ("int 7654321", struct.pack("<i", 7654321)),
                           ("double 4321.5", struct.pack("<d", 4321.5))):
            hits = []
            for base, size, *_ in regs:
                try: d = g.p.read(base, size)
                except OSError: continue
                hits += [base + mm.start() for mm in re.finditer(re.escape(pat), d)]
            print(label, "hits", len(hits))
            for h in hits:
                blk = g.p.read(h - 0x20, 0x40)
                if b"Com" in blk: continue                       # compiled script constants
                txt = re.sub(rb"[^ -~]", b".", blk).decode()
                print("  %08x  %s  |%s|" % (h, blk.hex(), txt))
                ent = h - 0x11
                if False:
                    big = g.p.read(h - 0x180, 0x300)
                    for o in range(0, len(big), 64):
                        print("     %08x %s" % (h - 0x180 + o, re.sub(rb"[^ -~]", b".", big[o:o + 64]).decode()))
                refs = []
                for delta in (-0x14, -0x10, -0xc, -8, -4, 0, 4, 8, 0x11):
                    for base, size, *_ in regs:
                        try: d = g.p.read(base, size)
                        except OSError: continue
                        found = [base + mm.start() for mm in re.finditer(re.escape(struct.pack("<I", ent + delta)), d)]
                        if found: print("     pointer to entry%+d at %s" % (delta, " ".join("%08x" % f for f in found[:4])))
                        refs += found
                for r in refs[:4]:
                    print("     <- %08x: %s" % (r, " ".join("%08x" % v for v in struct.unpack("<8I", g.p.read(r - 12, 32)))))
        mods = g.p.modules()
        for n, b in sorted(mods.items(), key=lambda kv: kv[1]):
            if b <= 0x0ff97b5c < b + 0x200000: print("0x0ff97b5c is in", n, "+%x" % (0x0ff97b5c - b))
    finally:
        g.close()
finally:
    os.remove(path)
