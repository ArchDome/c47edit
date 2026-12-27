"""Static test (no game run): the C1_4 street-civilians journal (mod/levels/c1_4_street_civilians.json, written by
tools/rr_street_civilians.py) builds through the level editor's save gate and wires each civilian correctly.

python tools/tests/test_street_civilians_journal.py           PASS if every check holds
python tools/tests/test_street_civilians_journal.py --stock   the journal without its script Path ops (the men
                                                              would stand still) -> FAIL

Checks per RRStreetCivilian1..4: Pedestrian.sdl in the zip; Ground's LODClipGroup = the imported RegAsianMale mesh;
script Path = <clip>/EnemyPoses/RRStreetWalkN (Looping 1), whose points sit in order at the dense route
(rr_street_civilians.dense_route of ROUTES, each point twice); HelpPoints / SafePoints = Lists/Safepoints; LevelControl = the hero.
Also: the journal on disk is what rr_street_civilians.journal() writes (no hand edits lost on regeneration).
"""
import json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import c47ed as E, c47lvl as L, rr_street_civilians as R

OUT = os.path.join(TOOLS, "re", "headless_runs", "test_street_civilians_journal.zip")


STOCK = "--stock" in sys.argv          # module switch for tests/mutate.py: the journal without its script Path ops
MUTATE = [("const", "STOCK", True)]

def main():
    stock = STOCK
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    checks = []
    def check(name, ok, detail=""):
        checks.append(bool(ok)); print("%-4s %s %s" % ("ok" if ok else "BAD", name, detail))
    j = E.load(R.JOURNAL)
    check("journal on disk = generator output", j == R.journal(), "(%d ops)" % len(j["ops"]))
    if stock: j["ops"] = [o for o in j["ops"] if not (o["op"] == "setscript" and o["member"] == "Path")]
    E.build(j, OUT)                                 # raises SaveRefused if the gate refuses
    check("built through the gate", os.path.exists(OUT))
    with zipfile.ZipFile(OUT) as z:
        check("Pedestrian.sdl in the zip", "Scripts/AllLevels/Std/Pedestrian.sdl" in z.namelist())
    lv = L.open_level(OUT)
    hero = E.resolve(lv, "Characters/Hero/Ground").id
    safe = E.resolve(lv, "Lists/Safepoints").id
    cells = R.street_cells()
    for i, (civ, lod, path, coarse) in enumerate(R.ROUTES, 1):
        pts = [(x, z) for x, y, z in R.dense_route(coarse, cells) for _ in (0, 1)]   # each point twice (rr_street_civilians)
        g = L.find_path(lv, "Characters/RRStreetCivilian%d/Ground" % i)
        if g is None: check("civilian %d" % i, False, "missing"); continue
        d, names = L.script_vars(g)
        val = lambda n: d.entries[2 + names.index(n)][2]
        route = L.find_path(lv, "<clip>/EnemyPoses/RRStreetWalk%d" % i)
        at = [L.get_pos(lv, x) for x in L.subtree(lv, route)[1:]] if route else []
        on_route = len(at) == len(pts) and all(abs(a[0] - x) < 1 and abs(a[2] - z) < 1 for a, (x, z) in zip(at, pts))
        lodok = g.get("LODClipGroup") == E.resolve(lv, "<clip>/Characters/LODGroup/" + lod).id
        ok = (route is not None and val("Path") == route.id and val("Looping") == 1 and on_route and lodok
              and val("PathList2") == safe and val("HelpPoints") == safe and val("SafePoints") == safe
              and val("LevelControl") == hero and str(d.entries[0][2]).endswith("Pedestrian.sdl"))
        check("civilian %d wired (%s, %d route points)" % (i, lod, len(at)), ok)
    os.remove(OUT)
    ok = all(checks)
    print("street civilians journal: %d/%d checks; %s" % (sum(checks), len(checks), "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
