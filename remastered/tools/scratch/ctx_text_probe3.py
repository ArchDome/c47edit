"""Probe 3: the locale table around the "Take clothes" entry; every locale string with drag / clothes / pick."""
import os, sys, struct, re
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(1.0)
    blobs = []
    for base, size, typ in mem.regions(g.p):
        if size > 0x4000000: continue
        try: blobs.append((base, g.p.read(base, size)))
        except OSError: pass
    def find(pat): return [(b + m.start(), m.group()) for b, blob in blobs for m in re.finditer(pat, blob)]
    def ptrs(a): return [b + m.start() for b, blob in blobs for m in re.finditer(re.escape(struct.pack("<I", a)), blob)]
    for a, s in find(rb"\x21\x00\x00\x40\x00{5}([ -~]{2,40})\x00"):
        txt = s[9:-1]
        if not re.search(rb"(?i)drag|cloth|pick up|drop|cancel", txt): continue
        sa = a + 9
        if sa > 0x4000000: continue
        P = ptrs(sa)
        print("%#x %r  ptrs %s" % (sa, txt, [hex(p) for p in P]))
        for p in P[:2]:
            raw = g.p.read(p - 16, 32)
            print("     around %#x: %s" % (p, raw.hex()))
            for o in range(0, 32, 4):
                v = struct.unpack_from("<I", raw, o)[0]
                if 0x10000 < v < 0x7fff0000 and v != sa:
                    try:
                        t = g.p.cstr(v, 50)
                        if t and all(32 <= ord(c) < 127 for c in t): print("       +%d -> %r" % (o - 16, t))
                    except Exception: pass
finally:
    g.close()
