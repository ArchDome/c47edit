"""Static test (no game, no browser) for the level editor's server side (tools/c47ed_server.py Session), the code
behind the web page's buttons.

python tools/tests/test_level_editor_server.py           PASS if every check holds
python tools/tests/test_level_editor_server.py --stock   coalescing switched off (every drag step = its own op):
                                                         expected FAIL

On a temporary journal over the clean C3_1: tree + geometry + one texture load; duplicate the front-door scanner,
move it twice and rotate it twice (the journal must keep ONE move and ONE rotate: dragging coalesces), the move
response must carry the new world matrix of the whole subtree; import an object from C1_1; place a copy of a
character; undo; a save through the gate; templates and source search answer.
"""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import c47ed as E, c47ed_server as W, c47lvl as L

RUNS = os.path.join(TOOLS, "re", "headless_runs")
J = os.path.join(RUNS, "test_level_editor_server.json")
SC = "C3_BudapestHotel/C3_1_Facade.zip/C3-1_Facade/Security scanner"


def main():
    stock = "--stock" in sys.argv
    os.makedirs(RUNS, exist_ok=True)
    if os.path.exists(J): os.remove(J)
    E.store(J, {"name": "t", "base": "C3_BudapestHotel/C3_1.zip", "out": "C3_BudapestHotel/C3_1_srvtest.zip", "ops": []})
    checks = []
    def check(name, ok, detail=""):
        checks.append(bool(ok)); print("%-4s %s %s" % ("ok" if ok else "BAD", name, detail))

    s = W.Session(J)
    tree = s.tree()
    blob = s.geom_blob()
    n = struct.unpack_from("<I", blob, 0)[0]
    check("tree + geometry", len(tree) == len(s.lv.objects) and n == len(s.meshkeys) > 1000, "(%d objects, %d meshes, %d KB)" % (len(tree), n, len(blob) // 1024))
    # parse the blob the way viewer.js does
    p = 4; ok = True
    for _ in range(n):
        nc = struct.unpack_from("<I", blob, p)[0]; p += 8 + nc * 12 + nc * 8; p += -(-(nc // 3 * 2) // 4) * 4
        ok = ok and nc % 3 == 0
    check("geometry blob parses to its end", ok and p == len(blob))
    png = None
    for c in L.packs(s.lv)["PAL"].subchunks[:5]:
        png = s.texture_png(struct.unpack_from("<I", c.maindata, 0)[0])
        if png: break
    check("texture as PNG", png and png[:8] == b"\x89PNG\r\n\x1a\n", "(%d bytes)" % len(png or b""))

    r = s.op({"op": "duplicate", "obj": SC})
    s.tree()
    dup = r["result"]
    check("duplicate", r.get("structure") and dup.endswith("Security scanner1"), dup)
    r1 = s.op({"op": "move", "obj": dup, "pos": [600.0, -80.0, 40.0]})
    if stock: s.j["ops"].append(dict(s.j["ops"][-1]))   # what no coalescing would leave
    r2 = s.op({"op": "move", "obj": dup, "pos": [650.0, -80.0, 50.0]})
    s.op({"op": "rotate", "obj": dup, "euler": [0, 90, 0]})
    r4 = s.op({"op": "rotate", "obj": dup, "euler": [0, 60, 0]})
    kinds = [o["op"] for o in s.j["ops"]]
    check("drag coalesces to one move + one rotate", kinds == ["duplicate", "move", "rotate"], kinds)
    ch = r2.get("changed") or []
    top = [c for c in ch if c["id"] == E.resolve(s.lv, dup).id]
    check("move answers with the subtree's world matrices", len(ch) == 11 and top and abs(top[0]["w"][12] - 650) < 0.01 and abs(top[0]["w"][14] - 50) < 0.01,
          "(%d entries)" % len(ch))
    e = L.rows_to_euler(L.get_rot(s.lv, E.resolve(s.lv, dup)))
    check("rotation applied", abs(e[1] - 60) < 0.01, "(%.2f)" % e[1])

    found = s.src_search("C1_HongKong/C1_1.zip", "templepark.zip/")
    st = next(f for f in found if f["c"] == "ZSTDOBJ")
    r = s.op({"op": "import", "from": "C1_HongKong/C1_1.zip", "obj": st["path"], "parent": "C3_BudapestHotel/C3_1_Facade.zip/C3-1_Facade",
              "pos": [900.0, -80.0, 50.0], "missing": "null"})
    s.tree()
    check("import from another level", r.get("structure") and E.resolve(s.lv, r["result"]) is not None, r["result"])
    t = s.templates()
    check("templates (characters, items)", len(t["characters"]) > 20 and len(t["items"]) > 5, "(%d, %d)" % (len(t["characters"]), len(t["items"])))
    r = s.op({"op": "duplicate", "obj": t["characters"][0]})
    s.tree()
    r = s.op({"op": "move", "obj": r["result"], "pos": [700.0, -80.0, 100.0]})
    check("place a character copy", "changed" in r, r["result"])
    nops = len(s.j["ops"])
    s.j["ops"].pop(); E.store(J, s.j); s.reload()
    check("undo replays the journal", len(s.j["ops"]) == nops - 1 and len(s.lv.objects) > 0)
    out = os.path.join(RUNS, "test_level_editor_server.zip")
    E.build(s.j, out)                                # raises SaveRefused if the gate refuses
    check("save through the gate", os.path.exists(out))
    for f in (J, out):
        try: os.remove(f)
        except OSError: pass
    ok = all(checks)
    print("level editor server: %d/%d checks; %s" % (sum(checks), len(checks), "PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
