"""Read a level's pathfinder data (the ZPathFinder2 object's DBL entry 14, DATA). Format from c47edit
PathfinderInfo.cpp (AdrienTD, GPL-3.0): a name buffer, rooms (BSP nodes over a grid of walkable leaf cells, box
min/max, cell resolution, doors, ...), room instances (by name), door instances.

    python tools/c47pf.py LEVEL.zip [x z ...]      rooms with their boxes; for each (x, z): the rooms containing it
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


class R:
    def __init__(self, b): self.b = b; self.p = 0
    def u32(self): v = struct.unpack_from("<I", self.b, self.p)[0]; self.p += 4; return v
    def i32(self): v = struct.unpack_from("<i", self.b, self.p)[0]; self.p += 4; return v
    def f(self, n=1):
        v = struct.unpack_from("<%df" % n, self.b, self.p); self.p += 4 * n; return v if n > 1 else v[0]
    def skip(self, n): self.p += n


def parse(data):
    r = R(data)
    n = r.u32()
    if n == 0x12312312: n = r.i32()
    names = data[r.p:r.p + n]; r.skip(n)
    name_at = lambda o: names[o:names.index(b"\0", o)].decode("latin-1")
    rooms = []
    for _ in range(r.u32()):
        room = {}
        leaves = []
        for _ in range(r.u32()):
            ec, fe = r.i32(), r.i32(); cx, cz, cy = r.f(3); r.i32()
            leaves.append((cx, cz, cy))
        room["leaves"] = leaves
        nn = r.u32(); r.skip(nn * 11)                  # u16 value, u8 comparison, i32 left, i32 right
        r.skip(r.u32() * 4)                            # layers
        ne = r.u32(); r.skip(ne * 8)                   # leaf edges: neighbour index, then cost
        room["min"] = r.f(3); room["max"] = r.f(3); room["res"] = r.f(3)
        nd = r.u32(); r.skip(nd * 16)                  # doors: position + float
        r.skip(nd * (nd - 1) // 2 * 12)                # door edges
        r.skip(nd * 12)                                # door add data
        r.skip(r.u32() * 12)                           # kongs
        room["name"] = name_at(r.u32())
        rooms.append(room)
    inst = []
    for _ in range(r.u32()):
        nm = name_at(r.u32()); ri = r.i32(); r.skip(len_doors(rooms, ri) * 4)
        inst.append((nm, ri))
    return rooms, inst


def len_doors(rooms, ri):
    return rooms[ri].get("ndoors", 0)


def parse_full(data):
    """parse() needs each room's door count for the instances: re-read with it kept."""
    r = R(data)
    n = r.u32()
    if n == 0x12312312: n = r.i32()
    names = data[r.p:r.p + n]; r.skip(n)
    name_at = lambda o: names[o:names.index(b"\0", o)].decode("latin-1")
    rooms = []
    for _ in range(r.u32()):
        room = {"leaves": []}
        for _ in range(r.u32()):
            r.i32(); r.i32(); cx, cz, cy = r.f(3); r.i32(); room["leaves"].append((cx, cz, cy))
        r.skip(r.u32() * 11); r.skip(r.u32() * 4); r.skip(r.u32() * 8)
        room["min"] = r.f(3); room["max"] = r.f(3); room["res"] = r.f(3)
        nd = r.u32(); room["ndoors"] = nd
        r.skip(nd * 16); r.skip(nd * (nd - 1) // 2 * 12); r.skip(nd * 12); r.skip(r.u32() * 12)
        room["name"] = name_at(r.u32())
        rooms.append(room)
    inst = []
    for _ in range(r.u32()):
        nm = name_at(r.u32()); ri = r.i32(); r.skip(rooms[ri]["ndoors"] * 4); inst.append((nm, ri))
    return rooms, inst


def level_pf(zpath):
    import c47lvl as L, c47spk as S
    lv = L.open_level(zpath)
    for o in lv.objects:
        if o.classname == "ZPathFinder2":
            return parse_full(o.dbl.entries[14][2])
    return [], []


def containing(rooms, x, z):
    out = []
    for i, rm in enumerate(rooms):
        (x0, y0, z0), (x1, y1, z1) = rm["min"], rm["max"]
        if min(x0, x1) <= x <= max(x0, x1) and min(z0, z1) <= z <= max(z0, z1): out.append(i)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    rooms, inst = level_pf(sys.argv[1])
    print("%d rooms, %d instances" % (len(rooms), len(inst)))
    for i, rm in enumerate(rooms):
        print("  %3d %-30s min %s max %s res %s leaves %d" % (i, rm["name"][:30], [round(v) for v in rm["min"]],
              [round(v) for v in rm["max"]], [round(v) for v in rm["res"]], len(rm["leaves"])))
    v = [float(a) for a in sys.argv[2:]]
    for x, z in zip(v[0::2], v[1::2]):
        print("(%g, %g): rooms %s" % (x, z, [rooms[i]["name"] for i in containing(rooms, x, z)]))
