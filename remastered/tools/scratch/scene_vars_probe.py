"""Scratch: where do scene ints live? C1_4 (its scripts set scene ints / floats, e.g. HitmanNotAllowedHere,
LastWarning; our patches add RR_BarkNext, RR_SpeechUntil). Search private committed memory for the names, then for
pointers to each hit, and print the neighbourhood of those pointers (name ptr / value layout)."""
import os, sys, struct, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1"])
try:
    g.advance(3)
    regs = [r for r in mem.regions(g.p) if r[2] == 0x20000 and r[1] < 64 << 20]   # committed, readable, MEM_PRIVATE
    print("regions", len(regs), sum(r[1] for r in regs) >> 20, "MB")
    blobs = {}
    for base, size, *_ in regs:
        try: blobs[base] = g.p.read(base, size)
        except OSError: pass
    for name in (b"HitmanNotAllowedHere\0", b"RR_BarkNext\0", b"LastWarning\0"):
        hits = [b + m.start() for b, d in blobs.items() for m in re.finditer(re.escape(name), d)]
        print(name[:-1].decode(), "string hits", len(hits))
        for h in hits:
            pat = struct.pack("<I", h)
            refs = [b + m.start() for b, d in blobs.items() for m in re.finditer(re.escape(pat), d)]
            for r in refs[:3]:
                around = struct.unpack("<8I", g.p.read(r - 8, 32))
                print("   str %08x <- ptr at %08x: %s" % (h, r, " ".join("%08x" % v for v in around)))
finally:
    g.close()
