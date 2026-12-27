"""Offline check for c47spk.Level.insert_object: insert a clone of an item group mid-tree, save, reload, and verify
that every object reference in the level still points at the same named object as before (ids shift, targets must
not) - also the scene globals in ZDEF (keyed by absolute id; missing them made inserts before MouseConCam /
CameraControlList crash in camera code). Pack.LGT must come out byte-identical: it holds lightmap TEXTURES keyed by
texture id, not object records (2026-12-06; the old remap scrambled the built laptops' lightmaps). --stock = the
old remap applied: expected FAIL. python tests/test_insert_object.py [LEVEL_ZIP] [ITEM]   exit 0 = pass"""
import copy, os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S
STOCK = "--stock" in sys.argv   # the old c47spk Pack.LGT remap applied to the saved level: expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)

def refs(lv):
    """[(object path/name, entry index path, target path/name)] for every object reference."""
    out = []
    def walk(o, d, pre):
        for k, e in enumerate(d.entries):
            if e[0] == S.T_REF and e[2]:
                t = lv.byid.get(e[2]); out.append(("/".join(o.path + [o.name]), pre + (k,), t and "/".join(t.path + [t.name])))
            elif e[0] == S.T_REFTAB:
                for j, x in enumerate(e[2]):
                    t = lv.byid.get(x); out.append(("/".join(o.path + [o.name]), pre + (k, j), t and "/".join(t.path + [t.name])))
            elif e[0] == S.T_SCRIPT: walk(o, e[2], pre + (k,))
    for o in lv.objects: walk(o, o.dbl, ())
    return out

def side_refs(lv):
    """{key: target path/name} for the ZDEF scene globals and the Pack.LGT records."""
    import zipfile
    out = {}
    z = lv.root.find("FEDZ")
    if z is not None and len(z.multidata or []) > 1:
        for k, e in enumerate(S.DBL.parse(bytes(z.multidata[1]), 0).entries):
            if e[0] == S.T_REF and e[2]:
                t = lv.byid.get(e[2]); out[("ZDEF", k)] = t and "/".join(t.path + [t.name])
    with zipfile.ZipFile(lv.zpath) as zf:
        n = [x for x in zf.namelist() if x.lower() == "pack.lgt"]
        out[("LGT", "bytes")] = zf.read(n[0]) if n else b""
    return out

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src = args[0] if args else os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C4_ColombianRainForest", "C4_3_Laptop.zip")
    item = args[1] if len(args) > 1 else "GunHardBaller"
    lv = S.Level(src); before = refs(lv); side0 = side_refs(lv); n0 = len(lv.objects)
    g = [o for o in lv.objects if o.name == item and o.classname.startswith("ZITEMGROUP")][0]
    parent = [o for o in lv.objects if o.chunk is not g.chunk and any(sc is g.chunk for sc in o.chunk.subchunks)][0]
    n_sub = len([o for o in lv.objects if o.path[:len(g.path) + 1] == g.path + [g.name]])
    if "--subtree" in sys.argv: new = lv.clone_subtree(g, item + "_Copy")
    else: new = lv.insert_object(parent, item + "_Copy", list(lv.header(g.hoff)), copy.deepcopy(g.dbl), (0.0, 0.0, 0.0), bytes(16))
    out = os.path.join(tempfile.gettempdir() if False else os.path.join(TOOLS, "re", "headless_runs"), "insert_check.zip")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    lv.save(out)
    if STOCK:                                        # the old c47spk behaviour: LGT chunk ids shifted like object ids
        import zipfile
        tmp = out + ".stock"
        with zipfile.ZipFile(out) as zi, zipfile.ZipFile(tmp, "w") as zo:
            for info in zi.infolist():
                d = zi.read(info.filename)
                if info.filename.lower() == "pack.lgt":
                    r = S.read_chunk(d)
                    for c in r.subchunks:
                        if c.tag == S.tag("PALN"):
                            i = struct.unpack_from("<I", c.maindata, 0)[0]
                            for m in lv.id_remaps: i = m.get(i, i)
                            c.maindata = struct.pack("<I", i) + c.maindata[4:]
                    d = bytes(S.write_chunk(r, bytearray()))
                zo.writestr(info, d)
        os.replace(tmp, out)
    lv2 = S.Level(out); after = refs(lv2)
    ok = True
    want = n0 + 1 + (n_sub if "--subtree" in sys.argv else 0)
    if len(lv2.objects) != want: print("object count %d -> %d (want %d)" % (n0, len(lv2.objects), want)); ok = False
    a = {(o, k): t for o, k, t in after}
    lost = [(o, k, t, a.get((o, k))) for o, k, t in before if a.get((o, k)) != t]
    for x in lost[:10]: print("ref changed:", x)
    ok = ok and not lost
    side1 = side_refs(lv2)
    side_lost = [(k, v, side1.get(k)) for k, v in side0.items() if side1.get(k) != v]
    for x in side_lost[:10]: print("ZDEF target / Pack.LGT changed:", str(x)[:120])
    ok = ok and not side_lost
    clone = lv2.find(item + "_Copy")
    print("inserted %s as id %d under %s; %d references + %d ZDEF/LGT records checked; %s" % (
        clone and clone.name, clone.id if clone else -1, "/".join(parent.path + [parent.name])[-60:], len(before), len(side0),
        "PASS" if ok else "FAIL"))
    os.remove(out)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
