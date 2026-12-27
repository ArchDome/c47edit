"""Data test, no game: nothing the build hides under a level reaches the game's death scene (owner, playtest 044, C2_1: "for some reason 47
isn't in the death cutscene"). The scene (CutScenes/HitmanDying.zip) stands at y -1,000,000 in every level and the engine moves the dead 47
there. A room's box grows with what is in it: with walls sunk 10 km into C2_1's harbour rooms he counted as inside one of them, a room no
camera looks at, and was not drawn.
For every level: no box of a room reaches down to within 1 km of the scene's height, nothing but the scene stands there; and in the
original levels (the clean install, if it is there) nothing stands within 1 km of the depth used now (c47_handmade_split.SUNK).
python tests/test_death_room.py [install folder]     default: C47_GAME, else the worktree's TEST build.   exit 0 = pass.
A build from before 2026-12-26 must FAIL in C1_1, C1_4, C2_1, C2_2, C4_1-C4_3."""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path[:0] = [os.path.join(TOOLS, "re"), TOOLS]
import numpy as np
import c47spk as S, c47mesh as M, testcopy
from c47_handmade_split import SUNK

SCENE_Y = -1000000.0; NEAR = 100000.0
FRESH = os.environ.get("C47_FRESH") or os.path.join(C47, "Hitman Codename 47 GOG FRESH")
GAME = next((a for a in sys.argv[1:] if os.path.isdir(a)), None) or os.environ.get("C47_GAME") or os.path.join(C47, "build", "Hitman Codename 47 TEST")

def boxes(path):
    """[(object, low corner, high corner in the world)] of everything outside the death scene."""
    lv = S.Level(path); W = testcopy.world_positions(lv); out = []
    for o in lv.objects:
        if any("HitmanDying" in p for p in o.path + [o.name]) or o.id not in W: continue
        m = W[o.id]; v = np.zeros((1, 3))
        if M.has_mesh(lv, o):
            r = np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").astype(np.float64)
            if len(r) >= 3: v = r[:len(r) // 3 * 3].reshape(-1, 3)
        q = v @ m[:3, :3] + m[3, :3]; out.append((o, q.min(0), q.max(0)))
    return lv, out

def main():
    ok = True; n = 0
    for p in sorted(glob.glob(os.path.join(GAME, "C?_*", "C?_?.zip"))):
        tag = os.path.basename(p)[:4]; lv, bs = boxes(p); n += 1; rooms = {}; names = {o.name for o in lv.objects if o.classname == "ZROOM"}
        there = [o.name for o, a, b in bs if a[1] < SCENE_Y + NEAR]
        for o, a, b in bs:
            for r in set(o.path) & names:
                c = rooms.setdefault(r, [a.copy(), b.copy()]); c[0] = np.minimum(c[0], a); c[1] = np.maximum(c[1], b)
        deep = {r: c for r, c in rooms.items() if c[0][1] < -NEAR}; bad = sorted(r for r, c in deep.items() if c[0][1] < SCENE_Y + NEAR)
        over = [r for r in bad if deep[r][0][0] <= 4 <= deep[r][1][0] and deep[r][0][2] <= 28 <= deep[r][1][2]]
        good = not there and not bad; ok &= good
        print("%s %s: %d rooms, %d with something sunk under them, lowest %.0f; reach the death scene: %d%s" % ("ok  " if good else "FAIL", tag, len(rooms), len(deep),
              min([c[0][1] for c in rooms.values()], default=0), len(bad), "" if good else " (%d objects there; right over the dead 47: %s)" % (len(there), ", ".join(over) or "none")), flush=True)
    if os.path.isdir(FRESH):
        for p in sorted(glob.glob(os.path.join(FRESH, "C?_*", "C?_?.zip"))):
            near = [o.name for o, a, b in boxes(p)[1] if a[1] < SUNK + NEAR and b[1] > SUNK - NEAR]; ok &= not near
            print("%s original %s: %d objects within 1 km of y %.0f %s" % ("FAIL" if near else "ok  ", os.path.basename(p)[:4], len(near), SUNK, near[:5]), flush=True)
    else: print("     no clean install here: the original levels were not looked at")
    print("PASS" if ok and n else "FAIL"); sys.exit(0 if ok and n else 1)

if __name__ == "__main__": main()
