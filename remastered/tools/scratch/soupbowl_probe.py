"""Probe (saves, poison dinner): can the load's replay give the SoupBowl back? Items_Group 0x3fc("SoupBowl") (the
replay's template lookup) and the level objects whose name has "Bowl" (the level's own hidden refSuperBowl)."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_c1_4 as t14
g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); tc.run(g, 3.0)
    _vf = tc._vf
    mgr = g.p.u32(g.sysinterface() + 0x59); db = g.remote.call(_vf(g, mgr, 0x30), (), this=mgr)
    out = g.remote.alloc(bytes(4)); g.remote.call(_vf(g, db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), this=db)
    grp = g.obj(g.p.u32(out))
    for nm in ("SoupBowl", "FigureJade", "BottleFoodpoison", "SafeCombination", "BrothelInvitation", "Hardballer"):
        t = g.remote.call(_vf(g, grp, 0x3fc), (g.remote.alloc(nm.encode() + b"\0"), 0), this=grp)
        print("template %-18s -> %#x" % (nm, t))
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for i, p in enumerate(raw):
        p = int(p)
        if p < 0x10000 or p == 0xffffffff: continue
        try:
            n = g.p.cstr(g.p.u32(p + 0x34), 40)
        except Exception: continue
        if n and any(k in n for k in ("Bowl", "Jade", "Foodpoison", "SafeComb")):
            try: par = g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 40)
            except Exception: par = "?"
            print("object #%d %#x vt %#x name %r parent %r flags %#x" % (i, p, g.p.u32(p), n, par, g.p.u32(p + 0x3c)))
finally:
    g.close()
