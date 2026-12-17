"""In game (lockstep, muted, off-screen): levels edited with the level editor's operations (tools/c47lvl.py) load and run.
Two variants, each booted headless for 20 s of game time with god mode:
  import - clean C1_1 + C3_1's front-door Security scanner imported next to 47 (meshes, textures, lightmaps, the
           lamp's texture animation), rotated, duplicated, one lamp of the copy deleted (= test_level_edit_ops' edit)
  c3dup  - clean C3_1 (the airport's base level) with its front-door scanner duplicated, moved 3 m and a hotel
           ashtray-sized prop deleted elsewhere (delete in a level with ~19000 objects, ids shifted down)
Pass = the game is alive at the end and 47 stands within 2 m of where he started (the level ran normally).
exit 0 = pass. RUN with: python tools/tests/run_all.py level_edit_boot   (or directly)
"""
import os, sys, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, c47lvl as L
import test_level_edit_ops as T

FRESH = T.FRESH


def edit(kind, out):
    if kind == "import":
        dst, *_ = T.build(out)
        L.save(dst, out, base=T.BASE)
        return
    base = os.path.join(FRESH, "C3_BudapestHotel", "C3_1.zip")
    lv = L.open_level(base)
    sc = L.find_path(lv, T.SCANNER)
    d = L.duplicate(lv, sc)
    p = L.get_pos(lv, sc); L.set_pos(lv, d, (p[0], p[1], p[2] + 300))
    victim = next(o for o in reversed(lv.objects) if o.classname == "ZSTDOBJ" and not o.chunk.subchunks
                  and not L.referrers(lv, {o.id}) and o.path and "Facade" not in "/".join(o.path))
    print("  c3dup: deleting", L.path_of(victim)[-80:])
    L.delete(lv, victim)
    L.save(lv, out, base=base)


def run(kind):
    chapter = "C1_HongKong" if kind == "import" else "C3_BudapestHotel"
    path, rel = headless.private_level(chapter)
    try:
        edit(kind, path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=120)
        try:
            g.advance(2); p0 = g.hero_pos()
            g.advance(18)
            alive = g.alive(); p1 = g.hero_pos() if alive else p0
            moved = math.dist(p0, p1)
            print("  %s: alive %s, 47 moved %.0f cm" % (kind, alive, moved))
            return alive and moved < 200
        finally:
            g.close()
    except Exception as e:
        print(kind, "error:", type(e).__name__, str(e)[:200])
        return False
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)


def main():
    kinds = [a for a in sys.argv[1:] if not a.startswith("-")] or ["import", "c3dup"]
    res = {k: run(k) for k in kinds}
    ok = all(res.values())
    print("edited levels: " + ", ".join("%s %s" % (k, "runs" if v else "FAILED") for k, v in res.items()) +
          "; " + ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
