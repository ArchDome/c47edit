"""Static test (no game run) for the smooth_head feature (tools/c47_smooth_head.py), subdivision levels 1 and 2: on every level pack of the clean
install that holds 47's bald-head mesh the head gets extra vertices and faces, the skin still satisfies the engine's own range rules (port of
0x0fdb41e0), every old render vertex is where it was after the joint-blend stages, the new vertices equal their blends, the rim has no cracks,
the point count stays under the 4096 deform buffer (level 2 keeps 64 spare), the written pack re-reads (HEAD blocks round-trip) and a second
run does nothing. `--stock` = apply nothing (expected FAIL). `--levels N` runs one level only.
Headless screenshots (4 sides, stock vs smoothed) are queued: tasks/notes/model-fidelity-tool.md, "Tests to run".
"""
import os, shutil, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, TOOLS)
import c47spk as S, c47skin as K, c47_smooth_head as H

STOCK = "--stock" in sys.argv          # module switch for tests/mutate.py (const STOCK True = apply nothing)
MUTATE = [("const", "STOCK", True)]

def run(levels, stock, limbs=False):
    out_dir = os.path.join(TOOLS, "test-results"); os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="c47_head_", dir=out_dir)     # was the C: temp folder, never removed (lesson 20)
    try: return _run(tmp, levels, stock, limbs)
    finally: shutil.rmtree(tmp, ignore_errors=True)

def _run(tmp, levels, stock, limbs):
    nlev = nmesh = nnew = 0; bad = []; worst_pts = 0
    for z in K.levels(K.FRESH):
        if "Cutscenes" in z or "_Laptop" in z or "_Pre" in z: continue
        if not any(n.lower() == "pack.spk" for n in zipfile.ZipFile(z).namelist()): continue
        old = S.Level(z); lv = S.Level(z)
        if not any(H.head_info(K.Skin.parse(c)) for off, (c, r, o) in K.skins(lv).items()): continue
        nlev += 1
        try:
            res = [] if stock else H.apply(lv, verify_too=True, old=old, levels=levels, limbs=limbs)
        except Exception as e:
            bad.append("%s: %s" % (os.path.basename(z), e)); continue
        nmesh += len(res); nnew += sum(st["new_vertices"] for n, st in res)
        for n, st in res:
            worst_pts = max(worst_pts, st["points"][1])
            if st["points"][1] > H.HEAD_POINT_CAP or st["new_vertices"] < 100: bad.append("%s %s: %s" % (os.path.basename(z), n, st))
            if levels == 2 and (st.get("levels") != 2 or st["points"][1] > H.HEAD_POINT_CAP - H.SAFETY + 0): bad.append("%s %s: level 2 not reached / over budget %s" % (os.path.basename(z), n, st["points"]))
        if res:
            out = os.path.join(tmp, os.path.basename(z)); lv.dirty.add(lv.objects[0]); lv.save(out)
            ok, nb, errs = K.roundtrip(S.Level(out))
            if not ok: bad.append("%s: written pack HEAD round trip %s" % (os.path.basename(z), errs[:2]))
            again = H.apply(S.Level(out), levels=levels, limbs=limbs)
            if again: bad.append("%s: second run changed %d meshes" % (os.path.basename(z), len(again)))
    print("level %d%s: %d levels with 47's head, %d meshes smoothed, %d new vertices, max points %d, %d problems" % (levels, " + limbs" if limbs else "", nlev, nmesh, nnew, worst_pts, len(bad)))
    for b in bad[:10]: print("  " + b)
    return nlev >= 10 and nmesh >= nlev and not bad

def main():
    stock = STOCK
    lv = [int(sys.argv[sys.argv.index("--levels") + 1])] if "--levels" in sys.argv else [1, 2]
    ok = all([run(l, stock, lb) for lb in (False, True) for l in lv])
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
