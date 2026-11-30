"""Scratch: boot to the main menu, find ZSysInterface+0x37e5 (the object the Graphics screen asks for the mode list,
caps and options), its vtable/module, and dump the mode list (vfunc 0x10 result: 16-byte entries)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, sound="--sound" in sys.argv)
try:
    g.advance(2)
    si = g.sysinterface()
    mods = g.p.modules()
    def where(a):
        for n, b in mods.items():
            if b <= a < b + 0x400000: return "%s+%#x" % (n, a - b)
        return hex(a)
    print("modules:", {n: hex(b) for n, b in mods.items() if n.endswith((".dll", ".dlc"))})
    obj = g.p.u32(si + 0x37e5)
    vt = g.p.u32(obj)
    print("si %#x obj %#x vtable %s" % (si, obj, where(vt)))
    for i in range(16): print("  vf %#x -> %s" % (i * 4, where(g.p.u32(vt + 4 * i))))
    print("obj dwords:", [hex(g.p.u32(obj + 4 * i)) for i in range(24)])
    print("si fields: w %d h %d depth %d rw %d rh %d full %d aa %d dxt %d pal %d light %d aniso %d shadow %d texres %d" % (
        g.p.u32(si + 0x19), g.p.u32(si + 0x1d), g.p.u32(si + 0x29), g.p.u32(si + 0x21), g.p.u32(si + 0x25),
        g.p.read(si + 0x12, 1)[0], g.p.read(si + 0xa, 1)[0], g.p.read(si + 0xb, 1)[0], g.p.read(si + 0xc, 1)[0],
        g.p.read(si + 0x10, 1)[0], g.p.u32(si + 0x45), g.p.u32(si + 0x49), g.p.u32(si + 0x51)))
finally:
    g.close()
