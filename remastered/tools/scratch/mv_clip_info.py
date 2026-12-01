"""Print 47's animation slots' clips (name, first/last frame, fps, root motion) and clips by name:
python tools/scratch/mv_clip_info.py 0x2e25 0x1a41 RR_Run_Backward ...   (env LEVEL=C1_HongKong/C1_4.zip)
Slot = 0xa4 bytes on the player object, first dword = clip record (0x8c bytes: name at +0, frames +0x60/+0x64,
fps +0x6c, root motion +0x70); records are contiguous, so names are found by walking from a slot's record.
--slots: also dump the slot's dwords / doubles +0x24..+0x44."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def rec_info(g, h):
    rec = g.p.read(h, 0x8c)
    name = rec[:0x40].split(b"\0")[0].decode("latin-1")
    f0, f1, x, fps = struct.unpack("<4I", rec[0x60:0x70])
    root = struct.unpack("<3f", rec[0x70:0x7c])
    return "%s frames %d..%d fps %d (%.2f s) root (%.1f, %.1f, %.1f) -> %.0f cm/s" % (
        name, f0, f1, fps, (f1 - f0 + 1) / max(fps, 1), *root,
        (root[0] ** 2 + root[2] ** 2) ** 0.5 / max((f1 - f0) / max(fps, 1), 1e-6))

def find(g, anchor, name):
    for d in (1, -1):
        a = anchor
        for _ in range(1500):
            try: r = g.p.read(a, 0x40)
            except OSError: break
            if not chr(r[0]).isalpha(): break
            if r.split(b"\0")[0].decode("latin-1") == name: return a
            a += d * 0x8c
    return 0

level = os.environ.get("LEVEL", "C1_HongKong/C1_4.zip")
g = headless.Game(level, cmds=["god 1"], timeout=120, lock=True)
try:
    g.advance(1.0); hero = g.hero(); anchor = g.p.u32(hero + 0x1001)
    for a in [x for x in sys.argv[1:] if not x.startswith("--")]:
        if a.startswith("0x"):
            off = int(a, 16); h = g.p.u32(hero + off)
            print("%s: %s" % (a, rec_info(g, h) if h else 0))
            if "--slots" in sys.argv:
                s = g.p.read(hero + off, 0xa4)
                print("     +0x24 %d  +0x28 %s  +0x34 %.4f +0x3c %.4f  +0x44.. %s" % (struct.unpack_from("<I", s, 0x24)[0],
                      struct.unpack_from("<3f", s, 0x28), struct.unpack_from("<d", s, 0x34)[0], struct.unpack_from("<d", s, 0x3c)[0],
                      s[0x44:0x64].hex()))
        else:
            h = find(g, anchor, a); print("%s: %s" % (a, rec_info(g, h) if h else "not found"))
finally:
    g.close()
