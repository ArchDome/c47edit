"""Scratch: find the in-game briefer (scene object "rIngameBriefer") and see whether it is the script's Ctrl object
(vtable slot 0x394 = DisplayWarning, 0x398 = DisplayInfo, both called by the Ctrl natives with the native's arg
block). Remote calls only (probe)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(1)
    mods = g.p.modules(); dlc = mods["hitmandlc.dlc"]
    def where(a):
        for n, b in mods.items():
            if b <= a < b + 0x400000: return "%s+%x" % (n, a - b)
        return hex(a)
    si = g.sysinterface(); eng = g.p.u32(si + 0x59)
    scene = g.remote.call(g.p.u32(g.p.u32(eng) + 0x30), (), this=eng)
    out = g.remote.alloc(bytes(8)); name = g.remote.alloc(b"rIngameBriefer\0")
    g.remote.call(g.p.u32(g.p.u32(scene) + 0x9c), (name, out), this=scene)
    ref = g.p.u32(out); print("scene %08x, out -> %08x" % (scene, ref))
    for cand in (ref, g.p.u32(ref) if ref else 0):
        try:
            vt = g.p.u32(cand)
            print("cand %08x vt %s  slot 0x394 %s  0x398 %s  name %s" % (cand, where(vt), where(g.p.u32(vt + 0x394)),
                  where(g.p.u32(vt + 0x398)), g.p.cstr(g.p.u32(cand + 0x34), 30)))
        except Exception as e:
            print("cand %08x: %s" % (cand, e))
finally:
    g.close()

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(1)
    si = g.sysinterface(); eng = g.p.u32(si + 0x59)
    scene = g.remote.call(g.p.u32(g.p.u32(eng) + 0x30), (), this=eng)
    out = g.remote.alloc(bytes(8)); name = g.remote.alloc(b"rIngameBriefer\0")
    g.remote.call(g.p.u32(g.p.u32(scene) + 0x9c), (name, out), this=scene)
    ref = g.p.u32(out); hero = g.hero()
    msg = g.remote.alloc(b"AllLevels/Warnings/AlertedByShooting\0")
    fn = g.p.u32(g.p.u32(hero) + 0x26c)
    r = g.remote.call(fn, (ref, g.p.u32(hero + 0x865), msg), this=hero)
    print("vfunc 0x26c returned", r)
    from PIL import Image
    ims = []
    for t in (0.05, 0.3, 1.0, 2.0): g.advance(t); ims.append(g.shot().resize((320, 240)))
    s = Image.new("RGB", (1280, 240))
    for i, im in enumerate(ims): s.paste(im, (320 * i, 0))
    s.save(os.path.join(TOOLS, "test-results", "briefer_msg.png"))
finally:
    g.close()
