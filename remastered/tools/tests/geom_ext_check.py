"""Scene geom check for the teardown crash HitmanDlc+0x9f710 (Q27, playtest 041 crash_121419 / 018 crash_203236).

The crash: the ZGEOM base destructor 0x0fd5f6d0 reads [[geom+0x50]+0xc]+0x6c, and [geom+0x50]+0xc held a float (46.0 /
14.0). geom+0x50 = the geom's own 0x20-byte extension block (alloc 0x0fd5f880, freed by the geom's dtor 0x0fd5f8d0);
ext+0xc = its controller (0x7c bytes, vtable 0x0febeca0, +0x78 = back-pointer to the geom; made by 0x0fd5f140 /
0x0fd5f3d0 / 0x0fd63570, freed by 0x0fd64670). So for a sound tree, every geom's controller must be that class and
point back at it. This walks the scene from its root ([[sysi]+0x59]+0x10a; group children: list head +0x74, +0x4c next, +0x70 = tail,
child +0x44 = parent) and reports the geoms that break it, plus parent/list disagreements (the double delete route)
and one ext block on two geoms (the first one's dtor frees it under the second: Q44).
"""
import struct

PREF = 0x0fcc0000
VT_CTRL = 0x0febeca0

def check(g, limit=200000):
    p = g.p; d = p.modules()["hitmandlc.dlc"]
    reb = lambda a: d + (a - PREF)
    vt_ctrl = reb(VT_CTRL)
    u32 = p.u32
    def rd(a):
        try: return u32(a)
        except OSError: return None
    def nm(o):
        try:
            s = p.read(u32(o + 0x34), 48).split(b"\0")[0]
            return s.decode("latin-1") if s and all(32 <= c < 127 for c in s) else "?"
        except Exception: return "?"
    si = g.sysinterface()
    root = rd(rd(si + 0x59) + 0x10a) if rd(si + 0x59) else None
    out = {"root": root, "geoms": 0, "with_ext": 0, "with_ctrl": 0, "problems": []}
    if not root: out["problems"].append(("no scene root",)); return out
    seen = set(); stack = [(root, 0)]; owner = {}
    while stack and len(seen) < limit:
        o, par = stack.pop()
        if o in seen: out["problems"].append(("seen twice", hex(o), nm(o))); continue
        seen.add(o); out["geoms"] += 1
        if par and rd(o + 0x44) != par:
            out["problems"].append(("parent mismatch", hex(o), nm(o), "listed under", hex(par), nm(par), "+0x44", hex(rd(o + 0x44) or 0)))
        ext = rd(o + 0x50)
        if ext:
            out["with_ext"] += 1
            if ext in owner: out["problems"].append(("shared ext", hex(ext), hex(owner[ext]), nm(owner[ext]), hex(o), nm(o)))
            owner[ext] = o
            ctrl = rd(ext + 0xc)
            if ctrl is None: out["problems"].append(("ext unreadable", hex(o), nm(o), hex(ext)))
            elif ctrl:
                out["with_ctrl"] += 1
                v = rd(ctrl); back = rd(ctrl + 0x78)
                if v != vt_ctrl or back != o:
                    out["problems"].append(("bad controller", hex(o), nm(o), "vt %#x" % (u32(o) - d + PREF),
                                            "ext", hex(ext), "ctrl", hex(ctrl), "ctrl vt",
                                            hex((v - d + PREF) & 0xffffffff) if v else v, "back", hex(back or 0)))
        c = rd(o + 0x74); k = 0                         # list head (add-child 0x0fd6c230 inserts there; +0x70 = tail)
        if c and rd(c + 0x44) != o: c = None          # +0x74 is a group's list head only when it points back
        while c and k < 100000:
            stack.append((c, o)); c = rd(c + 0x4c); k += 1
    out["problems"] = out["problems"][:40]
    return out
