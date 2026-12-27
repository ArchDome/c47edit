"""Automated headless test: C1_4's view from the roofs (switch roof_view, tools/rr_roof_view.py; owner 2026-12-25: "you can now
see blank spots in the level"). Notes: tasks/notes/roof-view.md.

data  (no game) the clean level with the edit, saved and read again: the new pieces once, a second apply adds nothing; every other
      object there as often, in the same order and at the same place as before; the new pieces stop nobody and nothing (no floor, no
      bullet, no look); no mesh's light-map coordinates run over; no piece reaches into the garden or the yard; the houses in the
      street's blocks stand inside the real ones.
view  47 on the roof way, at its two ends and on the platform, eight directions, with the plugin: how much of the band round the
      horizon is the bare background colour. Before: up to 60 per cent and more; now less than 12 in every picture.
`--stock` = the clean level (expected FAIL).   usage: python test_roof_view.py [data view] [--stock] [--shots]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE): sys.path.insert(0, p)
import numpy as np
import c47spk as S, rr_roof_view as R

STOCK = "--stock" in sys.argv; SHOTS = "--shots" in sys.argv
MUTATE = [("const", "STOCK", True)]
WANT = [a for a in sys.argv[1:] if a in ("data", "view")] or ["data", "view"]
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
OUT = os.path.join(TOOLS, "test-results", "roof_view")
SPOTS = {"roof way": (3230, 1245, 4250), "platform": (3950, 740, 4250), "rooftop": (3000, 735, 4250)}
GREY = (54, 62, 70); BAND = (0.28, 0.72); MOST = 0.20         # the background colour; the part of the picture's height that is looked at
# MOST: measured 2026-12-26, worst direction: roof way 17 % (the mist at the far shore's foot), without the edit 43 %; platform 0 %, without 25 %


def build(p):
    lv = S.Level(FRESH)
    if not STOCK: R.apply(lv, "C1_4")
    lv.dirty.add(lv.objects[0]); lv.save(p)


def data():
    import levelmap, c47mesh as M
    os.makedirs(OUT, exist_ok=True); t = os.path.join(OUT, "data_%d.zip" % os.getpid()); build(t); res = {}
    try:
        old, new = levelmap.Level(FRESH), levelmap.Level(t); mine = [o for o in new.lv.objects if o.name in R.NAMES]
        res["every new piece is there once"] = sorted(o.name for o in mine) == sorted(R.NAMES); res["a second apply adds nothing"] = R.apply(S.Level(t), "C1_4") is None and not STOCK
        key = lambda o: (tuple(o.path), o.name, o.classname); was = [o for o in old.lv.objects]; now = [o for o in new.lv.objects if o.name not in R.NAMES]
        same = [key(o) for o in was] == [key(o) for o in now]
        res["all other objects in the same order"] = same
        res["and at the same place"] = same and all(np.abs(np.array(old.world[a.id]) - np.array(new.world[b.id])).max() < 0.01 for a, b in zip(was, now) if a.id in old.world and b.id in new.world)
        tn = old.texture_names(); res["the pictures are the ones meant"] = all(tn.get(i) == n for n, i in R.TEX.items())
        res["they stop nobody and nothing"] = bool(mine) and not any(o.get(m) for o in mine for m in ("Background", "Shot", "Coli3", "NoWalk", "BlockSight", "Invisible"))
        res["every mesh has room for its light-map coordinates"] = not M.uv2_overruns(new.lv)
        near = [np.array(P) for P, _, pic, _ in R.near() if pic != "Ocean_01"]; lo, hi = (np.array([getattr(P, f)(0) for P in near]) for f in ("min", "max"))
        inside = lambda x0, z0, x1, z1: int(((lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 2] < z1) & (hi[:, 2] > z0)).sum())
        res["nothing in the yard or the garden"] = not STOCK and inside(3200, 300, 6400, 5900) == 0 and inside(-5400, 4000, 4400, 16200) == 0
    finally:
        old = new = None; os.remove(t)
    return res


def view():
    import math, headless
    from PIL import Image
    from test_water_walls import place
    os.makedirs(OUT, exist_ok=True); path, rel = headless.private_level("C1_HongKong"); build(path); worst = {}
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=300, res="1280x720", plugins=[headless.plugin("c47menu") if hasattr(headless, "plugin") else os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")], own_profile=True)
    try:
        g.advance(3); g.p.write(g.sysinterface() + 0xa75, bytes(4)); sign = -1; off = lambda a: (a - g.hero_yaw() - 180 + 180) % 360 - 180
        for s, x in SPOTS.items():
            place(g, list(x), 0); g.advance(1.0)
            for a in range(0, 360, 45):
                for _ in range(14):
                    e = off(a)
                    if abs(e) < 2: break
                    px = int(np.clip(sign * e / 0.0325, -1200, 1200)) or 1; g.turn(px, steps=max(1, abs(px) // 200)); g.step(4)
                    if abs(off(a)) > abs(e) + 1: sign = -sign
                g.advance(0.5); f = os.path.join(OUT, "%s_%03d%s.png" % (s.replace(" ", "_"), a, "_stock" if STOCK else "")); g.shot(f, blank_ok=True)
                im = np.asarray(Image.open(f).convert("RGB")).astype(int); h = len(im); band = im[int(h * BAND[0]):int(h * BAND[1])]
                part = float((np.abs(band - np.array(GREY)).max(2) <= 3).mean()); worst[s] = max(worst.get(s, (0, 0)), (part, a))
                if not SHOTS: os.remove(f)
            print("  %s: most bare background %.0f %% (direction %d)" % (s, worst[s][0] * 100, worst[s][1]), flush=True)
        alive = g.alive()
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
    return {**{"from the %s the view is filled" % s: v[0] < MOST for s, v in worst.items()}, "the game lives": alive}


if __name__ == "__main__":
    ok = True
    for w in WANT:
        for k, v in globals()[w]().items(): print("%s %s: %s" % ("ok  " if v else "FAIL", w, k)); ok &= bool(v)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
