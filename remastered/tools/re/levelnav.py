"""Room-and-doorway navigation for headless play with REAL input (no teleports): a route is a list of floor points
that 47 walks to one after another (walk_c1_4.py steers him there with the turn keys and W).

Built from the level's own data, read from the local level zip each run (nothing from the game goes into git; the
graph is cached under re/headless_runs/cache/):
- rooms = the ZROOM objects (the engine's visibility / pathfinder rooms). A room's box = the bounding box of the
  world positions of everything under it (walls, floors, props), so the boxes overlap a little: a point belongs to
  the SMALLEST box that holds it.
- doors = ZGATE objects (portals). Each room lists its own gates (names repeat between rooms: "Gate02"); two gates of
  different rooms within DOOR_MATCH cm of each other are the two sides of one doorway. C1_4: 423 placed gates, 366
  paired, 116 rooms in one connected graph (streets, bar, brothel, roof, basement, VIP, guard quarters, kitchen, HQ).
- a route = breadth-first (fewest doorways, then shortest) over the room graph, each doorway as two points: STEP cm
  before it towards the room we come from and STEP cm after it towards the room we go to, then the goal.
Within a room 47 walks straight; furniture is the walker's problem (stuck recovery in walk_c1_4.py).
Rooms never routed through: AVOID (elevator shafts are holes; the backdrop box is scenery).
The engine's own pathfinder data (ZPathFinder2 "PathInfo": a 1 MB per-room grid at 25 cm, StoreGlobalPaths=1) would
give exact walkable cells; not decoded yet (see tasks/notes/walkthrough-c1_4.md).
"""
import collections, heapq, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)

DOOR_MATCH = 60.0
DOOR_FAR = 150.0
STEP = 90.0
SQUARE_DOORS = True      # route points before / after a doorway along the wall normal, not on the line from the last point
DOOR_RE = r"do{2,}r|dframe"    # door objects by name (C1_4 has a "Dooor_01"; "Corridor" must not match)
DOOR_OBJ_CM = 120.0      # a door object this close to a doorway gives its normal when the room boxes can't
SQUARE_MAX = 400.0       # cm: summed distance of the door to both boxes' faces on its normal axis above which it is unclear
AVOID = ("ElevatorShaft", "BackdropBox")
CACHE = os.path.join(HERE, "headless_runs", "cache")
SPOT_CLASSES = ("ZSTDOBJ",)   # plain placed points: guard points / script positions (their yaw = how one stands there)
CACHE_VERSION = 4        # bump when build() output changes (2: placed yaws, 3: classes, 4: every door object)


def build(zpath):
    """{rooms: {name: [min3, max3]}, doors: [[roomA, roomB, [x, y, z]]], objects: {name: [x, y, z]}} from a level zip."""
    import c47spk as S, testcopy
    lv = S.Level(zpath); W = testcopy.world_positions(lv)
    kids = collections.defaultdict(list)
    for o in lv.objects:
        if o.id in W:
            for anc in o.path: kids[anc].append(W[o.id][3, :3])
    rooms = {}
    for o in lv.objects:
        if o.classname == "ZROOM" and kids.get(o.name):
            p = np.array(kids[o.name]); rooms[o.name] = [p.min(0).tolist(), p.max(0).tolist()]
    gates = [(o.path[-1], W[o.id][3, :3]) for o in lv.objects if o.classname == "ZGATE" and o.id in W and o.path]
    P = np.array([p for _, p in gates]); R = [r for r, _ in gates]; doors_pairs = []; seen = set()
    for i in range(len(gates)):
        d = np.linalg.norm(P - P[i], axis=1)
        near = [int(j) for j in np.where(d < DOOR_MATCH)[0] if R[int(j)] != R[i]]
        if not near:                                       # an unpaired gate: its nearest other-room gate within
            far = [int(j) for j in np.argsort(d) if R[int(j)] != R[i] and d[int(j)] < DOOR_FAR][:1]   # DOOR_FAR (C1_4 herbal shop: 116 cm)
            near = far
        for j in near:
            a, b = R[i], R[int(j)]
            if a == b or a not in rooms or b not in rooms: continue
            key = (min(a, b), max(a, b), tuple(np.round((P[i] + P[int(j)]) / 2 / 50)))
            if key in seen: continue
            seen.add(key); doors_pairs.append([a, b, ((P[i] + P[int(j)]) / 2).tolist()])
    objects = {}; yaws = {}; classes = {}; doors = []
    for o in lv.objects:                                   # every door-named object (names repeat: one per floor...)
        if o.id in W and re.search(DOOR_RE, o.name, re.I):
            m = W[o.id]; doors.append([o.name, m[3, :3].tolist(), float(np.degrees(np.arctan2(m[2, 2], m[2, 0])))])
    for o in lv.objects:                                   # named spots the driver aims at (first of each name)
        if o.id in W and o.name not in objects:
            objects[o.name] = W[o.id][3, :3].tolist(); classes[o.name] = o.classname
            m = W[o.id]                                    # placed yaw in the engine's convention: level row 2 = the
            yaws[o.name] = float(np.degrees(np.arctan2(m[2, 2], m[2, 0])))   # object's +0x8c4 row 0 (checked on Hero)
    return {"rooms": rooms, "doors": doors_pairs, "objects": objects, "yaws": yaws, "classes": classes, "door_objs": doors}


def load(zpath):
    """build() cached on the zip's size + mtime."""
    st = os.stat(zpath); os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, "nav%d_%s_%d_%d.json" % (CACHE_VERSION, os.path.basename(zpath).replace(".", "_"), st.st_size, int(st.st_mtime)))
    if os.path.exists(f):
        with open(f) as h: return Nav(json.load(h))
    data = build(zpath)
    with open(f, "w") as h: json.dump(data, h)
    return Nav(data)


class Nav:
    def __init__(self, data):
        self.rooms = {k: (np.array(v[0]), np.array(v[1])) for k, v in data["rooms"].items()}
        self.doors = [(a, b, np.array(p)) for a, b, p in data["doors"]]
        self.objects = {k: np.array(v) for k, v in data["objects"].items()}
        self.yaws = data.get("yaws", {}); self.classes = data.get("classes", {})
        self.door_objs = [(n, np.array(p), y) for n, p, y in data.get("door_objs", [])]
        self.spots = [(k, self.objects[k]) for k, c in self.classes.items() if c in SPOT_CLASSES and k in self.yaws]
        self.adj = collections.defaultdict(list)
        for a, b, p in self.doors:
            if any(s in a for s in AVOID) or any(s in b for s in AVOID): continue
            self.adj[a].append((b, p)); self.adj[b].append((a, p))

    def avoid_room(self, room):
        """Never route through `room` (a tall multi-floor box whose doorways are on another floor)."""
        self.adj.pop(room, None)
        for k in list(self.adj): self.adj[k] = [(b, q) for b, q in self.adj[k] if b != room]

    def block_doorway(self, p, r=80.0):
        """Never route through the doorway(s) within r cm of p (x, z): a locked door the level data can't tell."""
        p = np.asarray(p, float)
        for k in list(self.adj):
            self.adj[k] = [(b, q) for b, q in self.adj[k] if np.linalg.norm((q - p)[[0, 2]]) > r]

    def centre(self, room): lo, hi = self.rooms[room]; return (lo + hi) / 2

    def room_of(self, pos, ytol=60.0, prefer=None):
        """The smallest room box holding pos (x and z inside, y within ytol of the box); None outside every room.
        prefer = the room the walker entered last: kept while pos is still in its box (outdoor boxes overlap a lot:
        C1_4's RoadOutside09 box covers half of RoadOutside07a)."""
        pos = np.asarray(pos, float)
        inside = lambda k: (self.rooms[k][0][0] <= pos[0] <= self.rooms[k][1][0] and self.rooms[k][0][2] <= pos[2] <= self.rooms[k][1][2]
                            and self.rooms[k][0][1] - ytol <= pos[1] <= self.rooms[k][1][1] + ytol)
        if prefer in self.rooms:
            if inside(prefer): return prefer
            nbs = [k for k, _ in self.adj[prefer] if inside(k)]  # walked out of it: one of its neighbours first
            if nbs: return min(nbs, key=self._vol)
        hits = [k for k in self.rooms if inside(k)]
        return min(hits, key=self._vol) if hits else None

    def _vol(self, k): lo, hi = self.rooms[k]; return float(np.prod(np.maximum(hi - lo, 1.0)))

    def room_path(self, a, b):
        """Rooms from a to b: Dijkstra on distance through door points (door count breaks nothing: distances win)."""
        if a == b: return [a], []
        q = [(0.0, a, None)]; prev = {}; dist = {a: 0.0}; door_of = {}
        while q:
            d, r, p = heapq.heappop(q)
            if r == b: break
            if d > dist.get(r, 1e18): continue
            here = p if p is not None else self.centre(r)
            for nb, dp in self.adj[r]:
                nd = d + float(np.linalg.norm((dp - here)[[0, 2]])) + 50.0
                if nd < dist.get(nb, 1e18):
                    dist[nb] = nd; prev[nb] = r; door_of[nb] = dp; heapq.heappush(q, (nd, nb, dp))
        if b not in prev: return None, None
        rooms = [b]; pts = []
        while rooms[-1] != a:
            pts.append(door_of[rooms[-1]]); rooms.append(prev[rooms[-1]])
        return rooms[::-1], pts[::-1]

    def door_normal(self, ra, rb, dp):
        """Unit x or z vector through the doorway at dp from room ra into rb: the axis on which dp lies closest to a face
        of both room boxes (walls here are axis-aligned), pointing from ra's centre side to rb's. None if unclear."""
        best = None
        for ax in (0, 2):
            d = sum(min(abs(dp[ax] - lo[ax]), abs(dp[ax] - hi[ax])) for lo, hi in (self.rooms[ra], self.rooms[rb]))
            if best is None or d < best[0]: best = (d, ax)
        if best[0] > SQUARE_MAX:
            # unclear from the boxes (they overlap; a diagonal wall): the nearest door object's yaw + 90 degrees
            # (a door's yaw runs along its wall: C1_4 Door01_00 yaw 90 on an x-normal wall; Door01a_01 yaw 135)
            near = [(float(np.linalg.norm((q - dp)[[0, 2]])), k) for k, q in self.objects.items()
                    if re.search(DOOR_RE, k, re.I) and k in self.yaws]
            near = [x for x in near if x[0] < DOOR_OBJ_CM]
            if not near: return None
            a = np.radians(self.yaws[min(near)[1]] + 90.0); n = np.array([np.cos(a), 0.0, np.sin(a)])
            c = self.centre(rb) - self.centre(ra)
            return n if float(np.dot(n, c)) >= 0 else -n
        ax = best[1]; n = np.zeros(3)
        n[ax] = 1.0 if self.centre(rb)[ax] > self.centre(ra)[ax] else -1.0
        return n

    def route(self, start, goal, start_room=None):
        """Floor points from start to goal (x, z matter; y is the door's). None if no room path.
        self.route_rooms = the room the walker is in once it has reached each point (same length as the route)."""
        start = np.asarray(start, float); goal = np.asarray(goal, float)
        a, b = self.room_of(start, prefer=start_room), self.room_of(goal)
        self.route_rooms = [b]
        if a is None or b is None: return [goal]                 # outside the room boxes: straight (walker copes)
        rooms, doors = self.room_path(a, b)
        if rooms is None: return None
        out = []; where = []
        for i, dp in enumerate(doors):
            frm = out[-1] if out else start
            to = doors[i + 1] if i + 1 < len(doors) else goal
            nrm = self.door_normal(rooms[i], rooms[i + 1], dp) if SQUARE_DOORS else None
            if nrm is not None:                              # straight through the doorway, along the wall normal
                if not (i == 0 and float(np.dot(start - dp, nrm)) > 0):   # (already past the first doorway's plane: on)
                    out.append(dp - nrm * STEP); where.append(rooms[i])
                    out.append(dp.copy()); where.append(rooms[i])
                out.append(dp + nrm * STEP); where.append(rooms[i + 1])
                continue
            u = (dp - frm); u[1] = 0; n = np.linalg.norm(u)
            v = (to - dp); v[1] = 0; m = np.linalg.norm(v)
            if n > 1: out.append(dp - u / n * min(STEP, n / 2)); where.append(rooms[i])
            out.append(dp.copy()); where.append(rooms[i])
            if m > 1: out.append(dp + v / m * min(STEP, m / 2)); where.append(rooms[i + 1])
        out.append(goal); where.append(b)
        self.route_rooms = where
        return out


if __name__ == "__main__":                                   # python re/levelnav.py <level zip> x,y,z x,y,z
    nv = load(sys.argv[1])                                   #   or: <level zip> --find REGEX (named objects + rooms)
    if sys.argv[2] == "--find":
        import re
        for k, p in sorted(nv.objects.items()):
            if re.search(sys.argv[3], k, re.I): print("%-40s %7.0f %6.0f %7.0f   %s" % (k, p[0], p[1], p[2], nv.room_of(p)))
        sys.exit(0)
    a = [float(v) for v in sys.argv[2].split(",")]; b = [float(v) for v in sys.argv[3].split(",")]
    print(nv.room_of(a), "->", nv.room_of(b))
    rooms, _ = nv.room_path(nv.room_of(a), nv.room_of(b))
    print(" > ".join(rooms or ["(no path)"]))
    for p in nv.route(a, b) or []: print("   %7.0f %6.0f %7.0f   %s" % (p[0], p[1], p[2], nv.room_of(p)))
