"""Static test (no game run) for the furniture_break feature (tools/c47_furniture_break.py): C1_4's restaurant tables and chairs become
ZSTDOBJ_Shatter props with a Broken group of ZGEOM_QRigidBody pieces and a Remains group, exactly like the vases. Checks on the WRITTEN and
re-read pack: every converted prop's refs resolve to groups; the pieces together hold exactly the prop's faces (vertex positions), have no
lightmap bits and each prop got a DBL of its own; no other object's non-reference properties changed; every reference in the level
resolves; furniture_physics run afterwards leaves the converted props alone. `--stock` = convert nothing (expected FAIL).
In-game behaviour (does a shot table break, do the pieces fall, do guards cope) is queued: tasks/notes/graphics-research.md section 13.
"""
import collections, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
import c47mesh as M, c47spk as S, c47_furniture_break as B, rr_furniture_break as P

SRC = os.path.normpath(os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"))

def plain(o):
    return [(n, t, v) for n, t, v in o.props() if t not in (S.T_REF, S.T_REFTAB) and not isinstance(v, (bytes, S.DBL, list))]

STOCK = "--stock" in sys.argv   # its --stock as a module switch
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    stock = STOCK
    old = S.Level(SRC); lv = S.Level(SRC)
    done = [] if stock else B.apply(lv)
    # under test-results, removed at the end: tempfile.mkdtemp() without dir= put a 5 MB C1_4.zip in the C: temp folder
    # on every run (batch 5 audit; lesson 20)
    res = os.path.join(TOOLS, "test-results"); os.makedirs(res, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="c47_shatter_", dir=res)
    out = os.path.join(tmp, "C1_4.zip")
    lv.dirty.add(lv.objects[0]); lv.save(out)
    new = S.Level(out)
    probs, npieces = B.verify(old, new, done)
    over = M.uv2_overruns(new)                                # (stopped the whole C1_4 build once the armory brought the M60)
    if over: probs.append("%d lightmap UV slots over other meshes: %s" % (len(over), over[:2]))
    names = {d[0] for d in done}
    conv = [o for o in new.objects if o.dbl.entries and o.dbl.entries[0][2] == "ZSTDOBJ_Shatter 0" and o.name in names and o.path[-1:] == [B.GROUP] and o.path[-2] in B.ROOMS]
    offs = [o.dbloff for o in conv]
    if len(set(offs)) != len(offs): probs.append("converted props share DBLs")
    # untouched objects: same non-reference properties (matched by path + name + order)
    ob = collections.defaultdict(list)
    for o in old.objects: ob[(tuple(o.path), o.name)].append(plain(o))
    nb = collections.defaultdict(list)
    for o in new.objects:
        mine = ("Broken_Table", "Broken_Chair", "Remains_Table", "Remains_Chair")
        if o.name.startswith(mine) or (o.path and o.path[-1].startswith(mine)): continue        # the objects this tool added
        nb[(tuple(o.path), o.name)].append(plain(o))
    changed = 0
    for k, v in ob.items():
        if k[1] in names and any(k[0][-1:] == (r,) for r in B.ROOMS): continue
        if nb.get(k) != v: changed += 1
    if changed: probs.append("%d other objects changed" % changed)
    # furniture_physics after the break: converted props keep their Shatter routine
    P.apply(new)
    still = sum(1 for o in new.objects if o.name in names and o.dbl.entries[0][2] == "ZSTDOBJ_Shatter 0" and o.path[-1:] == [B.GROUP] and o.path[-2] in B.ROOMS)
    if still != len(conv): probs.append("furniture_physics touched converted props")
    print("%d props converted (%d pieces); objects %d -> %d; problems: %s" % (len(done), npieces, len(old.objects), len(new.objects), probs[:6] or "none"))
    ok = len(done) >= 50 and npieces >= 200 and not probs
    del new; import shutil; shutil.rmtree(tmp, ignore_errors=True)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
