"""Level editor journal + command line (tasks/notes/level-editor.md, milestone 2).

A level is built by replaying a JOURNAL (mod/levels/<name>.json: object paths and numbers only, no game data) on a
clean level of the GOG install, then saving through the gate (c47lvl.save). The editor GUI writes the same journal.

    python tools/c47ed.py new NAME BASE [OUT]       start mod/levels/NAME.json; BASE/OUT game-relative,
                                                    e.g. C3_BudapestHotel/C3_1.zip C3_BudapestHotel/Airport.zip
    python tools/c47ed.py list NAME [REGEX]         objects after replay: id, class, path, position
    python tools/c47ed.py add NAME OPJSON           append one op (applied once first: a bad op is refused)
    python tools/c47ed.py undo NAME                 drop the last op
    python tools/c47ed.py ops NAME                  print the journal's ops, numbered
    python tools/c47ed.py build NAME [OUTZIP]       replay + save through the gate (default: this checkout's TEST
                                                    install, at the journal's "out" path)
    python tools/c47ed.py boot NAME [SECS]          build a private copy and run it headless (muted, off-screen)
    python tools/c47ed.py bisect NAME [--boot]      first op after which the gate (or, --boot, the game) fails

Ops (objects are addressed by full path "Parent/.../Name", "#k" = the k-th of several with that path):
    {"op": "move",      "obj": P, "pos": [x, y, z]}                    local to the parent, cm
    {"op": "rotate",    "obj": P, "euler": [x, y, z]}                  degrees (c47edit order: Z, X, Y)
    {"op": "duplicate", "obj": P, "name": "optional new name"}
    {"op": "delete",    "obj": P, "null_refs": false}
    {"op": "import",    "from": "C3_BudapestHotel/C3_1.zip", "obj": P, "parent": P,
                        "name": "optional", "pos": [x, y, z], "missing": "error" | "null"}
    {"op": "set",       "obj": P, "member": "Routs", "value": ...}     a DBL member by name (c47spk Obj.set)
    {"op": "setref",    "obj": P, "member": "LODClipGroup", "target": P | null}      an object ref member -> P
                        ("target": [P, ...] for a ref table, e.g. a ZConditionList's GeomList)
    {"op": "setscript", "obj": P, "member": "PathList2", "target": P | null}         a variable of the object's
                        level script (ZTrackLinkScript; declared names, e.g. "int Looping;"), or "value": number
    {"op": "addfile",   "from": "C1_HongKong/C1_1.zip", "file": "Scripts/AllLevels/Std/Pedestrian.sdl"}
                        a file another level's zip has (scripts of imported characters); kept if already there
"""
import json, os, re, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47lvl as L

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
TEST = os.path.join(C47, "build", "Hitman Codename 47 TEST")
LEVELS = os.path.join(C47, "mod", "levels")
OPS = ("move", "rotate", "duplicate", "delete", "import", "set", "setref", "setscript", "addfile")


class OpError(Exception):
    pass


def jpath(name):
    return name if name.lower().endswith(".json") else os.path.join(LEVELS, name + ".json")


def load(name):
    with open(jpath(name), encoding="utf-8") as f:
        return json.load(f)


def store(name, j):
    p = jpath(name); os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(j, f, indent=1); f.write("\n")
    os.replace(tmp, p)


def resolve(lv, ref):
    path, k = ref, 1
    m = re.match(r"^(.*)#(\d+)$", ref)
    if m and L.find_path(lv, m.group(1)) is not None: path, k = m.group(1), int(m.group(2))
    o = L.find_path(lv, path, k)
    if o is None: raise OpError("no object %r" % ref)
    return o


def _check_op(op):
    if not isinstance(op, dict) or op.get("op") not in OPS: raise OpError("unknown op %r" % (op,))
    need = {"move": ("obj", "pos"), "rotate": ("obj", "euler"), "duplicate": ("obj",), "delete": ("obj",),
            "import": ("from", "obj", "parent"), "set": ("obj", "member", "value"),
            "setref": ("obj", "member", "target"), "setscript": ("obj", "member"), "addfile": ("from", "file")}[op["op"]]
    miss = [k for k in need if k not in op]
    if miss: raise OpError("%s needs %s" % (op["op"], ", ".join(miss)))
    if op["op"] == "setscript" and ("target" in op) == ("value" in op): raise OpError("setscript needs target or value")


def apply_op(lv, op, game_dir, cache):
    """Apply one op; returns the path of the object it created / changed."""
    _check_op(op)
    k = op["op"]
    if k == "addfile":
        import zipfile
        with zipfile.ZipFile(os.path.join(game_dir, op["from"])) as z:
            n = [x for x in z.namelist() if x.lower() == op["file"].lower().replace("\\", "/")]
            if not n: raise OpError("%s has no %s" % (op["from"], op["file"]))
            lv.lvl_files[n[0]] = z.read(n[0])
        return n[0]
    o = resolve(lv, op["obj"]) if k != "import" else None
    if k == "move": L.set_pos(lv, o, op["pos"])
    elif k == "rotate": L.set_rot(lv, o, L.euler_to_rows(*op["euler"]))
    elif k == "duplicate": o = L.duplicate(lv, o, op.get("name"))
    elif k == "delete":
        p = L.path_of(o); L.delete(lv, o, null_refs=bool(op.get("null_refs"))); return p
    elif k == "set": o.set(op["member"], op["value"])
    elif k == "setref":
        if isinstance(op["target"], list): t = [resolve(lv, p).id for p in op["target"]]
        else: t = resolve(lv, op["target"]).id if op["target"] else 0
        L.set_ref(lv, o, op["member"], t)
    elif k == "setscript":
        v = (resolve(lv, op["target"]).id if op["target"] else 0) if "target" in op else op["value"]
        L.set_script_var(lv, o, op["member"], v, ref="target" in op)
    elif k == "import":
        src_rel = op["from"]
        if src_rel not in cache: cache[src_rel] = L.open_level(os.path.join(game_dir, src_rel))
        src = cache[src_rel]
        o = L.import_subtree(lv, src, resolve(src, op["obj"]), resolve(lv, op["parent"]), name=op.get("name"),
                             pos=op.get("pos"), missing=op.get("missing", "error"))
    return L.path_of(o)


def replay(j, game_dir=FRESH, upto=None, log=None):
    """The journal's level after its first `upto` ops (all by default)."""
    lv = L.open_level(os.path.join(game_dir, j["base"]))
    cache = {}
    for i, op in enumerate(j["ops"][:upto]):
        try:
            r = apply_op(lv, op, game_dir, cache)
        except (L.RefError, ValueError, KeyError, TypeError, OpError) as e:
            raise OpError("op %d %s: %s" % (i + 1, json.dumps(op)[:120], e))
        if log: log("op %d %s -> %s" % (i + 1, op["op"], r))
    return lv


def apply_journal(lv, j, game_dir=FRESH, log=None, repeat_dir=None):
    """Apply a journal's ops to an already open level (e.g. a level build_mod has changed before): ops address
    objects by path, so they don't depend on the base being the clean file. Imports read from game_dir (their
    PackRepeat textures from repeat_dir's Repeat.*, default game_dir)."""
    cache = {}
    if repeat_dir:
        for op in j["ops"]:
            if op.get("op") == "import" and op["from"] not in cache:
                cache[op["from"]] = L.open_level(os.path.join(game_dir, op["from"]), repeat_dir=repeat_dir)
    for i, op in enumerate(j["ops"]):
        try:
            r = apply_op(lv, op, game_dir, cache)
        except (L.RefError, ValueError, KeyError, TypeError, OpError) as e:
            raise OpError("op %d %s: %s" % (i + 1, json.dumps(op)[:120], e))
        if log: log("op %d %s -> %s" % (i + 1, op["op"], r))
    return lv


def build(j, out_zip, game_dir=FRESH, upto=None):
    lv = replay(j, game_dir, upto)
    L.save(lv, out_zip, base=os.path.join(game_dir, j["base"]))
    return lv


def boot(zip_path, secs=20):
    """Copy zip_path into the TEST install under a private name, run it headless (muted, off-screen, god mode).
    -> (alive, text)."""
    import shutil
    sys.path.insert(0, os.path.join(HERE, "re"))
    import headless, math
    chapter = os.path.basename(os.path.dirname(zip_path)) or "C1_HongKong"
    if not os.path.isdir(os.path.join(headless.GAME, chapter)): chapter = "C1_HongKong"
    path, rel = headless.private_level(chapter)
    shutil.copyfile(zip_path, path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=120)
        try:
            g.advance(2); p0 = g.hero_pos(); g.advance(max(1, secs - 2))
            alive = g.alive()
            return alive, "alive %s, 47 moved %.0f cm" % (alive, math.dist(p0, g.hero_pos()) if alive else -1)
        finally:
            g.close()
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)


def _tmpzip(tag, j):
    d = os.path.join(HERE, "re", "headless_runs"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, "c47ed_%s_%s" % (tag, os.path.basename(j["out"])))


def main(argv):
    if len(argv) < 2 or argv[0] not in ("new", "list", "add", "undo", "ops", "build", "boot", "bisect"):
        print(__doc__); return 2
    cmd, name = argv[0], argv[1]
    if cmd == "new":
        if len(argv) < 3: print("new NAME BASE [OUT]"); return 2
        if os.path.exists(jpath(name)): print("exists:", jpath(name)); return 1
        base = argv[2].replace("\\", "/")
        if not os.path.exists(os.path.join(FRESH, base)): print("no such clean level:", base); return 1
        out = argv[3].replace("\\", "/") if len(argv) > 3 else base.rsplit(".", 1)[0] + "_" + name + ".zip"
        store(name, {"name": name, "base": base, "out": out, "ops": []})
        print("wrote", jpath(name)); return 0
    j = load(name)
    if cmd == "ops":
        for i, op in enumerate(j["ops"], 1): print("%3d %s" % (i, json.dumps(op)))
        return 0
    if cmd == "list":
        lv = replay(j)
        pat = re.compile(argv[2]) if len(argv) > 2 else None
        for o in lv.objects:
            p = L.path_of(o)
            if pat and not pat.search(p): continue
            print("%6d %-16s %s  %s" % (o.id, o.classname, p, " ".join("%.0f" % v for v in L.get_pos(lv, o))))
        return 0
    if cmd == "add":
        op = json.loads(argv[2])
        _check_op(op)
        lv = replay(j)
        try:
            r = apply_op(lv, op, FRESH, {})
        except (L.RefError, ValueError, KeyError, TypeError, OpError) as e:
            print("refused:", e); return 1
        j["ops"].append(op); store(name, j)
        print("op %d %s -> %s%s" % (len(j["ops"]), op["op"], r, ("  warnings: %s" % lv.lvl_warnings) if lv.lvl_warnings else ""))
        return 0
    if cmd == "undo":
        if not j["ops"]: print("no ops"); return 1
        op = j["ops"].pop(); store(name, j); print("dropped", json.dumps(op)); return 0
    if cmd == "build":
        out = argv[2] if len(argv) > 2 else os.path.join(TEST, j["out"])
        t = time.time()
        try:
            lv = build(j, out)
        except L.SaveRefused as e:
            print(e); return 1
        print("built %s (%d ops, %d objects, %.1f s)%s" % (out, len(j["ops"]), len(lv.objects), time.time() - t,
              ("\n  warnings: %s" % lv.lvl_warnings) if lv.lvl_warnings else ""))
        return 0
    if cmd == "boot":
        secs = int(argv[2]) if len(argv) > 2 else 20
        tmp = _tmpzip("boot", j)
        try:
            build(j, tmp)
        except L.SaveRefused as e:
            print(e); return 1
        ok, text = boot(tmp, secs)
        os.remove(tmp)
        print("boot:", text, "->", "OK" if ok else "FAILED"); return 0 if ok else 1
    if cmd == "bisect":
        use_boot = "--boot" in argv
        def good(n):
            tmp = _tmpzip("bisect", j)
            try:
                build(j, tmp, upto=n)
            except (L.SaveRefused, OpError) as e:
                print("  %d ops: gate/replay refuses (%s)" % (n, str(e).splitlines()[0][:100])); return False
            ok = True
            if use_boot: ok, text = boot(tmp); print("  %d ops: %s" % (n, text))
            else: print("  %d ops: gate OK" % n)
            os.remove(tmp); return ok
        n = len(j["ops"])
        if good(n): print("all %d ops good" % n); return 0
        lo, hi = 0, n                                 # good(lo) assumed (the clean level), good(hi) False
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if good(mid): lo = mid
            else: hi = mid
        print("first bad op: %d %s" % (hi, json.dumps(j["ops"][hi - 1]))); return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
