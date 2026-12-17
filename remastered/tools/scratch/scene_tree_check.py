"""Scene tree consistency (crash-exit lane), over the engine's whole object table (sysmem+0xd, 0x40000 slots):
for every group (vfunc 0x43c = ZGROUP add-child 0x0fd6c230, or its first child points back at it) walk its child list
(+0x70 first, +0x4c next): report children whose +0x44 is not that group, children in two lists, lists that loop; then
every object whose +0x44 names a group that does not list it."""
import struct
import numpy as np

def check(g, limit_list=5000):
    p = g.p
    d = p.modules()["hitmandlc.dlc"]
    add_child = d + (0x0fd6c230 - 0x0fcc0000)
    def nm(o):
        try:
            s = p.read(p.u32(o + 0x34), 48).split(b"\0")[0]
            return s.decode("latin-1") if s and all(32 <= c < 127 for c in s) else "?"
        except Exception: return "?"
    def vt(o):
        try: return "%#x" % (p.u32(o) - d + 0x0fcc0000)
        except Exception: return "?"
    raw = np.frombuffer(p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = [int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)]]
    groups = []
    for o in objs:
        try:
            if p.u32(p.u32(o) + 0x43c) == add_child: groups.append(o)
        except Exception: pass
    listed = {}; bad = []
    for grp in groups:
        try: c = p.u32(grp + 0x74)
        except Exception: continue
        k = 0
        while c and k < limit_list:
            k += 1
            try: par = p.u32(c + 0x44)
            except Exception: bad.append(("unreadable child", hex(c), "in", hex(grp), nm(grp))); break
            if par != grp:
                bad.append(("parent mismatch", hex(c), nm(c), vt(c), "listed in", hex(grp), nm(grp), "but +0x44", hex(par), nm(par)))
            if c in listed:
                bad.append(("listed twice", hex(c), nm(c), vt(c), "in", hex(grp), nm(grp), "and", hex(listed[c]), nm(listed[c]))); break
            listed[c] = grp
            c = p.u32(c + 0x4c)
        if k >= limit_list: bad.append(("list loops?", hex(grp), nm(grp)))
    gset = set(groups)
    for o in objs:
        try: par = p.u32(o + 0x44)
        except Exception: continue
        if par in gset and o not in listed and vt(o) != "0xfebc95c":
            bad.append(("not in its parent's list", hex(o), nm(o), vt(o), "+0x44", hex(par), nm(par)))
    return {"objects": len(objs), "groups": len(groups), "listed children": len(listed), "problems": bad[:40]}
