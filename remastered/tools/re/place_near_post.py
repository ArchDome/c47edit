"""Test-only: put 47 next to a character's guard post in the TEST install's copy of a level.

python re/place_near_post.py C1_HongKong/C1_1.zip CHARACTER [--dist 180] [--dx 1 --dz 0] [--list]
  --list     print characters that have a GuardPoint (name, script, post position)
  --src      read this level file instead of build/release/<level>
  --dist     distance from the post in game units (100 = 1 m), along (--dx, --dz)
Copies build/release/<level> into the TEST install first. Restore it from build/release afterwards.
"""
import os, sys, shutil, argparse, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import c47spk as S, testcopy

def posts(lv, W):
    out = []
    for o in lv.objects:
        if o.path[:1] != ["Characters"] or o.classname != "ZTRACKLNKOBJ": continue
        for e in o.dbl.entries:
            if e[0] == S.T_SCRIPT and len(e[2].entries) > 2:
                sd = e[2]; names = [d.split("=")[0].split()[-1] for d in sd.entries[1][2].split(";") if d.strip()]
                if "GuardPoint" in names and names.index("GuardPoint") + 2 < len(sd.entries):
                    g = lv.byid.get(sd.entries[names.index("GuardPoint") + 2][2])
                    if g:
                        out.append((o.path[-1], str(sd.entries[0][2]).replace(chr(92), "/").split("/")[-1], W[g.id][3, :3]))
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("level"); ap.add_argument("character", nargs="?")
    ap.add_argument("--dist", type=float, default=180.0); ap.add_argument("--dx", type=float, default=1.0)
    ap.add_argument("--dz", type=float, default=0.0); ap.add_argument("--list", action="store_true"); ap.add_argument("--out")
    ap.add_argument("--src")     # read this level instead of build/release/<level> (test_free_speech STOCK: the clean install's)
    a = ap.parse_args()
    src = a.src or os.path.join(C47, "build", "release", a.level); dst = a.out or os.path.join(C47, "build", "Hitman Codename 47 TEST", a.level)
    lv = S.Level(src); W = testcopy.world_positions(lv); P = posts(lv, W)
    if a.list or not a.character:
        for n, sc, p in P: print("%-50s %-32s %s" % (n, sc, np.round(p)))
        return
    hit = [p for n, sc, p in P if n == a.character]
    if not hit: sys.exit("no post for " + a.character)
    d = np.array([a.dx, 0.0, a.dz]); d = d / (np.linalg.norm(d) or 1.0)
    pos = hit[0] + d * a.dist + np.array([0, 20.0, 0])
    shutil.copy2(src, dst); testcopy.place_hero(dst, pos)
    print("post", np.round(hit[0]), "47 at", np.round(pos))

if __name__ == "__main__":
    main()
