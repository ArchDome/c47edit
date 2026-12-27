"""Static test (no game): feature eax_tuning (tools/c47_eax.py, mod/eax_tuning.ini).
 1. C1_4 (built): the room table parses (>= 100 rooms, every record's fields sane: preset 0-25, decay 0.1-20 s ...), and the known room C1-4_RoadOutside07 is
    CITY 7.5 / 0.5 / -1000 / -800 / decay 1.49 (the EAX CITY numbers, proof of the field layout).
 2. The default table (the ini's [global] / [preset ...]): after a save and reload every room's reverb and room_hf are lower or equal, the STONEROOM
    rooms (Lee Hong's basement) have a longer decay and later first echoes, presets / flags / the number of objects are unchanged, all values inside the EAX 2.0 limits.
 3. Variants a, b, c exist and order by darkness (room_hf of a Basement room: a > default > b > c); a room section overrides absolutely; an empty table changes nothing.
`--stock`: the level untouched, claimed tuned (expected FAIL)."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S, c47_eax as E
RUN_ALONE = False
STOCK = "--stock" in sys.argv   # the module switch (tests/mutate.py const): the level untouched, claimed tuned
MUTATE = [("const", "STOCK", True)]
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print("%-4s %s" % ("ok" if cond else "FAIL", name))

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    lv = S.Level(src); base = E.table(lv)
    check("room table parses: %d rooms" % len(base), len(base) >= 100)
    check("every record sane", all(0 <= r["preset"] <= 25 and 0.1 <= r["decay"] <= 20 and r["room"] <= 0 and 0 <= r["diffusion"] <= 1 for n, r in base))
    city = [r for n, r in base if n.endswith("C1-4_RoadOutside07")][0]
    check("RoadOutside07 = EAX CITY (layout proof)", city["preset"] == 16 and abs(city["size"] - 7.5) < 1e-3 and city["room_hf"] == -800 and abs(city["decay"] - 1.49) < 1e-2)
    out = os.path.join(tempfile.gettempdir(), "eax_tuning_test.zip")
    nobj = len(lv.objects)
    n = 0 if STOCK else E.apply(lv)
    lv.dirty.add(lv.objects[0]); lv.save(out)
    l2 = S.Level(out); new = E.table(l2)
    check("tuned %d rooms, same room count and object count" % n, n > 0 and len(new) == len(base) and len(l2.objects) == nobj)
    check("presets and flags unchanged", all(a["preset"] == b["preset"] and a["flags"] == b["flags"] for (_, a), (_, b) in zip(base, new)))
    check("reverb and room_hf not louder / brighter in any room", all(b["reverb"] <= a["reverb"] and b["room_hf"] <= a["room_hf"] for (_, a), (_, b) in zip(base, new)))
    st = [(a, b) for (_, a), (_, b) in zip(base, new) if a["preset"] == 5]
    check("%d STONEROOM rooms: decay longer, first echo later" % len(st), st and all(b["decay"] > a["decay"] and b["reflections_delay"] >= a["reflections_delay"] for a, b in st))
    lim = all(E.LIMITS[f][0] <= r[f] <= E.LIMITS[f][1] for _, r in new for f in E.LIMITS)
    check("all values inside the EAX 2.0 limits", lim)
    hf = {}
    for v in ("a", None, "b", "c"):
        l3 = S.Level(src); E.apply(l3, variant=v)
        hf[v] = [r["room_hf"] for n_, r in E.table(l3) if n_.endswith("C1-4_Basement_Corridor01")][0]
    check("variants order by darkness %s" % hf, hf["a"] > hf[None] > hf["b"] > hf["c"])
    l4 = S.Level(src); E.apply(l4, {"global": {}, "preset": {}, "room": {"C1-4_Basement_Corridor01": {"decay": 9.0}}})
    r4 = dict((n_.split("\\")[-1], r) for n_, r in E.table(l4))
    check("room section sets absolutely, others untouched", r4["C1-4_Basement_Corridor01"]["decay"] == 9.0 and E.get(l4, E.records(l4)[1][0]) == base[1][1])
    l5 = S.Level(src); check("empty table changes nothing", E.apply(l5, {"global": {}, "preset": {}, "room": {}}) == 0)
    os.remove(out)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
