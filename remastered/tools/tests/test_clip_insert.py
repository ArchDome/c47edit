"""In game (lockstep): inserting objects into a mission level must not break it.
Two C1_4 variants, each booted headless for 10 s of game time:
  clip  - c47spk.clone_subtree(GunHardBaller -> GunSilverballer) inside the clip-tree Items group (14 new objects,
          every main-tree id shifts)
  early - an empty group as the FIRST child of MainSetup's Camera group (shifts MouseConCam / CameraControlList)
Both crashed in camera code (HitmanDlc CamFollowGeom routine) until insert_object also renumbered the ZDEF scene
globals. (Pack.LGT is lightmap textures, not object records: it must stay unchanged - verified 2026-12-06, both run.)  exit 0 = pass"""
import copy, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S

def variant(lv, kind):
    if kind == "clip":
        g = [o for o in lv.objects if o.name == "GunHardBaller" and o.classname == "ZITEMGROUPWEAPON"][0]
        lv.clone_subtree(g, "GunSilverballer")
    else:
        z = [o for o in lv.objects if o.classname == "ZGROUP" and not o.chunk.subchunks and o.dbl.entries
             and o.get("Routs") == "" and o.get("Create") == 0][0]
        cam = [o for o in lv.objects if o.name == "Camera" and o.path == ["AllLevels/MainSetup.zip"]][0]
        lv.insert_object(cam, "RRDummyGroup", list(lv.header(z.hoff)), copy.deepcopy(z.dbl), (0.0, 0.0, 0.0), bytes(16), index=0)

def run(kind):
    path, rel = headless.private_level("C1_HongKong")
    try:
        lv = S.Level(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"))
        variant(lv, kind); lv.dirty.add(lv.objects[0]); lv.save(path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=120)
        try:
            g.advance(10)
            return g.alive()
        finally:
            g.close()
    except Exception as e:
        print(kind, "error:", type(e).__name__, str(e)[:100])
        return False
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

def main():
    res = {k: run(k) for k in ("clip", "early")}
    ok = all(res.values())
    print("C1_4 with inserts: " + ", ".join("%s %s" % (k, "runs" if v else "DIED") for k, v in res.items()) + "; " + ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
