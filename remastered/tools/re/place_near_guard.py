import sys, zipfile, numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import testcopy, rr_trespass, c47spk as S
def run(guard, box, offset=150.0, rebuild=True, dst=None):
    """47 `offset` cm from the guard's post towards the NoGo box. dst: write there (a copy of the TEST install's
    built C1_4) instead of patching the TEST install itself."""
    _b = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "..", "..", "build")
    src = _b + "/release/C1_HongKong/C1_4.zip"; z = _b + "/Hitman Codename 47 TEST/C1_HongKong/C1_4.zip"
    if dst:
        import shutil; shutil.copy2(z, dst); z = dst; rebuild = False
    if rebuild:
        out, drop = rr_trespass.patch(zipfile.ZipFile(src).read); testcopy.make(src, z, drop=drop, scripts=out)
    lv = S.Level(z); W = testcopy.world_positions(lv)
    g = [o for o in lv.objects if o.path == ["Characters", guard] and o.classname == "ZTRACKLNKOBJ"][0]
    for e in g.dbl.entries:
        if e[0] == S.T_SCRIPT and len(e[2].entries) > 2:
            sd = e[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
            prm = {n: sd.entries[i + 2][2] for i, n in enumerate(names) if i + 2 < len(sd.entries)}
    gp = W[lv.byid[prm["GuardPoint"]].id][3, :3]; bc = W[lv.find(box).id][3, :3]
    d = bc - gp; d[1] = 0; n = np.linalg.norm(d); d = d / n if n > 1 else np.array([1.0, 0, 0])
    pos = gp + d * offset + np.array([0, 20.0, 0]); testcopy.place_hero(z, pos)
    return gp, pos
if __name__ == "__main__":
    gp, pos = run(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 150.0)
    print("guard post", np.round(gp), "47 at", np.round(pos))
