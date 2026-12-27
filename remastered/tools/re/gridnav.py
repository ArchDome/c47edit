"""Walkable-grid routes for the cheat-free walker (walklib), from the level's own geometry (tools/levelmap.py):
the room / doorway graph (levelnav) only knows boxes, so in C1_3's streets a "doorway" point could sit behind a
building corner and 47 walked into walls (first C1_3 play-through, 2026-12-21: 3 minutes against one wall).

The map: levelmap.Map rasterises the level from above (0.1 m per pixel by default): G = the lowest solid surface per
pixel, walls = steep solid faces crossing 0.5-1.8 m above the local ground. Here:
  blocked = no ground | water | wall | a height step of more than STEP_CM to a neighbour cell (kerbs pass, a drop
            off a roof or a raised floor without stairs does not),
at CELL_CM cells, then grown by RADIUS_CM (47's half width + a margin); doors are geometry in the mesh, so the walls
within DOOR_CLEAR_CM of every door object (levelnav door_objs) and paired doorway (levelnav doors) are cleared first.
A route = A* (8-neighbour, octile) with an extra cost near walls (walk the middle of a pavement, not along a wall),
then string-pulled to the fewest straight legs that stay off blocked cells (the walker walks straight lines).
Single floor: the map is the LOWEST surface, so upper floors / roofs are not routable (C1_3 is street level + the
restaurant's raised floor).
"""
import heapq, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)

CELL_CM = 20.0
RADIUS_CM = 30.0
STEP_CM = 35.0
DOOR_CLEAR_CM = 70.0
NEAR_WALL_CM = 80.0          # cost ramps up within this of a (grown) wall
NEAR_WALL_COST = 3.0
PF_CM = 25.0                 # a pathfinder leaf frees the cells within this
PF_ABOVE_CM = 200.0          # ... unless it lies this far above the mapped ground (a roof)

# per level: ignore geometry below this height (cm), so a covered sewer under a street is not "the floor"
# (C1_3: the north street's sewer channel at -520 made the street above unwalkable on the lowest-surface map)
FLOOR = {"C1_3": -150.0}

ALPHA_BLOCKS = {}            # per level: False = see-through faces (bushes) do not block

_CACHE = {}


class Grid:
    def __init__(self, tag, zpath, nav=None):
        import levelmap
        from scipy import ndimage
        m = levelmap.Map(tag, zpath=zpath, use_zones=False, floor=FLOOR.get(tag))
        v = m.view; f = max(1, int(round(CELL_CM / v.cpp))); self.cell = v.cpp * f
        self.x0, self.z1 = v.x0, v.z1
        H, W = (v.h // f) * f, (v.w // f) * f
        G = m.G[:H, :W]; walls = m.walls[:H, :W].copy(); water = m.water[:H, :W]
        # see-through faces (alpha textures) 0.2-2 m above the ground block too: chain-link fences (C1_3 try6 walked
        # 47 into the fence of the west block's yard for a minute); in jungle levels these are also bushes
        if ALPHA_BLOCKS.get(tag, True): walls |= m.cover[:H, :W]
        if nav is not None:                       # doors are mesh: clear the wall pixels at each door / doorway
            pts = [q for _, q, _ in nav.door_objs] + [p for _, _, p in nav.doors]
            r = int(math.ceil(DOOR_CLEAR_CM / v.cpp)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disc = xx ** 2 + yy ** 2 <= r * r
            for q in pts:
                px, py = int((q[0] - v.x0) / v.cpp), int((v.z1 - q[2]) / v.cpp)
                y0, y1, x0, x1 = py - r, py + r + 1, px - r, px + r + 1
                if y0 < 0 or x0 < 0 or y1 > H or x1 > W: continue
                g = G[py, px]
                if np.isfinite(g) and abs(g - q[1]) > 250: continue        # a door on another floor
                walls[y0:y1, x0:x1] &= ~disc
        nog = ~np.isfinite(G)
        bh = lambda a: a.reshape(H // f, f, W // f, f)
        blk = bh(walls | water).any(axis=(1, 3)) | (bh(nog).mean(axis=(1, 3)) > 0.5)
        with np.errstate(all="ignore"):
            self.h = np.nanmedian(bh(G).transpose(0, 2, 1, 3).reshape(H // f, W // f, f * f), axis=2)
        hh = np.where(np.isfinite(self.h), self.h, -1e6)
        step = np.zeros_like(blk)
        for dy, dx in ((0, 1), (1, 0)):
            a = hh[:hh.shape[0] - dy, :hh.shape[1] - dx]; b = hh[dy:, dx:]
            s = np.abs(a - b) > STEP_CM
            step[:step.shape[0] - dy, :step.shape[1] - dx] |= s; step[dy:, dx:] |= s
        self.raw = blk | step
        rr = int(math.ceil(RADIUS_CM / self.cell))
        st = np.add.outer(np.arange(-rr, rr + 1) ** 2, np.arange(-rr, rr + 1) ** 2) <= rr * rr
        self.blocked = ndimage.binary_dilation(self.raw, structure=st); self.shape = self.blocked.shape
        # the engine's own walkable cells (ZPathFinder2 leaf centres, levelmap.pf_cells) are free whatever the mesh
        # raster says: stairs (the lowest-surface map sees the void under C1_3's entrance steps) and narrow door gaps.
        # Only leaves near the mapped ground (not roofs / upper floors above it).
        self.pf = np.zeros(self.shape, bool)
        try:
            cells, _ = levelmap.pf_cells(m.lev)
        except Exception:
            cells = np.zeros((0, 3))
        pr = max(1, int(round(PF_CM / self.cell)))
        for x, y, z in cells:
            r, c = self.rc((x, y, z))
            if not (0 <= r < self.shape[0] and 0 <= c < self.shape[1]): continue
            g = self.h[r, c]
            if np.isfinite(g) and y > g + PF_ABOVE_CM: continue
            self.pf[max(0, r - pr):r + pr + 1, max(0, c - pr):c + pr + 1] = True
        self.blocked &= ~self.pf
        dist = ndimage.distance_transform_edt(~self.blocked) * self.cell
        self.cost = 1.0 + NEAR_WALL_COST * np.clip(1.0 - dist / NEAR_WALL_CM, 0, 1)
        self.shape = self.blocked.shape

    def rc(self, p):
        return int((self.z1 - p[2]) / self.cell), int((p[0] - self.x0) / self.cell)

    def xyz(self, r, c, y=None):
        h = self.h[r, c] if 0 <= r < self.shape[0] and 0 <= c < self.shape[1] else np.nan
        return np.array([self.x0 + (c + 0.5) * self.cell, float(h) if np.isfinite(h) and y is None else (y or 0.0),
                         self.z1 - (r + 0.5) * self.cell])

    def free(self, r, c):
        return 0 <= r < self.shape[0] and 0 <= c < self.shape[1] and not self.blocked[r, c]

    def nearest_free(self, r, c, maxr=40):
        if self.free(r, c): return r, c
        for k in range(1, maxr):
            best = None
            for dr in range(-k, k + 1):
                for dc in (-k, k) if abs(dr) != k else range(-k, k + 1):
                    if self.free(r + dr, c + dc):
                        d = dr * dr + dc * dc
                        if best is None or d < best[0]: best = (d, r + dr, c + dc)
            if best: return best[1], best[2]
        return None

    def line_free(self, a, b):
        (r0, c0), (r1, c1) = a, b
        n = int(max(abs(r1 - r0), abs(c1 - c0)) * 2) + 1
        for t in np.linspace(0, 1, n):
            r = int(round(r0 + (r1 - r0) * t)); c = int(round(c0 + (c1 - c0) * t))
            if self.blocked[r, c]: return False
        return True

    def astar(self, s, g, limit=3_000_000):
        H, W = self.shape; blocked = self.blocked; cost = self.cost
        D = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
        gr, gc = g
        def hfun(r, c):
            dr, dc = abs(r - gr), abs(c - gc); return (dr + dc) + (1.4142 - 2) * min(dr, dc)
        best = {s: 0.0}; prev = {}; openq = [(hfun(*s), 0.0, s)]; n = 0
        while openq:
            f, d, u = heapq.heappop(openq)
            if u == g: break
            if d > best.get(u, 1e18): continue
            n += 1
            if n > limit: return None
            r, c = u
            for dr, dc, w in D:
                rr, cc = r + dr, c + dc
                if rr < 0 or cc < 0 or rr >= H or cc >= W or blocked[rr, cc]: continue
                if dr and dc and (blocked[r, cc] or blocked[rr, c]): continue      # no corner cutting
                nd = d + w * cost[rr, cc]
                if nd < best.get((rr, cc), 1e18):
                    best[(rr, cc)] = nd; prev[(rr, cc)] = u
                    heapq.heappush(openq, (nd + hfun(rr, cc), nd, (rr, cc)))
        if g not in best: return None
        path = [g]
        while path[-1] != s: path.append(prev[path[-1]])
        return path[::-1]

    def route(self, start, goal):
        """[floor points] from start to goal (world cm), or None if no walkable connection."""
        s = self.nearest_free(*self.rc(start)); g = self.nearest_free(*self.rc(goal))
        if s is None or g is None: return None
        path = self.astar(s, g)
        if path is None: return None
        out = [path[0]]; i = 0                           # string pulling: the farthest cell still in straight sight
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and not self.line_free(path[i], path[j]): j -= 1
            out.append(path[j]); i = j
        pts = [self.xyz(r, c) for r, c in out[1:]]
        if pts: pts[-1] = np.asarray(goal, float) if self.free(*self.rc(goal)) else pts[-1]
        return pts or [np.asarray(goal, float)]

    def learn_blocked(self, p, ahead, r_cm=60.0):
        """A spot 47 could not get past in the game (stuck): block a disc of r_cm around the point `ahead` (world cm),
        so the next route goes round it. Kept for the rest of the run."""
        r0, c0 = self.rc(ahead); k = int(math.ceil(r_cm / self.cell))
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; m = xx ** 2 + yy ** 2 <= k * k
        for dr, dc in zip(yy[m], xx[m]):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < self.shape[0] and 0 <= c < self.shape[1]: self.blocked[r, c] = True; self.raw[r, c] = True
        rs, cs = self.rc(p)
        if 0 <= rs < self.shape[0] and 0 <= cs < self.shape[1]: self.blocked[rs, cs] = False
        self.learned = getattr(self, "learned", 0) + 1

    def sight(self, a, b):
        """No wall cell (unexpanded) on the straight line a -> b: a rough line of sight at eye height."""
        (r0, c0), (r1, c1) = self.rc(a), self.rc(b)
        n = int(max(abs(r1 - r0), abs(c1 - c0)) * 2) + 1
        for t in np.linspace(0.05, 0.95, n):
            r = int(round(r0 + (r1 - r0) * t)); c = int(round(c0 + (c1 - c0) * t))
            if 0 <= r < self.shape[0] and 0 <= c < self.shape[1] and self.raw[r, c] and not self.pf[r, c]: return False
        return True

    def clear(self, a, b):
        """Straight walk a -> b stays off blocked cells."""
        ra, rb = self.rc(a), self.rc(b)
        if not (self.free(*ra) and self.free(*rb)): return False
        return self.line_free(ra, rb)


def load(tag, zpath, nav=None):
    k = (tag, zpath)
    if k not in _CACHE: _CACHE[k] = Grid(tag, zpath, nav)
    return _CACHE[k]


if __name__ == "__main__":
    # offline check: python re/gridnav.py C1_3 x,z x,z [out.png]
    import walklib, levelnav, time
    tag = sys.argv[1]; lv = walklib.Level(tag); nav = levelnav.load(lv.zip)
    t0 = time.time(); gr = load(tag, lv.zip, nav); print("grid %s cells %.0f cm, %.1f s" % (gr.shape, gr.cell, time.time() - t0))
    a = np.array([float(v) for v in sys.argv[2].split(",")]); b = np.array([float(v) for v in sys.argv[3].split(",")])
    a = np.array([a[0], 0, a[1]]); b = np.array([b[0], 0, b[1]])
    t0 = time.time(); r = gr.route(a, b); print("route %.2f s:" % (time.time() - t0), None if r is None else [tuple(np.round(p[[0, 2]])) for p in r])
    if len(sys.argv) > 4:
        from PIL import Image, ImageDraw
        img = np.where(gr.raw[..., None], [30, 30, 30], np.where(gr.blocked[..., None], [110, 90, 90], [200, 190, 160])).astype(np.uint8)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        pts = [gr.rc(a)] + [gr.rc(p) for p in (r or [])]
        d.line([(c, rr) for rr, c in pts], fill=(255, 0, 0), width=3)
        im.save(sys.argv[4])
