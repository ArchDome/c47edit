"""Scratch: which kind of insert keeps C1_4 bootable?  modes: single | subtree | sidegroup | none"""
import os, sys, copy
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S

def run(mode):
    path, rel = headless.private_level("C1_HongKong")
    try:
        lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); lv.reorder_on_insert = "--reorder" in sys.argv; lv.no_count_on_insert = "--nocount" in sys.argv
        g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
        parent = [o for o in lv.objects if any(sc is g.chunk for sc in o.chunk.subchunks)][0]
        if mode == "single":
            lv.insert_object(parent, "GunSilverballer", list(lv.header(g.hoff)), copy.deepcopy(g.dbl), (0.0, 0.0, 0.0), bytes(16), keep_exc=True)
        elif mode == "subtree":
            lv.clone_subtree(g, "GunSilverballer")
        elif mode in ("group", "groupmain"):        # an empty ZGROUP clone: in the clip Items group / in the main tree
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not any(True for _ in o.chunk.subchunks)
                 and o.dbl.entries][0]
            par = parent if mode == "group" else [o for o in lv.objects if o.path == [] and o.chunk.subchunks][0]
            lv.insert_object(par, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16), keep_exc=False)
        elif mode == "lastchild":                   # insert_object under the very last object: no id shifts at all
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            lv.insert_object(lv.objects[-1], "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
        elif mode == "lastgroup":                   # last child of the last TOP-LEVEL group: still no id shifts
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            top = [o for o in lv.objects if o.path == []][-1]
            print("   parent", top.name, top.classname)
            lv.insert_object(top, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
        elif mode == "cliplast":                    # last child of the last top-level CLIP group: no clip id shifts
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            tops = [o for o in lv.objects if o.path == ["<clip>"] and o.chunk.subchunks and o.classname == "ZGROUP"]
            par = tops[-1]
            print("   parent", par.id, par.name, "(clip has", sum(1 for o in lv.objects if o.path[:1] == ["<clip>"]), "objects)")
            lv.insert_object(par, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
        elif mode in ("exitboxes", "checkinside"):  # plain main-tree groups (not inside an included scene)
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            par = lv.find("C1-4__ExitBoxes" if mode == "exitboxes" else "CheckInsideBoxes")
            print("   parent", par.id, par.name, "children", len(par.chunk.subchunks))
            lv.insert_object(par, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
        elif mode == "afterincluded":               # main tree, after every included-scene object, not at the end
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            last_inc = max(o.id for o in lv.objects if o.chunk.tag >> 24 in (2, 3))
            par = [o for o in lv.objects if o.id > last_inc and o.classname == "ZGROUP" and o.chunk.subchunks
                   and o.id < len(lv.objects) - 500][0]
            print("   last included id", last_inc, "parent", par.id, par.name, "of", len(lv.objects))
            lv.insert_object(par, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16))
        elif mode.startswith("under="):             # empty group as first-listed... child of any named object
            z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries and o.get("Routs") == "" and o.get("Create") == 0][0]
            par = [o for o in lv.objects if o.id == int(mode[7:].split("@")[0])][0] if mode.startswith("under=#") else lv.find(mode[6:])
            print("   parent", par.id, par.name, "children", len(par.chunk.subchunks))
            lv.insert_object(par, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16), index=int(mode.split("@")[1]) if "@" in mode else None)
        elif mode == "last":                 # insert as last object of the main tree (ids of others unchanged)
            top = lv.objects[-1]
            lv.append_object("RRDummy", list(lv.header(g.hoff)), copy.deepcopy(g.dbl), (0.0, 0.0, 0.0), bytes(16))
        lv.dirty.add(lv.objects[0])
        lv.save(path)
        if "--nopscr" in sys.argv:
            import testcopy; testcopy.make(path, path, drop=("",))
        gm = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True)
        try:
            gm.advance(10); return "alive" if gm.alive() else "died"
        finally:
            gm.close()
    except Exception as e:
        return "FAILED %s %s" % (type(e).__name__, str(e)[:80])
    finally:
        if os.path.exists(path): os.remove(path)

for m in [a for a in sys.argv[1:] if not a.startswith("--")] or ["none", "single", "last"]:
    print(m, "->", run(m), flush=True)
