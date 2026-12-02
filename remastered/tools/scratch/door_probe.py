"""Probe (saves, full save step 3): find C47's door objects and their state fields.
Doors.cpp's message handler is HitmanDlc 0xfcc68e0, slot 0x2c of three door vtables (0xfeb0320, 0xfeb0370,
0xfeb0450; NormalDoor / DoubleDoor / SlidingDoor?). Door instances are not in the object table, so: scan committed
private memory for those vtable values, print each instance's status (+0x7d: 0/1 open, 2/3 closed), locked flag
(+0x1d), key (+0x81), geometry ref (+0x91), and which object-table objects point at it (offset) - the link a
plugin can follow from a level object to its door.
`door_probe.py [level]` (default C1_4).
"""
import os, sys, struct, ctypes
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from clip_scan_regions import regions

VTS = (0x0feb0320, 0x0feb0370, 0x0feb0450)

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_4.zip"
    g = headless.Game(level, lock=True)
    try:
        g.advance(4)
        p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
        want = np.array([v + rb for v in VTS], dtype="<u4")
        inst = []
        for base, size in regions(p.h):
            try: b = p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[: len(b) // 4 * 4], dtype="<u4")
            for i in np.nonzero(np.isin(a, want))[0]: inst.append((base + 4 * int(i), int(a[i]) - rb))
        print(len(inst), "door instances")
        table = p.u32(g._sysmem() + 0xd)
        raw = np.frombuffer(p.read(table, 0x40000 * 4), dtype="<u4")
        objs = [int(o) for o in raw[(raw != 0) & (raw != 0xffffffff)]]
        # which table objects hold a pointer to a door instance in their first 0x400 bytes
        owners = {}
        addrs = {d for d, _ in inst}
        for o in objs:
            try: b = np.frombuffer(p.read(o, 0x400), dtype="<u4")
            except OSError: continue
            for j in np.nonzero(np.isin(b, np.array(sorted(addrs), dtype="<u4")))[0]: owners.setdefault(int(b[j]), []).append((o, 4 * int(j)))
        for d, vt in inst[:40]:
            st = p.u32(d + 0x7d); lk = p.read(d + 0x1d, 1)[0]; key = p.u32(d + 0x81)
            try: ks = p.cstr(key, 40) if key else ""
            except OSError: ks = "?"
            gref = p.u32(d + 0x91); gname = ""
            try:
                if gref: gname = p.cstr(p.u32(gref + 0x34), 60)
            except OSError: gname = "?"
            own = []
            for o, off in owners.get(d, [])[:3]:
                try: on = p.cstr(p.u32(o + 0x34), 50)
                except OSError: on = "?"
                own.append("%#x+%#x vt %#x %r" % (o, off, p.u32(o) - rb, on))
            try: gp = struct.unpack("<3f", p.read(gref + 8, 12)) if gref else ()
            except OSError: gp = ()
            print("  %#x status %d locked %d geom %r at %s" % (d, st, lk, gname, tuple(round(v) for v in gp)))
    finally:
        g.close()

if __name__ == "__main__":
    main()
