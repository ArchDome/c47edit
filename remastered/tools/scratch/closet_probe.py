"""Probe (saves-solid, bodies in closets): C1_2's doors (c47menu_sv_door) with their geometry's world spot (parent chain
of +8, unrotated) and box, 47's spot, every NPC's spot. Real route like test_saves_doors."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
import shutil
ASI = tc.ASI
def chain(g, o):
    p = np.zeros(3); names = []
    for _ in range(12):
        if not o: break
        p += np.array(struct.unpack("<3f", g.p.read(o + 8, 12))); names.append(g.p.cstr(g.p.u32(o + 0x34), 30)); o = g.p.u32(o + 0x44)
    return p, names
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
try:
    tc.to_mission(g); tc.wait_limo(g)
    print("47", np.round(g.hero_pos()))
    for i in range(16):
        d = call("c47menu_sv_door", i)
        if not d: break
        geo = g.p.u32(d + 0x91)
        p, names = chain(g, geo)
        box = struct.unpack("<6f", g.p.read(geo + 0x14, 24))
        print("door %d %s status %d lock %d world~%s box %s chain %s" % (i, g.p.cstr(g.p.u32(geo + 0x34), 40), g.p.u32(d + 0x7d), g.p.read(d + 0x1d, 1)[0], np.round(p), np.round(box), names[:5]))
    for nm, t in sorted(tc.chars(g).items()):
        print("  npc %-40s %s" % (nm, np.round(g.char_pos(t))))
finally:
    g.close()
