"""Static test (no game, a few seconds): no script stores an object's number in a scene int that a save would bring back.

A load builds the level anew and every object gets a new number. saves.rs writes the saved scene ints back, except those
whose NAME says they hold an object (plugins/c47menu/src/scene_ref.rs). A script that stores an object under another name
gets a dead number after a load: guards stopped shooting at Agent Smith, a guard's escort blocked all warnings.

Checked:
  1 every SetSceneInt(name, value) of our tools/*.py script texts and of the clean levels' scripts whose value is an
    object (iRefThis, Ref(), an r... / iRef... variable, or a variable that got one of those) has a name the rule covers
  2 a name of OBJECT_INTS is only ever given 0 or an object: a count under such a name would be lost by a load
  3 every name of OBJECT_INTS is still used by a script or a plugin
  4 saves.rs asks the rule
  5 self-test: planted lines of each kind are found
`--old`: the rule as it was before 2026-12-25 (tables and l..Ref names only): FAILS at 1.  `--root <checkout>`: another tree.
exit 0 = pass"""
import glob, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
if "--root" in sys.argv: ROOT = os.path.abspath(sys.argv[sys.argv.index("--root") + 1])
RULE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "plugins", "c47menu", "src", "scene_ref.rs")   # always this checkout's
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")

SET = re.compile(r'SetSceneInt\s*\(\s*"([^"]+)"\s*,\s*([^;]*?)\s*\)\s*;', re.I)
OBJECT = re.compile(r"(?:iRef\w*|r[A-Z]\w*|(?:TrackLinkObj|GeomObj)\.Ref\(\))$")      # iRefThis, iRefHitman, rBody, Ref()

def object_ints():
    t = open(RULE, encoding="utf-8").read()
    return re.findall(r'b"(\w+)"', t[t.index("OBJECT_INTS: &[&[u8]] = &["):t.index("];")])

def covered(name, listed):
    """scene_ref.rs holds_object."""
    n = name.lower()
    return "reftab" in n or (len(name) > 1 and name[0] == "l" and "ref" in n) or n in listed

def script_text(t, ours):
    t = t.replace('\\"', '"')                                           # texts inside Python "..." strings
    if ours: t = re.sub(r'(?m)"""|^\s*#.*$', "", t)
    return re.sub(r"//[^\n]*", "", t)

def stores(t, listed):
    """[(name, value, is an object)] of one file."""
    objs = set()
    while True:                                                         # variables that were given an object, also via another
        n = len(objs)
        for v, x in re.findall(r'\b(\w+)\s*=\s*([^;=][^;]*);', t):
            x = x.strip(); g = re.fullmatch(r'Com\.GetSceneInt\s*\(\s*"([^"]+)"\s*\)', x, re.I)
            if OBJECT.match(x) or x in objs or (g and covered(g[1], listed)): objs.add(v)
        if len(objs) == n: break
    return [(k, v, bool(OBJECT.match(v)) or v in objs) for k, v in SET.findall(t)]

def faults(files, listed):
    """files: [(where, text)] -> (names not covered, listed names given a count)"""
    lost, dead = [], []
    for where, t in files:
        for name, value, obj in stores(t, listed):
            if obj and not covered(name, listed): dead.append("%s: %s = %s" % (where, name, value))
            if not obj and value != "0" and name.lower() in listed: lost.append("%s: %s = %s" % (where, name, value))
    return sorted(set(dead)), sorted(set(lost))

def sources():
    ours = [(os.path.basename(p), script_text(open(p, encoding="utf-8", errors="replace").read(), True))
            for p in sorted(glob.glob(os.path.join(ROOT, "tools", "rr_*.py")) + [os.path.join(ROOT, "tools", "build_mod.py")])]
    stock = []
    for z in sorted(glob.glob(os.path.join(FRESH, "**", "*.zip"), recursive=True)):
        with zipfile.ZipFile(z) as f:
            stock += [("%s %s" % (os.path.basename(z), os.path.basename(n)), script_text(f.read(n).decode("latin-1"), False))
                      for n in f.namelist() if n.lower().endswith(".sdl")]
    return ours, stock

PLANTS = [('Com.SetSceneInt("RR_Plant", iRefThis);', 0), ('int iRRMe = TrackLinkObj.Ref();\nCom.SetSceneInt("RR_Plant", iRRMe);', 0),
          ('int a = iRefThis;\nint b = a;\nCom.SetSceneInt("RR_Plant", b);', 0), ('Com.SetSceneInt("RR_Escorter", 1);', 1)]
FINE = 'Com.SetSceneInt("lRRPlantRef", iRefThis);\nCom.SetSceneInt("RR_Escorter", 0);\nint n = 3;\nCom.SetSceneInt("RR_Plant", n);'

def main():
    listed = {n.lower() for n in object_ints()}
    checks = {"the rule's list was read": len(listed) > 20}
    names = sorted(listed)
    if "--old" in sys.argv: listed = set()
    ours, stock = sources()
    n_ours = sum(len(stores(t, listed)) for _, t in ours); n_stock = sum(len(stores(t, listed)) for _, t in stock)
    print("scene ints stored: %d in %d of our files, %d in %d clean scripts" % (n_ours, len(ours), n_stock, len(stock)))
    checks["scripts found"] = n_ours > 60 and n_stock > 50
    for what, files in (("our scripts", ours), ("the clean scripts", stock)):
        dead, lost = faults(files, listed)
        for l in dead: print("  dead after a load: " + l)
        for l in lost: print("  a count under an object's name: " + l)
        checks["1 %s: objects only under covered names" % what] = not dead
        checks["2 %s: no count under a listed name" % what] = not lost
    plug = "".join(open(p, encoding="utf-8", errors="replace").read() for p in glob.glob(os.path.join(ROOT, "plugins", "*", "src", "*.rs"))
                   if os.path.basename(p) != "scene_ref.rs")
    used = {k.lower() for _, t in ours + stock for k in re.findall(r'SceneInt\s*\(\s*"(\w+)"', t, re.I)} | {k.lower() for k in re.findall(r'b"(\w+)\\0"', plug)}
    gone = [n for n in names if n not in used]
    if gone: print("  listed, used nowhere: %s" % ", ".join(gone))
    checks["3 every listed name is in use"] = not gone
    sv = open(os.path.join(os.path.dirname(RULE), "saves.rs"), encoding="utf-8").read()
    checks["4 saves.rs asks the rule"] = "scene_ref::holds_object(" in sv
    got = [faults([("plant", p)], {"rr_escorter"}) for p, _ in PLANTS]
    checks["5 self-test"] = all(g[k] and not g[1 - k] for g, (_, k) in zip(got, PLANTS)) and faults([("fine", FINE)], {"rr_escorter"}) == ([], [])
    for k, v in checks.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
