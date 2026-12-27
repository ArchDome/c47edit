"""Edit the baked path grid of a level (ZPathFinder2, DBL entry 14): what the game's people walk by.

The game has no tool of ours that bakes it anew, so a place the original grid leaves out (a closed gate, a roadblock) is joined
on here. Layout as in c47edit's PathfinderInfo; what the numbers mean was read off the 112 rooms of C1_4:
  leaf    [edge count, first edge, centre x, centre z, height cell, part]: one flat box of floor, in cells of the room's own size
          (`part`: leaves joined to each other carry the same number, separate parts of a room different ones)
  node    [value, code, below, above]: splits x (codes 1 3 4 6) or z (0 2 5 7) at `value`; a child < 0 is leaf -child, 0 nothing
  layers  the root node of every height cell
  edge    (other leaf, cost): the way centre - middle of the shared border - centre, + 10 for every height cell between them
  doors   the room's ways out; dedges[i (i - 1) / 2 + j] = (length, first point, number of points) of the way from door i to
          door j < i, 10000000 where there is none; the points are in `kongs`, world cm, 15 above the floor
parse() and pack() give back a stock blob byte for byte (tests/test_lei_gate.py data)."""
import heapq, math, struct, sys

NO_WAY = 10000000.0
X_CODES = (1, 3, 4, 6)


def parse(b):
    p = 0
    def u(f):
        nonlocal p
        v = struct.unpack_from("<" + f, b, p); p += struct.calcsize("<" + f)
        return v if len(v) > 1 else v[0]
    n = u("I"); magic = n == 0x12312312
    if magic: n = u("I")
    names = b[p:p + n]; p += n
    rooms = []
    for _ in range(u("I")):
        r = {"leaves": [list(u("iifffi")) for _ in range(u("I"))], "nodes": [list(u("HBii")) for _ in range(u("I"))],
             "layers": [u("i") for _ in range(u("I"))]}
        k = u("I"); to = [u("i") for _ in range(k)]; r["edges"] = list(zip(to, [u("f") for _ in range(k)]))
        r["min"], r["max"], r["res"] = u("3f"), u("3f"), u("3f")
        nd = u("I"); r["doors"] = [u("4f") for _ in range(nd)]
        r["dedges"] = [u("fii") for _ in range(nd * (nd - 1) // 2)]; r["dadd"] = [u("12s") for _ in range(nd)]
        r["kongs"] = [u("3f") for _ in range(u("I"))]; r["name"] = u("I"); rooms.append(r)
    inst = []
    for _ in range(u("I")):
        nm, ri = u("I"), u("i"); inst.append((nm, ri, [u("i") for _ in range(len(rooms[ri]["doors"]))]))
    door_inst = [u("4i") for _ in range(u("I"))]; last = u("I")
    if p != len(b): raise ValueError("path grid: %d of %d bytes read" % (p, len(b)))
    return {"magic": magic, "names": names, "rooms": rooms, "inst": inst, "door_inst": door_inst, "last": last}


def pack(g):
    out = []
    w = lambda f, *v: out.append(struct.pack("<" + f, *v))
    if g["magic"]: w("I", 0x12312312)
    w("I", len(g["names"])); out.append(bytes(g["names"])); w("I", len(g["rooms"]))
    for r in g["rooms"]:
        w("I", len(r["leaves"])); [w("iifffi", *v) for v in r["leaves"]]
        w("I", len(r["nodes"])); [w("HBii", *v) for v in r["nodes"]]
        w("I", len(r["layers"])); w("%di" % len(r["layers"]), *r["layers"])
        w("I", len(r["edges"])); w("%di" % len(r["edges"]), *[e[0] for e in r["edges"]]); w("%df" % len(r["edges"]), *[e[1] for e in r["edges"]])
        for k in ("min", "max", "res"): w("3f", *r[k])
        w("I", len(r["doors"])); [w("4f", *v) for v in r["doors"]]; [w("fii", *v) for v in r["dedges"]]; [w("12s", v) for v in r["dadd"]]
        w("I", len(r["kongs"])); [w("3f", *v) for v in r["kongs"]]; w("I", r["name"])
    w("I", len(g["inst"]))
    for nm, ri, d in g["inst"]: w("Ii", nm, ri); w("%di" % len(d), *d)
    w("I", len(g["door_inst"])); [w("4i", *v) for v in g["door_inst"]]; w("I", g["last"])
    return b"".join(out)


def room(g, name):
    """The room whose instance name ends in \\name."""
    for nm, ri, _ in g["inst"]:
        s = g["names"][nm:g["names"].index(b"\0", nm)].decode("latin-1")
        if s.split("\\")[-1] == name: return g["rooms"][ri]
    raise KeyError(name)


def cells(r):
    """{leaf: (x0, x1, z0, z1, height cell)} in cells."""
    out = {}
    def go(n, x0, x1, z0, z1, y):
        while n > 0:
            v, c, lo, hi = r["nodes"][n]
            if c & 7 in X_CODES: go(lo, x0, min(x1, v), z0, z1, y); x0 = max(x0, v)
            else: go(lo, x0, x1, z0, min(z1, v), y); z0 = max(z0, v)
            n = hi
        if n < 0: out[-n] = (x0, x1, z0, z1, y)
    lim = sys.getrecursionlimit(); sys.setrecursionlimit(max(lim, 5000))
    try:
        for y, root in enumerate(r["layers"]): go(root, 0, size(r, 0), 0, size(r, 2), y)
    finally: sys.setrecursionlimit(lim)
    return out


def size(r, axis): return int(math.ceil((r["max"][axis] - r["min"][axis]) / r["res"][axis]))


def world(r, c):
    m, s = r["min"], r["res"]
    return (m[0] + c[0] * s[0], m[0] + c[1] * s[0], m[2] + c[2] * s[2], m[2] + c[3] * s[2], m[1] + c[4] * s[1])


def neighbours(r):
    return {i: r["edges"][v[1]:v[1] + v[0]] for i, v in enumerate(r["leaves"])}


def _cost(a, b):
    """The edge's cost between two boxes (cells), or None if they do not touch."""
    x0, x1, z0, z1 = max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])
    if x1 < x0 or z1 < z0 or (x1 - x0) + (z1 - z0) < 1: return None
    m = ((x0 + x1) / 2, (z0 + z1) / 2)
    return math.dist(((a[0] + a[1]) / 2, (a[2] + a[3]) / 2), m) + math.dist(m, ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2)) + 10.0 * abs(a[4] - b[4])


def add_floor(r, rects, step=1):
    """rects: (x0, x1, z0, z1, y) world cm, y = the grid's height there (15 above the floor). Adds that floor where the grid has none on
    that height, joins it to what it touches (at most `step` height cells up or down) and links the doors this connects.
    Returns (new leaves, new ways between doors)."""
    new = []
    for x0, x1, z0, z1, y in rects:
        q = [round((x0 - r["min"][0]) / r["res"][0]), round((x1 - r["min"][0]) / r["res"][0]),
             round((z0 - r["min"][2]) / r["res"][2]), round((z1 - r["min"][2]) / r["res"][2])]
        yc = round((y - r["min"][1]) / r["res"][1])
        if not (q[0] < q[1] and q[2] < q[3]): raise ValueError("empty floor %r" % ((x0, x1, z0, z1),))
        def node(v, c, lo, hi): r["nodes"].append([v, c, lo, hi]); return len(r["nodes"]) - 1
        def fill(b, a):                                     # an empty box b that holds a: cut a out of it
            r["leaves"].append([0, 0, (a[0] + a[1]) / 2, (a[2] + a[3]) / 2, float(yc), 0]); n = -(len(r["leaves"]) - 1); new.append(-n)
            if a[0] > b[0]: n = node(a[0], 3, 0, n)
            if a[1] < b[1]: n = node(a[1], 3, n, 0)
            if a[2] > b[2]: n = node(a[2], 5, 0, n)
            if a[3] < b[3]: n = node(a[3], 5, n, 0)
            return n
        def put(n, b):                                      # the node that now stands for n (box b)
            a = (max(b[0], q[0]), min(b[1], q[1]), max(b[2], q[2]), min(b[3], q[3]))
            if n < 0 or a[0] >= a[1] or a[2] >= a[3]: return n
            if n == 0: return fill(b, a)
            v, c, lo, hi = r["nodes"][n]
            bl, bh = ((b[0], min(b[1], v), b[2], b[3]), (max(b[0], v), b[1], b[2], b[3])) if c & 7 in X_CODES else \
                     ((b[0], b[1], b[2], min(b[3], v)), (b[0], b[1], max(b[2], v), b[3]))
            r["nodes"][n][2], r["nodes"][n][3] = put(lo, bl), put(hi, bh)
            return n
        r["layers"][yc] = put(r["layers"][yc], (0, size(r, 0), 0, size(r, 2)))
    # neighbours of the new leaves, both ways
    nb = {i: list(e) for i, e in neighbours(r).items()}; C = cells(r)
    for i in new:
        for j, c in C.items():
            if j == i or abs(c[4] - C[i][4]) > step or any(k == j for k, _ in nb[i]): continue
            k = _cost(C[i], c)
            if k is not None: nb[i].append((j, k)); nb[j].append((i, k))
    r["edges"] = []
    for i, v in enumerate(r["leaves"]): v[0], v[1] = len(nb[i]), len(r["edges"]); r["edges"] += nb[i]
    # one number per joined part: the smallest among its old leaves
    fresh, seen = set(new), set()
    for i in new:
        if i in seen: continue
        st, part = [i], {i}
        while st:
            for j, _ in nb[st.pop()]:
                if j not in part: part.add(j); st.append(j)
        seen |= part; old = [r["leaves"][k][5] for k in part if k not in fresh]
        num = min(old) if old else 1 + max(v[5] for v in r["leaves"])
        for k in part: r["leaves"][k][5] = num
    return len(new), _link_doors(r, nb, C)


def _link_doors(r, nb, C):
    W = {i: world(r, c) for i, c in C.items()}; at = []
    for d in r["doors"]:                                    # the floor each door stands on: the nearest, 15 above it
        at.append(min(W, key=lambda i: math.hypot(max(W[i][0] - d[0], d[0] - W[i][1], 0), max(W[i][2] - d[2], d[2] - W[i][3], 0))
                      + 2 * abs(W[i][4] - 15 - d[1])))
    n = 0
    for i in range(len(at)):
        for j in range(i):
            k = i * (i - 1) // 2 + j
            if r["dedges"][k][0] < NO_WAY: continue
            way = _way(nb, at[i], at[j])
            if way is None: continue
            a, b = r["doors"][i], r["doors"][j]; pts = [(a[0], W[at[i]][4], a[2])]
            for p, q in zip(way, way[1:]):                  # through the middle of each border
                u, v = W[p], W[q]
                pts.append(((max(u[0], v[0]) + min(u[1], v[1])) / 2, v[4], (max(u[2], v[2]) + min(u[3], v[3])) / 2))
            pts.append((b[0], W[at[j]][4], b[2]))
            r["dedges"][k] = (sum(math.dist(p, q) for p, q in zip(pts, pts[1:])), len(r["kongs"]), len(pts)); r["kongs"] += pts; n += 1
    return n


def _way(nb, a, b):
    """The cheapest row of leaves from a to b, or None."""
    best = {a: 0.0}; back = {}; heap = [(0.0, a)]
    while heap:
        d, i = heapq.heappop(heap)
        if i == b:
            w = [b]
            while w[-1] != a: w.append(back[w[-1]])
            return w[::-1]
        if d > best[i]: continue
        for j, c in nb[i]:
            if d + c < best.get(j, 1e18): best[j] = d + c; back[j] = i; heapq.heappush(heap, (d + c, j))
    return None


def grid(lv):
    """(the ZPathFinder2 object, its parsed grid)"""
    o = [o for o in lv.objects if o.classname == "ZPathFinder2"][0]
    return o, parse(o.dbl.entries[14][2])


def store(lv, o, g): o.dbl.entries[14][2] = pack(g); lv.dirty.add(o)
