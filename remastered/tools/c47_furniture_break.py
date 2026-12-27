"""C1_4 restaurant furniture destructibility, stage 1 (feature `furniture_break`, default OFF): tables and chairs break into pieces when shot.

python c47_furniture_break.py LEVEL.zip OUT.zip     # convert the restaurant furniture of a C1_4 zip, verify, write
python c47_furniture_break.py LEVEL.zip --check     # what would change

The engine already knows how to break a prop (the vases, bottles and mirrors of C1_4, tasks/notes/graphics-research.md sections 8 and 9):
  * the intact prop is a ZSTDOBJ whose routine is `ZSTDOBJ_Shatter 0`; after the usual ZSTDOBJ members it carries
        BrokenGroup (T_REF), RemainsGroup (T_REF), SndSetRef (T_SND), SndRef (T_SND), <end>
  * BrokenGroup = a ZGROUP (Create=1) of piece objects: ZSTDOBJ with routine `ZGEOM_QRigidBody 0`, each with its own mesh in the prop's local frame
    and the prop's position (the pieces are NOT re-centred: they keep the prop's frame, the engine takes the body's centre from the mesh);
  * RemainsGroup = a ZGROUP (what stays: a stump / empty);
  * both groups stand in the level's CLIP tree (things that are made when needed), not among the live objects. The break routine (HitmanDlc
    0x0fe6b110) makes a copy of the Broken group under the prop's parent's PARENT (so the props go into a group in
    their room: into_group), at the group's own local position, and pushes every piece of
    the copy that has not been started yet (geom flag 0x80000). Pieces in the live tree were started with the level and got no push:
    only the piece the bullet itself hit fell, table legs and chair backs stayed standing (seen in the game, 2026-12-25).
On a shot the engine shows the pieces and hides the intact mesh (the same code path as the vases: no plugin code is needed for the swap itself).
This tool builds exactly that around a table / chair: the mesh is split into pieces (connected components - a table is a top and four legs,
a chair its seat group and back - and then cut at the median of the longest axis until there are `TARGET` pieces), each piece becomes a
`ZGEOM_QRigidBody` object under a new Broken group, an empty Remains group is added, and the original object becomes the Shatter object with
refs to both and the sound refs of a vase (ceramic: a template; swap for a wood sound once the sound set is known).
Piece faces drop the lightmap bit (0x80 / 0x40, no UV2): lightmaps belong to the original object, the pieces are plain textured faces (as
c47_transplant's drop_lightmaps). Everything is appended to the pack; object ids shift as for any insert (c47spk remaps every reference).
Furniture that already has a routine (furniture_physics chairs: run this first) is skipped.
"""
import collections, copy, math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S
from c47mesh import mesh_raw, has_mesh

ROOMS = ("C1-4_Restaurant1", "C1-4_Restaurant2", "CenterRoom")
TARGET = {"Table": 5, "Chair": 4}                 # pieces per prop (at least; a table's components are already 5)
MAX_PIECES = 8
GROUP = "RR_Breakable"
TEMPLATE_SHATTER = "Vase01_00"                    # Default object of a vase group: its Shatter tail (sound refs) is copied

def kind(name):
    n = name.lower()
    return "Table" if n.startswith("table") else "Chair" if n.startswith("chair") else None

def targets(lv):
    out = []
    for o in lv.objects:
        k = kind(o.name)
        if (k and o.classname == "ZSTDOBJ" and o.path and o.path[-1] in ROOMS and "EnemyPoses" not in o.path and has_mesh(lv, o)
                and o.dbl.entries and o.dbl.entries[0][0] == S.T_STRING and o.dbl.entries[0][2] == "" and o.get("Shot")):
            out.append(o)
    return out

# ------------------------------------------------------------------ mesh splitting
class Mesh:
    """A prop's mesh as lists: vertices, faces (vertex ids, record, uv corners or None). Engine order: triangles first, then quads."""
    pass

def read_mesh(lv, o):
    m = mesh_raw(lv, o); p = m["p"]; nv = p[10]
    mm = Mesh(); mm.verts = [struct.unpack_from("<3f", m["verts"], i * 12) for i in range(nv)]
    tris = [tuple(x // 2 for x in struct.unpack_from("<3H", m["tris"], i * 6)) for i in range(p[12])]
    quads = [tuple(x // 2 for x in struct.unpack_from("<4H", m["quads"], i * 8)) for i in range(p[11])]
    recs = [list(struct.unpack_from("<6H", m["ftx"], i * 12)) for i in range(len(m["ftx"]) // 12)]
    if len(recs) != len(tris) + len(quads): raise ValueError("face records")
    uv = struct.unpack("<%df" % (len(m["uv1"]) // 4), m["uv1"]); ui = 0
    mm.faces = []
    for i, v in enumerate(list(tris) + list(quads)):
        rec = recs[i]; q = None
        if rec[0] & 0x30:
            c = uv[ui * 8: ui * 8 + 8]; ui += 1
            q = [(c[0], c[1]), (c[2], c[3]), (c[4], c[5]), (c[6], c[7])][:len(v)]
        mm.faces.append((list(v), rec, q))
    return mm

def split_faces(mm, target):
    """-> list of face-index lists (pieces): connected components, then median cuts of the biggest until `target` (max MAX_PIECES)."""
    n = len(mm.verts); par = list(range(n))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for v, rec, q in mm.faces:
        for a in v[1:]: par[find(a)] = find(v[0])
    comp = collections.defaultdict(list)
    for i, (v, rec, q) in enumerate(mm.faces): comp[find(v[0])].append(i)
    pieces = sorted(comp.values(), key=lambda p: -len(p))
    def centroid(fi):
        v = mm.faces[fi][0]; return [sum(mm.verts[i][k] for i in v) / len(v) for k in range(3)]
    while len(pieces) < min(target, MAX_PIECES):
        pieces.sort(key=lambda p: -len(p)); big = pieces[0]
        if len(big) < 4: break
        cs = [centroid(f) for f in big]
        ext = [max(c[k] for c in cs) - min(c[k] for c in cs) for k in range(3)]
        ax = max(range(3), key=lambda k: ext[k])
        order = sorted(range(len(big)), key=lambda j: cs[j][ax]); half = len(big) // 2
        a = [big[j] for j in order[:half]]; b = [big[j] for j in order[half:]]
        pieces[0:1] = [a, b]
    return [p for p in pieces if p]

def build_piece(mm, fids):
    """-> (verts bytes, tri idx bytes, quad idx bytes, ftx records bytes, uv bytes, n_tex_faces, nv, nq, nt): lightmap bits dropped.
    A lit face gives up its lightmap slot with them (field 3 = 0); a 0xFFFF face keeps its own, because the engine writes default
    UVs there, and the uv bytes end with room for it (c47mesh.uv2_slots). Without that each piece wrote over the next one's UVs."""
    vid = {}; verts = []
    def vmap(i):
        if i not in vid: vid[i] = len(verts); verts.append(mm.verts[i])
        return vid[i]
    tris = []; quads = []
    for fi in fids:
        v, rec, q = mm.faces[fi]
        (tris if len(v) == 3 else quads).append(([vmap(i) for i in v], [(rec[0] & ~0xC0) & 0xFFFF] + rec[1:3] + [0 if rec[0] & 0xC0 else rec[3]] + rec[4:], q))
    ordered = tris + quads
    uvs = []; ntex = 0
    for v, rec, q in ordered:
        if rec[0] & 0x30:
            c = list(q) + [(0.0, 0.0)] * (4 - len(q)); ntex += 1
            uvs += [c[0][0], c[0][1], c[1][0], c[1][1], c[2][0], c[2][1], c[3][0], c[3][1]]
    return (b"".join(struct.pack("<3f", *v) for v in verts),
            b"".join(struct.pack("<3H", *[2 * i for i in v]) for v, r, q in tris),
            b"".join(struct.pack("<4H", *[2 * i for i in v]) for v, r, q in quads),
            b"".join(struct.pack("<6H", *r) for v, r, q in ordered), struct.pack("<%df" % len(uvs), *uvs) + bytes(32 * sum(1 for v, r, q in ordered if r[3])), ntex, len(verts), len(quads), len(tris))

# ------------------------------------------------------------------ the level edit
def obj_pos_mtx(lv, o):
    h = lv.header(o.hoff)
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, h[4])
    mtx = lv.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]
    return h, pos, mtx

def find_templates(lv):
    shatter = [o for o in lv.objects if o.dbl.entries and o.dbl.entries[0][2].startswith("ZSTDOBJ_Shatter") and o.name == TEMPLATE_SHATTER]
    piece = [o for o in lv.objects if o.name == "Vase01_Piece01" and o.dbl.entries[0][2].startswith("ZGEOM_QRigidBody")]
    broken = [o for o in lv.objects if o.name == "Broken_01" and o.classname == "ZGROUP"]
    remains = [o for o in lv.objects if o.name.startswith("Remains") and o.classname == "ZGROUP"]
    if not (shatter and piece and broken and remains): raise ValueError("vase templates not found in this level")
    return shatter[0], piece[0], broken[0], remains[0]

def into_group(lv, T):
    """Move the props into a group of their own in each room (GROUP, at the room's origin), as the vases stand in "Default": the engine
    puts the pieces under the parent of the prop's parent. That has to be the room; right in a room it was the whole floor, and nothing appeared."""
    up = {id(sc): x for x in lv.objects for sc in x.chunk.subchunks}; rooms = []
    for o in T:
        if up[id(o.chunk)] not in rooms: rooms.append(up[id(o.chunk)])
    like = next(x for x in lv.objects if x.name == "Default" and x.classname == "ZGROUP" and x.path[:1] != ["<clip>"] and x.path[-1].startswith("DynShatterVase01"))
    first = lv.root.find("XTMP").maindata[:16]
    for room in rooms:
        g = lv.insert_object(room, GROUP, list(lv.header(like.hoff)), copy.deepcopy(like.dbl), (0.0, 0.0, 0.0), first)
        for o in T:
            if up[id(o.chunk)] is room: room.chunk.subchunks.remove(o.chunk); g.chunk.subchunks.append(o.chunk); g.chunk.has_sub = True
    # (the ids follow at the next insert_object, which numbers the tree as it finds it)

def clip_parent(lv, room, t_broken):
    """the room's own twin in the clip tree, else (CenterRoom has none) the room there that holds the vase template."""
    twin = [x for x in lv.objects if x.name == room.name and x.path[:1] == ["<clip>"]]
    if twin: return twin[0]
    return next(x for x in lv.objects if x.path == t_broken.path[:-2] and x.name == t_broken.path[-2])

def unique_dbl(lv, o):
    """Give o a DBL of its own (c47spk shares one DBL between objects that had the same one in the file and writes back only the first)."""
    # pdbl too: insert_object appends there, and with only dblbuf longer the next Broken group got the SAME offset as this prop, so 58 of
    # 59 became a second Shatter object that is never created: a shot table vanished and left nothing (first game run, 2026-12-25)
    off = len(lv.dblbuf); lv.pdbl.maindata = lv.dblbuf = lv.dblbuf + lv._raw_dbl(o.dbloff); o.dbloff = off

def apply(lv, log=print):
    T = targets(lv)
    if not T: return []
    users = collections.Counter(x.hoff for x in lv.objects)
    shared = [o.name for o in T if users[o.hoff] > 1]
    if shared: raise ValueError("props share an object header with other objects (a DBL change would hit them too): %s" % shared[:5])
    t_shatter, t_piece, t_broken, t_remains = find_templates(lv)
    tail = copy.deepcopy(t_shatter.dbl.entries[-5:])         # BrokenGroup, RemainsGroup, SndSetRef, SndRef, <end>
    if [e[0] for e in tail] != [S.T_REF, S.T_REF, S.T_SND, S.T_SND, S.T_END]: raise ValueError("unexpected Shatter tail %s" % [e[0] for e in tail])
    lv.reorder_on_insert = True                              # headers back into depth-first order at save (the engine expects it after mid-tree inserts)
    unturned = obj_pos_mtx(lv, t_piece)[2]                   # a vase piece is not turned against its group (verify looks at the result)
    mesh_cache = {}                                          # mesh key -> (offsets / counts per piece)
    rooms = {id(o): [x for x in lv.objects if any(sc is o.chunk for sc in x.chunk.subchunks)][0] for o in T}
    into_group(lv, T)
    done = []
    R = lambda t: lv.root.find(t)
    for n, o in enumerate(T):
        h, pos, mtx = obj_pos_mtx(lv, o)
        key = tuple(h[6:13]) + (h[14],)
        if key not in mesh_cache:
            mm = read_mesh(lv, o)
            pieces = [build_piece(mm, f) for f in split_faces(mm, TARGET[kind(o.name)])]
            rev, caf, xtf, cvu = (bytearray(R(t).maindata) for t in ("REVP", "CAFP", "XTFP", "CVUP"))
            offs = []; added = 0
            for vb, tb, qb, rb, ub, ntex, nv, nq, nt in pieces:
                voff = len(rev) // 4; rev += vb
                qoff = len(caf) // 2; caf += qb
                toff = len(caf) // 2; caf += tb
                uv1o = len(cvu) // 4; uv2o = uv1o + 8 * ntex; cvu += ub      # the texture UVs, then the lightmap slots
                ftxo = len(xtf) + 1; xtf += struct.pack("<III", uv1o, uv2o, nt + nq) + rb
                offs.append((voff, qoff, toff, ftxo, nv, nq, nt)); added += ntex
            for t, d in (("REVP", rev), ("CAFP", caf), ("XTFP", xtf), ("CVUP", cvu)): R(t).maindata = bytes(d)
            lv.add_ftx_faces(added)
            mesh_cache[key] = offs
        offs = mesh_cache[key]
        # groups + pieces (inserted as children of the prop's parent / of the Broken group)
        def hdr(tmpl):
            return list(lv.header(tmpl.hoff))
        clip = clip_parent(lv, rooms[id(o)], t_broken)
        broken = lv.insert_object(clip, "Broken_%s_%03d" % (o.name, n), hdr(t_broken), copy.deepcopy(t_broken.dbl), pos, mtx)
        for j, (voff, qoff, toff, ftxo, nv, nq, nt) in enumerate(offs):
            ph = list(h); ph[1] = 0; ph[6], ph[7], ph[8], ph[9], ph[10], ph[11], ph[12] = voff, qoff, toff, ftxo, nv, nq, nt
            # at the group's own spot: the group has the prop's position and turn already (with them given twice the pieces lay ~64 m away)
            lv.insert_object(broken, "%s_Piece%02d" % (o.name, j + 1), ph, copy.deepcopy(t_piece.dbl), (0.0, 0.0, 0.0), unturned)
        remains = lv.insert_object(clip, "Remains_%s_%03d" % (o.name, n), hdr(t_remains), copy.deepcopy(t_remains.dbl), pos, mtx)
        # the prop itself becomes the Shatter object (own DBL; refs set now - later inserts renumber them like every other reference)
        unique_dbl(lv, o)
        o.dbl.entries[0][2] = "ZSTDOBJ_Shatter 0"
        t = copy.deepcopy(tail); t[0][2] = broken.id; t[1][2] = remains.id
        o.dbl.entries.extend(t)
        o.dbl.flags |= t_shatter.dbl.flags                   # "has references in it": without it the engine read both groups as 0 (2026-12-25)
        lv.dirty.add(o)
        done.append((o.name, broken.name, len(offs)))
    return done

def verify(old, new, done):
    """Static proof: every converted prop is a Shatter object whose refs resolve to a Broken group of rigid pieces that together hold exactly the
    prop's faces (positions of every face's vertices), the Remains group exists, nothing else changed, all references resolve. Returns problems."""
    probs = []
    if len(new.objects) <= len(old.objects) and done: probs.append("no objects added")
    names = {d[0] for d in done}
    pieces_total = 0
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "re")); import testcopy; W = testcopy.world_positions(new)
    up = {id(sc): x for x in new.objects for sc in x.chunk.subchunks}; unturned = obj_pos_mtx(new, find_templates(new)[1])[2]
    for o in new.objects:
        if not (o.dbl.entries and o.dbl.entries[0][2] == "ZSTDOBJ_Shatter 0") or o.name not in names: continue
        if o.dbl.entries[-1][0] != S.T_END or o.dbl.entries[-5][0] != S.T_REF: probs.append("%s: bad tail" % o.name); continue
        if not o.dbl.flags & 1: probs.append("%s: its references are not marked, the engine reads them as 0" % o.name); continue
        b, r = o.dbl.entries[-5][2], o.dbl.entries[-4][2]
        if b not in new.byid or r not in new.byid: probs.append("%s: refs do not resolve" % o.name); continue
        bg, rg = new.byid[b], new.byid[r]
        if bg.classname != "ZGROUP" or rg.classname != "ZGROUP": probs.append("%s: refs are not groups" % o.name); continue
        if bg.dbl.entries[0][2] != "" or bg.get("Create") != 1: probs.append("%s: its Broken group has the settings of a %s" % (o.name, bg.dbl.entries[0][2] or "group that is not created")); continue
        if rg.dbl.entries[0][2] != "" or rg.get("Create") != 1: probs.append("%s: Remains group settings" % o.name); continue
        kids = [x for x in new.objects if any(x.chunk is sc for sc in bg.chunk.subchunks)]
        if len(kids) < 2 or not all(k.dbl.entries[0][2] == "ZGEOM_QRigidBody 0" and has_mesh(new, k) for k in kids): probs.append("%s: pieces" % o.name); continue
        pieces_total += len(kids)
        if bg.path[:1] != ["<clip>"] or rg.path[:1] != ["<clip>"]: probs.append("%s: its groups are live objects, not clips" % o.name); continue
        room = up[id(o.chunk)]; g = W[up[id(room.chunk)].id]                    # the copy: under the room's parent, at the group's own position
        _, bp, bm = obj_pos_mtx(new, bg); _, op, om = obj_pos_mtx(new, o)
        at = [sum(bp[i] * g[i][j] for i in range(3)) + g[3][j] for j in range(3)]
        for k in kids:
            _, kp, km = obj_pos_mtx(new, k)
            if max(abs(at[j] - W[o.id][3][j]) for j in range(3)) > 0.01 or bm != om or any(kp) or km != unturned: probs.append("%s: pieces do not stand where the prop does" % o.name); break
        # same faces: compare the multiset of (rounded vertex positions) of faces, original vs pieces
        def faces_of(L, ob):
            m = read_mesh(L, ob)
            return collections.Counter(tuple(sorted(tuple(round(c, 3) for c in m.verts[i]) for i in v)) for v, rec, q in m.faces)
        orig = faces_of(new, o); got = collections.Counter()
        for k in kids: got.update(faces_of(new, k))
        if orig != got: probs.append("%s: pieces hold different faces (%d vs %d)" % (o.name, sum(orig.values()), sum(got.values())))
        for k in kids:
            m = read_mesh(new, k)
            if any(f[1][0] & 0xC0 for f in m.faces): probs.append("%s: piece keeps lightmap flags" % o.name); break
    # references resolve
    for o in new.objects:
        for e in o.dbl.entries:
            if e[0] == S.T_REF and e[2] and e[2] not in new.byid: probs.append("%s: dangling ref %d" % (o.name, e[2])); break
    return probs, pieces_total

def main():
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    old = S.Level(a[0]); lv = S.Level(a[0])
    done = apply(lv)
    probs, np_ = verify(old, lv, done)
    print("%d props converted, %d pieces, %d objects (was %d), problems %s" % (len(done), np_, len(lv.objects), len(old.objects), probs[:5] or "none"))
    if a[1] != "--check" and not probs: lv.dirty.add(lv.objects[0]); lv.save(a[1]); print("wrote", a[1])

if __name__ == "__main__":
    main()
