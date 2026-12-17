"""Head-only subdivision of 47's skinned mesh (build feature `smooth_head`, default OFF).   Stage 2 of tasks/notes/re-model-fidelity.md.

    python c47_smooth_head.py LEVEL.zip OUT.zip        # smooth the bald head of every 47 mesh in the level, verify, write
    python c47_smooth_head.py LEVEL.zip --check        # analysis only (what would change)
    ... add  --levels 2  for the second subdivision level (limited to what fits under the 4096-point deform buffer, longest edges first)

How (all from the engine's ZLnkObj code, HitmanDlc 0x0fdb70e0 / 0x0fdb4520 / 0x0fdb41e0; layout in c47skin.py):
 * The live head points are the first 139 points of the Head bone range (point 251..389, "key shape 0"); 13 more key shapes follow
   (the pose blend HPMO), and the render slots 251..543 are those points plus limb copies. So the head cannot just get extra points in
   the blended block (x14 points; the 4096-point deform buffer would overflow). Instead each NEW head vertex is a joint-blend (HPVD) target:
   the engine computes it after the bone transforms as  sum(weight_i * old head point_i)  with weights summing to 1, so it follows the
   head bone and every pose key, and costs one point. The new vertices are inserted as extra render slots right after key block 0
   (index 390 ..), every later point index shifts up (HPTS ends, HPVD, VRMP, HPMO starts, face indices, LCHE).
 * The surface: the faces whose vertices are all unblended head points (quads cut into two triangles first). An edge is split only when
   ALL faces on it are in that set (so the seam to the neck and the open rims never get cracks: faces next to an unsplit edge are refined
   with 1 / 2 split edges). The new vertex positions follow Zorin's modified butterfly scheme (an interpolating scheme: the old vertices
   stay exactly where they are, which they must - they are driven by the pose keys), with the midpoint as the fallback near boundaries.
 * UVs are per face corner, so a new corner's UV is the average of its edge's two corner UVs of that face.
 * HPVD scales its SOURCE points in place (target = w0 * target; for each source: source *= w; target += source; HitmanDlc 0xfdb4a1f, helper
   0xfe776c0). Stock data only blends dedicated points, but our sources are 47's live head points: left alone, every frame they would be
   multiplied by the butterfly weights and the skull collapsed (the first in-game run: only the neck stub left). So after each new group, every
   source s gets a RESTORE group {target s, own weight 1/w, source DUMMY weight 0}: s = (1/w) * (w * s) + 0. DUMMY is one extra point at the
   first inserted slot; its own scaling by 0 keeps it at 0. (Butterfly weights are never 0.)
 * `limbs=True` (build feature smooth_limbs) also subdivides the hands and feet the same way. Their render vertices are VRMP copies of
   per-bone source points, so a stencil there is a blend of the SOURCE points (the copy happens after the blend stage); the weights only
   depend on the topology. Region = faces whose vertices are all copies of points of the hand / finger / foot / toe bones.
Everything is appended to the pack (REVP / CAFP / XTFP / CVUP / CXEP) like c47_transplant; the old data stays unused.
"""
import math, os, struct, sys, zipfile, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S
import c47skin as K
from c47mesh import mesh_raw

HEAD_POINT_CAP = 4096                      # the per-frame deform buffer (0x0fdb4520: float[12288])
SAFETY = 64                                # points kept free below the cap (level 2 only)

def f2raw(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def raw2f(r): return struct.unpack("<f", struct.pack("<I", r))[0]

# ------------------------------------------------------------------ the head description
LIMB_BONES = ("LHand", "LFinger0", "LFinger1", "LFinger2", "RHand", "RFinger0", "RFinger1", "RFinger2", "LFoot", "LToe", "RFoot", "RToe")

def limb_slots(sk):
    """Render slots that are copies (VRMP) of points of the hand / foot bones, {slot: source point}."""
    import bisect
    names = K.bone_names(sk); want = {i for i, n in enumerate(names) if n in LIMB_BONES}
    out = {}
    for d, s in sk.vrmp:
        if bisect.bisect_right(sk.hpts, s // 3) in want: out[d // 3] = s // 3
    return out

def head_info(sk):
    """The pose-blend record of a bald head: (bone, a0, count, keys) or None."""
    for r in sk.hpmo:
        if r["n"] >= 8 and all(e[1] == r["count"] for e in r["entries"]):
            a0 = r["entries"][0][0]
            if all(r["entries"][k][0] == a0 + k * r["count"] for k in range(r["n"])):
                end = a0 + r["n"] * r["count"]
                for b, s, e in sk.ranges():
                    if s == a0 and e == end and b == r["bone"]: return r["bone"], a0, r["count"], r["n"]
    return None

# ------------------------------------------------------------------ butterfly stencils
def butterfly_weights(a, b, adj, V):
    """Modified butterfly stencil for the new vertex on interior edge (a,b): {vertex: weight}. adj[v] = {neighbour: [third vertex of each
    triangle on edge (v,neighbour) in R]}; interior = every edge at v has exactly two triangles. Returns None when no full stencil exists."""
    def ring(v):
        """Ordered neighbours around interior vertex v (closed fan), or None."""
        nb = list(adj[v].keys())
        if any(len(adj[v][n]) != 2 for n in nb): return None
        out = [nb[0]]; prev = None
        while True:
            cur = out[-1]; nxt = [t for t in adj[v][cur] if t != prev]
            if prev is None: nxt = [adj[v][cur][0]]
            if not nxt: return None
            n = nxt[0]
            if n == out[0] and len(out) == len(nb): return out
            if n in out or len(out) > len(nb): return None
            prev = cur; out.append(n)
    def ext_stencil(v, other):
        r = ring(v)
        if r is None or other not in r: return None
        K = len(r); i0 = r.index(other); r = r[i0:] + r[:i0]
        if K == 3: s = [5 / 12, -1 / 12, -1 / 12]
        elif K == 4: s = [3 / 8, 0.0, -1 / 8, 0.0]
        else: s = [(0.25 + math.cos(2 * math.pi * j / K) + 0.5 * math.cos(4 * math.pi * j / K)) / K for j in range(K)]
        w = collections.defaultdict(float); w[v] += 0.75
        for j in range(K): w[r[j]] += s[j]
        return w
    ra, rb = ring(a), ring(b)
    ka = len(ra) if ra else None; kb = len(rb) if rb else None
    if ka is None or kb is None: return None
    if ka == 6 and kb == 6:
        c, d = adj[a][b]
        def wing(p, q, opp):                 # the triangle across edge (p,q) from the triangle (p,q,opp): its third vertex
            t = [x for x in adj[p][q] if x != opp]; return t[0] if t else None
        e_, f_ = wing(a, c, b), wing(c, b, a)
        g_, h_ = wing(b, d, a), wing(d, a, b)
        if None in (e_, f_, g_, h_) or len({a, b, c, d, e_, f_, g_, h_}) != 8: return None
        w = collections.defaultdict(float)
        w[a] += 0.5; w[b] += 0.5; w[c] += 0.125; w[d] += 0.125
        for x in (e_, f_, g_, h_): w[x] -= 0.0625
        return w
    sa = ext_stencil(a, b) if ka != 6 else None
    sb = ext_stencil(b, a) if kb != 6 else None
    if ka != 6 and kb != 6:
        if sa is None or sb is None: return None
        w = collections.defaultdict(float)
        for s in (sa, sb):
            for k, v in s.items(): w[k] += 0.5 * v
        return w
    return sa if ka != 6 else sb

# ------------------------------------------------------------------ the subdivision of one mesh + skin block
class Face:
    __slots__ = ("v", "rec", "uv")           # vertex ids (3 or 4), the 6 u16 face record, 4 (u,v) corners or None

def read_faces(m):
    p = m["p"]
    tris = [tuple(x // 2 for x in struct.unpack_from("<3H", m["tris"], i * 6)) for i in range(p[12])]
    quads = [tuple(x // 2 for x in struct.unpack_from("<4H", m["quads"], i * 8)) for i in range(p[11])]
    recs = [list(struct.unpack_from("<6H", m["ftx"], i * 12)) for i in range(len(m["ftx"]) // 12)]
    if len(recs) != len(tris) + len(quads): raise ValueError("face record count")
    uv = struct.unpack("<%df" % (len(m["uv1"]) // 4), m["uv1"]); ui = 0
    faces = []
    for i, v in enumerate(list(tris) + list(quads)):       # engine order: triangles, then quads (checked on 47: untextured ones sit at 14,15 and the end)
        f = Face(); f.v = list(v); f.rec = recs[i]
        if f.rec[0] & 0xC0: raise ValueError("lit (lightmap) faces")
        if f.rec[0] & 0x30:
            q = uv[ui * 8: ui * 8 + 8]; ui += 1
            f.uv = [(q[0], q[1]), (q[2], q[3]), (q[4], q[5]), (q[6], q[7])][:len(v)]
        else: f.uv = None
        faces.append(f)
    if ui * 8 != len(uv): raise ValueError("uv count")
    return faces

def subdivide(V, faces, H, budget=None, geometry=True):
    """V: list of (x,y,z) for the points; H: set of usable head points. Returns (new faces, new vertex data [(pos, {src: w})], stats);
    the new vertices are numbered len(V) + j in the returned faces (the caller maps them to their final slots).
    budget: split at most this many edges (the longest first; faces beside an unsplit edge are refined with 1 or 2 splits)."""
    nv = len(V)
    # triangulate quads inside the region
    work = []
    for f in faces:
        if len(f.v) == 4 and all(i in H for i in f.v):
            q = f.v
            d02 = math.dist(V[q[0]], V[q[2]]) if geometry else 0.0; d13 = math.dist(V[q[1]], V[q[3]]) if geometry else 1.0
            a, b = ([0, 1, 2], [0, 2, 3]) if d02 <= d13 else ([1, 2, 3], [1, 3, 0])
            for idx in (a, b):
                t = Face(); t.v = [q[i] for i in idx]; t.rec = list(f.rec)
                t.uv = [f.uv[i] for i in idx] if f.uv else None
                work.append(t)
        else: work.append(f)
    inR = [len(f.v) == 3 and all(i in H for i in f.v) for f in work]
    edges = collections.defaultdict(list)             # undirected edge -> [face index]
    for fi, f in enumerate(work):
        n = len(f.v)
        for k in range(n): edges[tuple(sorted((f.v[k], f.v[(k + 1) % n])))].append(fi)
    splittable = {e for e, fs in edges.items() if all(inR[x] for x in fs)}
    if budget is not None and len(splittable) > budget:
        splittable = set(sorted(splittable, key=lambda e: ((-math.dist(V[e[0]], V[e[1]])) if geometry else 0.0, e))[:max(budget, 0)])
    # R adjacency (manifold edges only): adj[v][n] = [third vertices]
    adj = collections.defaultdict(lambda: collections.defaultdict(list))
    for e, fs in edges.items():
        if len(fs) != 2 or not all(inR[x] for x in fs): continue
        for x in fs:
            t = work[x].v; third = [i for i in t if i not in e][0]
            adj[e[0]][e[1]].append(third); adj[e[1]][e[0]].append(third)
    # a vertex touching any non-manifold / seam / boundary edge is not interior: make that visible to ring()
    bad = collections.defaultdict(int)
    for e, fs in edges.items():
        if not (len(fs) == 2 and all(inR[x] for x in fs)):
            bad[e[0]] += 1; bad[e[1]] += 1
    for v in list(adj.keys()):
        if bad[v]:
            for n in list(adj[v].keys()): adj[v][n] = adj[v][n] + [-1] * 0          # keep adjacency, ring() detects open fans itself
    # boundary neighbours (true mesh-boundary edges: one face in total) for the 4-point rule
    bnb = collections.defaultdict(list)
    for e, fs in edges.items():
        if len(fs) == 1 and inR[fs[0]]: bnb[e[0]].append(e[1]); bnb[e[1]].append(e[0])
    newv = {}; vdata = []; kinds = collections.Counter()
    def mid(e): return {e[0]: 0.5, e[1]: 0.5}
    for e in sorted(splittable):
        fs = edges[e]; w = None; kind = "midpoint"
        if len(fs) == 2 and not bad.get(e[0], 0) and not bad.get(e[1], 0) and e[0] in adj and e[1] in adj:
            w = butterfly_weights(e[0], e[1], adj, V); kind = "butterfly"
        elif len(fs) == 2:
            w = None
        if w is None and len(fs) == 1:
            a, b = e
            pa = [x for x in bnb[a] if x != b]; pb = [x for x in bnb[b] if x != a]
            if len(bnb[a]) == 2 and len(bnb[b]) == 2 and len(pa) == 1 and len(pb) == 1 and pa[0] != pb[0]:
                w = {a: 9 / 16, b: 9 / 16, pa[0]: -1 / 16, pb[0]: -1 / 16}; kind = "boundary"
        if w is None: w = mid(e); kind = "midpoint"
        w = {k: v for k, v in w.items() if abs(v) > 1e-9}
        if any(k not in H for k in w): w = mid(e); kind = "midpoint"
        s = sum(w.values()); w = {k: v / s for k, v in w.items()}
        pos = tuple(sum(w[k] * V[k][c] for k in w) for c in range(3))
        newv[e] = nv + len(vdata); vdata.append((pos, w)); kinds[kind] += 1
    out = []
    def lerp(a, b): return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for fi, f in enumerate(work):
        if len(f.v) != 3 or not inR[fi]: out.append(f); continue
        v = f.v; uv = f.uv
        m = [newv.get(tuple(sorted((v[k], v[(k + 1) % 3])))) for k in range(3)]       # m[k] = midpoint of edge k -> k+1
        def mk(ids, uvs):
            t = Face(); t.v = ids; t.rec = list(f.rec); t.uv = uvs; out.append(t)
        mu = [lerp(uv[k], uv[(k + 1) % 3]) if uv else None for k in range(3)]
        n = sum(1 for x in m if x is not None)
        if n == 0: out.append(f)
        elif n == 3:
            mk([v[0], m[0], m[2]], [uv[0], mu[0], mu[2]] if uv else None)
            mk([m[0], v[1], m[1]], [mu[0], uv[1], mu[1]] if uv else None)
            mk([m[2], m[1], v[2]], [mu[2], mu[1], uv[2]] if uv else None)
            mk([m[0], m[1], m[2]], [mu[0], mu[1], mu[2]] if uv else None)
        elif n == 1:
            k = [i for i in range(3) if m[i] is not None][0]; a, b, c = k, (k + 1) % 3, (k + 2) % 3
            mk([v[a], m[a], v[c]], [uv[a], mu[a], uv[c]] if uv else None)
            mk([m[a], v[b], v[c]], [mu[a], uv[b], uv[c]] if uv else None)
        else:
            k = [i for i in range(3) if m[i] is None][0]                  # the unsplit edge is k -> k+1
            a, b, c = k, (k + 1) % 3, (k + 2) % 3                         # edges: b->c (mb) and c->a (mc) are split
            mb, mc = m[b], m[c]; ub, uc = mu[b], mu[c]
            mk([v[a], v[b], mb], [uv[a], uv[b], ub] if uv else None)      # a b mb
            mk([v[a], mb, mc], [uv[a], ub, uc] if uv else None)
            mk([mb, v[c], mc], [ub, uv[c], uc] if uv else None)
    stats = dict(new_vertices=len(vdata), kinds=dict(kinds), faces_in=len(faces), faces_out=len(out),
                 region_tris=sum(inR), splittable=len(splittable))
    return out, vdata, stats

# ------------------------------------------------------------------ the validator of the engine (port of 0x0fdb41e0)
def engine_check(sk, npoints):
    """The marks / contiguity rules of ZLnkObj's range builder: every render slot, HPVD index and VRMP source is marked; inside each
    bone range the marked points must form ONE interval and nothing may stay unassigned. Returns a list of problems."""
    probs = []
    ends = sk.hpts; last = ends[-1]
    mark = bytearray(last)
    for i in range(min(sk.render, last)): mark[i] = 1
    for tgt, tw, srcs in sk.hpvd:
        if tgt >= last: probs.append("HPVD target %d out of range" % tgt); continue
        mark[tgt] = 1
        for s, w in srcs:
            if s >= last: probs.append("HPVD source %d out of range" % s)
            else: mark[s] = 1
    for d, s in sk.vrmp:                                  # (the engine marks the SOURCE of each pair; destinations are render slots)
        if d // 3 >= last or s // 3 >= last: probs.append("VRMP out of range"); continue
        mark[s // 3] = 1
    start = 0
    for b, e in enumerate(ends):
        e = max(e, start)
        first = lastm = None; gap = False
        for i in range(start, e):
            if mark[i]:
                if first is None: first = i
                elif gap: probs.append("bone %d: marked points not contiguous at %d" % (b, i)); break
                lastm = i
            elif first is not None: gap = True
        start = e
    if sk.points != last: probs.append("LCHE points %d != HPTS end %d" % (sk.points, last))
    if npoints != last: probs.append("mesh has %d points, HPTS end %d" % (npoints, last))
    if sk.render > last: probs.append("render count > points")
    if last > HEAD_POINT_CAP: probs.append("more than %d points" % HEAD_POINT_CAP)
    return probs

def simulate(sk, P):
    """Rest-pose model of the post-transform stages: HPVD blends then VRMP copies on the point list P (no bone matrices). Returns the
    render slots. Used to prove the index remap leaves every old vertex where it was."""
    P = [list(p) for p in P]
    for tgt, tw, srcs in sk.hpvd:                         # as the engine does it (HitmanDlc 0xfdb4a1f): the target AND every source are
        w0 = raw2f(tw); P[tgt] = [c * w0 for c in P[tgt]]   # scaled IN PLACE by their weight (helper 0xfe776c0: fld w / fmul [ecx] / fstp [ecx]),
        for s, w in srcs:                                 # then each scaled source is added to the target
            wf = raw2f(w); P[s] = [c * wf for c in P[s]]
            for c in range(3): P[tgt][c] += P[s][c]
    for d, s in sk.vrmp: P[d // 3] = list(P[s // 3])
    return P[:sk.render]

# ------------------------------------------------------------------ apply to one skinned mesh
def smooth_mesh(lv, sk, obj_list, log=print, levels=1, limbs=False, restore=True):
    """Smooth the head of the mesh shared by obj_list (all use the same HEAD block). Appends the data to lv; returns (stats, skin, points) or None."""
    hi = head_info(sk)
    if hi is None: return None
    bone, a0, cnt, nkeys = hi
    m0 = mesh_raw(lv, obj_list[0]); p = m0["p"]; nv = p[10]
    if p[9] & 0x80000000: return None
    V = [struct.unpack_from("<3f", m0["verts"], i * 12) for i in range(nv)]
    over = {g[0] for g in sk.hpvd} | {d // 3 for d, s in sk.vrmp}
    H = {i for i in range(a0, a0 + cnt) if i not in over}
    vp = {}                                          # render slot -> the point whose (post-blend) value it shows
    if limbs:
        ls = limb_slots(sk)
        vp.update(ls); H |= {d for d in ls if d not in {g[0] for g in sk.hpvd} and d < sk.render}
    ins = a0 + cnt                                   # first new slot: right after key block 0
    if not (ins < sk.render): return None
    bad = engine_check(sk, nv)
    if bad: raise ValueError("input skin already inconsistent: %s" % bad[:3])
    faces = read_faces(m0)
    # level 1 (all splittable edges), then optionally level 2 on the result: its stencils are expressed in the ORIGINAL points (composed), and
    # its number of new vertices is limited by the deform-buffer budget (the longest edges split first)
    Vp = [V[vp.get(i, i)] for i in range(nv)]         # the value point's position (bone-local: only the topology matters for limbs)
    new_faces, vdata, stats = subdivide(Vp, faces, H, geometry=not limbs)
    stats["levels"] = 1
    if levels >= 2 and vdata:
        V2 = list(Vp) + [pos for pos, w in vdata]
        H2 = set(H) | set(range(nv, nv + len(vdata)))
        room = HEAD_POINT_CAP - SAFETY - sk.points - len(vdata) - 1     # - 1: the DUMMY slot
        if room > 0:
            nf2, vd2, st2 = subdivide(V2, new_faces, H2, budget=room, geometry=not limbs)
            if vd2:
                for pos, w in vd2:                      # compose: a level-2 source that is a level-1 vertex becomes its own blend
                    comp = collections.defaultdict(float)
                    for k_, wt in w.items():
                        if k_ >= nv:
                            for k2, w2 in vdata[k_ - nv][1].items(): comp[k2] += wt * w2
                        else: comp[k_] += wt
                    vdata.append((pos, dict(comp)))
                new_faces = nf2; stats["levels"] = 2
                stats["kinds"] = {a_: stats["kinds"].get(a_, 0) + st2["kinds"].get(a_, 0) for a_ in set(stats["kinds"]) | set(st2["kinds"])}
                stats["level2_budget_used"] = (len(vd2), room, st2["splittable"])
    mnew = len(vdata)
    if mnew == 0: return None
    stats['new_vertices'] = mnew                     # (vertices on the surface; one more slot, the DUMMY, is inserted below)
    if sk.points + mnew + 1 > HEAD_POINT_CAP:           # safety check: never exceed the engine's deform buffer (level 1 alone too big: leave the mesh as it is)
        log("smooth_head: %d points would exceed the %d-point deform buffer, mesh left unchanged" % (sk.points + mnew, HEAD_POINT_CAP)); return None
    nvert = mnew; mnew = nvert + 1                    # + the DUMMY point at slot ins (see the doc: restore groups)
    def fin(i):                                      # old id / temporary new id -> final point index
        if i >= nv: return ins + 1 + (i - nv)
        return i + mnew if i >= ins else i
    # --- skin block (a deep copy through bytes, then every point index through fin)
    k = K.Skin.parse(S.read_chunk(sk.to_bytes(), 0))
    k.lche = [k.lche[0], k.lche[1] + mnew, k.lche[2] + mnew, k.lche[3] + mnew]
    k.hpts = [e + mnew if e >= ins else e for e in k.hpts]
    for g in k.hpvd:
        g[0] = fin(g[0])
        for s_ in g[2]: s_[0] = fin(s_[0])
    k.vrmp = [[3 * fin(d // 3), 3 * fin(s_ // 3)] for d, s_ in k.vrmp]
    for r in k.hpmo:
        for e in r["entries"]:
            e[0] = fin(e[0])
            if e[3]: e[2] = fin(e[2])
    zero = f2raw(0.0)
    for j, (pos, w) in enumerate(vdata):             # new groups LAST: all their sources are final by then
        srcs = [[fin(vp.get(s_, s_)), f2raw(float(wt))] for s_, wt in sorted(w.items()) if abs(wt) > 1e-6]
        k.hpvd.append([ins + 1 + j, zero, srcs])
        for s_, wr in (srcs if restore else []):      # undo the engine's in-place scaling of each source (s = s / w + 0 * DUMMY)
            k.hpvd.append([s_, f2raw(1.0 / raw2f(wr)), [[ins, zero]]])
    # --- mesh arrays (points, faces, uv)
    Pf = [tuple(v) for v in V[:ins]] + [(0.0, 0.0, 0.0)] + [tuple(pos) for pos, w in vdata] + [tuple(v) for v in V[ins:]]
    if limbs:                                         # stored rest values of the new points = what the engine's blend stage gives (sources may be blended points)
        rs = simulate(k, Pf)
        for j in range(1, mnew): Pf[ins + j] = tuple(rs[ins + j])
    P2 = [struct.pack("<3f", *v) for v in Pf]
    tris = [f for f in new_faces if len(f.v) == 3]; quads = [f for f in new_faces if len(f.v) == 4]
    ordered = tris + quads                            # the engine's order: triangles first, then quads
    tri_b = b"".join(struct.pack("<3H", *[2 * fin(i) for i in f.v]) for f in tris)
    quad_b = b"".join(struct.pack("<4H", *[2 * fin(i) for i in f.v]) for f in quads)
    rec_b = b"".join(struct.pack("<6H", *f.rec) for f in ordered)
    uvs = []
    for f in ordered:
        if f.rec[0] & 0x30:
            c = list(f.uv) + [(0.0, 0.0)] * (4 - len(f.uv))
            uvs += [c[0][0], c[0][1], c[1][0], c[1][1], c[2][0], c[2][1], c[3][0], c[3][1]]
    uv_b = struct.pack("<%df" % len(uvs), *uvs)
    R = lambda t: lv.root.find(t)
    rev, caf, xtf, cvu, cxep = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP", "CXEP"))
    voff = len(rev) // 4; rev += b"".join(P2)
    qoff = len(caf) // 2; caf += quad_b
    toff = len(caf) // 2; caf += tri_b
    uv1o = len(cvu) // 4; cvu += uv_b; uv2o = len(cvu) // 4
    ftxo = len(xtf) + 1
    xtf += struct.pack("<III", uv1o, uv2o, len(ordered)) + rec_b
    exo = len(cxep) + 1; cxep += k.to_bytes()
    lv.add_ftx_faces(len(ordered))                     # scene word 1 = ALL face records in XTFP (the old block stays in the pack): adding only
                                                      # the difference left the count short and the last-loaded objects (sky, backdrop) untextured
    for t, d in (("REVP", rev), ("CAFP", caf), ("XTFP", xtf), ("CVUP", cvu), ("CXEP", cxep)): R(t).maindata = bytes(d)
    heads = bytearray(R("AEHP").maindata)
    for o in obj_list:
        h = list(lv.header(o.hoff))
        if tuple(h[6:13]) + (h[14],) != tuple(p[6:13]) + (p[14],): raise ValueError("objects sharing a HEAD block use different meshes")
        h[1] = exo; h[6], h[7], h[8], h[9] = voff, qoff, toff, ftxo
        h[10], h[11], h[12] = len(P2), len(quads), len(tris)
        n = min(15, (len(heads) - o.hoff) // 4)
        struct.pack_into("<%dI" % n, heads, o.hoff, *h[:n])
    R("AEHP").maindata = bytes(heads)
    stats.update(points=(sk.points, k.points), render=(sk.render, k.render), ins=ins, inserted=mnew, faces_total=(len(faces), len(ordered)))
    return stats, k, P2

def verify(lv_old, lv_new, objs_old, objs_new, k_old, k_new, mnew, ins):
    """Static proof that only the head changed: (1) the new skin passes the engine's range rules; (2) every old render vertex is still
    at the same place after the HPVD / VRMP stages; (3) the new vertices equal their blends; (4) no cracks: every boundary segment of the
    new mesh lies on a boundary segment of the old one. Returns (problems, info)."""
    problems = []
    mo, mn = mesh_raw(lv_old, objs_old[0]), mesh_raw(lv_new, objs_new[0])
    nvo, nvn = mo["p"][10], mn["p"][10]
    Po = [struct.unpack_from("<3f", mo["verts"], i * 12) for i in range(nvo)]
    Pn = [struct.unpack_from("<3f", mn["verts"], i * 12) for i in range(nvn)]
    problems += engine_check(k_new, nvn)
    ro, rn = simulate(k_old, Po), simulate(k_new, Pn)
    fin = lambda i: i + mnew if i >= ins else i
    worst = 0.0
    for i, pos in enumerate(ro):
        q = rn[fin(i)]; worst = max(worst, max(abs(pos[c] - q[c]) for c in range(3)))
    if worst > 1e-4: problems.append("old render vertex moved by %.5f" % worst)
    err = max(max(abs(rn[ins + j][c] - Pn[ins + j][c]) for c in range(3)) for j in range(1, mnew))   # slot ins = the DUMMY (ends at 0)

    if err > 1e-3: problems.append("new vertex differs from its blend by %.5f" % err)
    def edge_counts(m):
        p = m["p"]; c = collections.Counter()
        fs = [struct.unpack_from("<3H", m["tris"], i * 6) for i in range(p[12])] + [struct.unpack_from("<4H", m["quads"], i * 8) for i in range(p[11])]
        for f in fs:
            v = [x // 2 for x in f]
            for a in range(len(v)): c[tuple(sorted((v[a], v[(a + 1) % len(v)])))] += 1
        return c, len(fs)
    co, nfo = edge_counts(mo); cn, nfn = edge_counts(mn)
    # topology: every old edge must either survive with its face count, or be split by ONE new vertex whose two halves carry the same count
    # (a T-junction / crack shows as a count mismatch); fin() = the index shift
    fin2 = lambda i: i + mnew if i >= ins else i
    nb = collections.defaultdict(dict)
    for (a, b), n in cn.items(): nb[a][b] = n; nb[b][a] = n
    nbad = 0
    for (a, b), n in co.items():
        fa, fb = fin2(a), fin2(b); e = tuple(sorted((fa, fb)))
        if cn.get(e) == n: continue
        # a chain fa -> new vertices -> fb whose every segment has the same face count (one split, or two levels of splits)
        ok = False; stack = collections.deque([(fa, 0)]); seen = {fa}      # breadth first: shortest chains first
        while stack and not ok:
            cur, depth = stack.popleft()
            for m, cnt in nb[cur].items():
                if cnt != n: continue
                if m == fb and depth > 0: ok = True; break
                if ins <= m < ins + mnew and m not in seen and depth < 3:
                    seen.add(m); stack.append((m, depth + 1))
        if not ok: nbad += 1
    if nbad: problems.append("%d old edges neither kept nor split cleanly (cracks / T-junctions)" % nbad)
    return problems, dict(old_render_worst=round(worst, 6), blend_err=round(err, 6), faces=(nfo, nfn), open_edges=(sum(1 for n in co.values() if n == 1), sum(1 for n in cn.values() if n == 1)))

def groups_of(lv, objs):
    """Objects sharing one HEAD block, grouped by the mesh arrays they use."""
    g = collections.defaultdict(list)
    for o in objs:
        h = lv.header(o.hoff)
        if len(h) >= 15: g[tuple(h[6:13]) + (h[14],)].append(o)
    return list(g.values())

def apply(lv, log=print, verify_too=False, old=None, levels=1, limbs=False, restore=True):
    """Smooth every 47 head in the level (lv modified in place). Returns [(names, stats)]; raises if verify_too and a check fails.
    restore=False reproduces the first, broken build (no restore groups: the head collapses in game); only for the in-game test's --stock run."""
    out = []
    for off, (ch, raw, objs) in list(K.skins(lv).items()):
        sk = K.Skin.parse(ch)
        if head_info(sk) is None: continue
        for ol in groups_of(lv, objs):
            res = smooth_mesh(lv, sk, ol, log, levels=levels, limbs=limbs, restore=restore)
            if res is None: continue
            st, knew, P2 = res
            if verify_too:
                same = lambda L, o: [x for x in L.objects if x.name == o.name and x.path == o.path][0]
                probs, info = verify(old, lv, [same(old, o) for o in ol], [same(lv, o) for o in ol], sk, knew, st["inserted"], st["ins"])
                st["verify"] = info
                if probs: raise ValueError("verification failed for %s: %s" % (K.objpath(ol[0]), probs))
            out.append((", ".join(K.objpath(o) for o in ol), st))
    return out

def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    levels = int(a[a.index("--levels") + 1]) if "--levels" in a else 1
    lv = S.Level(a[0]); old = S.Level(a[0]); check = a[1] == "--check"
    res = apply(lv, verify_too=True, old=old, levels=levels)
    for names, st in res:
        print("%s: +%d vertices %s, faces %d -> %d, points %d -> %d, render %d -> %d" % (
            names, st["new_vertices"], st["kinds"], st["faces_total"][0], st["faces_total"][1], st["points"][0], st["points"][1], st["render"][0], st["render"][1]))
        print("   verify:", st["verify"])
    if not check and res: lv.save(a[1]); print("wrote", a[1])
    print("%d meshes" % len(res))

if __name__ == "__main__":
    main()
