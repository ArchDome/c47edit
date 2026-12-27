"""Headless frame test: the built levels keep their textures (sky, distant backdrop, characters) compared with the clean GOG level.

python tools/tests/test_world_textures.py            # C3_1 of the TEST install vs the clean C3_1: PASS
python tools/tests/test_world_textures.py --stock    # C3_1 smoothed with the playtest 015 face-count rule: expected FAIL

Why (playtest 015, owner: "the world seems to have disappeared, certain characters look completely white or black"): smooth_head left the
level's face count (scene header word 1) short, and the engine drew the objects at the end of the list untextured: in the C3_1 street the
sky, the city backdrop across the river and the harbour wall became flat grey / brown blocks. Static twin: test_level_face_count.py.
Both variants: lockstep 1280x720, `god 1` + `invisible 1`, the start of C3_1 after the limo cutscene (47 in the street, the river behind).
Checks (built vs clean):
  - flat 8x8 blocks (std < 1.5) in the sky / backdrop area: at most 8 points more than the clean level (clean 17 %, broken 49 %);
  - flat 16x16 blocks (std < 1.5) over the whole frame: at most 5 points more than the clean level (clean 5 %, broken 16 %);
  - 47 (box round him): mean luminance 20..235 and under 30 % pure black (< 4) or pure white (> 250) pixels.
Pictures: tools/test-results/world_textures/.
"""
import os, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import c47spk as S

RUN_ALONE = False
OUT = os.path.join(TOOLS, "test-results", "world_textures")
FRESH = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH")
REL = os.path.join("C3_BudapestHotel", "C3_1.zip")
STOCK = "--stock" in sys.argv   # C3_1 smoothed with the playtest 015 face-count rule: expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
BACKDROP = (0.45, 0.08, 1.0, 0.45)       # x0, y0, x1, y1 (fractions): sky + the city across the river, right of the street lamps
HERO = (0.36, 0.62, 0.64, 1.0)           # 47 seen from behind, bottom centre

def lum(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]

def crop(a, box):
    h, w = a.shape
    return a[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)]

def block_std(a, n):
    h, w = (a.shape[0] // n) * n, (a.shape[1] // n) * n
    return a[:h, :w].reshape(h // n, n, w // n, n).std(axis=(1, 3))

def shoot(name, lv):
    path, rel = headless.private_level("C3_BudapestHotel")
    try:
        lv.dirty.add(lv.objects[0]); lv.save(path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=240, res="1280x720")
        try:
            g.step(30); g.advance(14)
            p = os.path.join(OUT, name + ".png"); g.shot(p)
            alive = g.alive()
        finally:
            g.close()
        return p, alive
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

def measure(p):
    a = lum(p)
    hero = crop(a, HERO)
    return dict(backdrop_flat=float((block_std(crop(a, BACKDROP), 8) < 1.5).mean()), flat=float((block_std(a, 16) < 1.5).mean()),
                hero_mean=float(hero.mean()), hero_extreme=float(((hero < 4) | (hero > 250)).mean()))

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True)
    if stock:
        import test_level_face_count as F
        built = F.stock_level()[0][1]
    else:
        built = S.Level(os.path.join(headless.GAME, REL))
    pc, ac = shoot("clean", S.Level(os.path.join(FRESH, REL)))
    pb, ab = shoot("stock_old_count" if stock else "built", built)
    c, b = measure(pc), measure(pb)
    print("clean: %s\nbuilt: %s" % ({k: round(v, 3) for k, v in c.items()}, {k: round(v, 3) for k, v in b.items()}))
    checks = [("alive", ac and ab),
              ("backdrop flat blocks %.1f %% vs clean %.1f %% (<= +8)" % (100 * b["backdrop_flat"], 100 * c["backdrop_flat"]), b["backdrop_flat"] <= c["backdrop_flat"] + 0.08),
              ("flat blocks %.1f %% vs clean %.1f %% (<= +5)" % (100 * b["flat"], 100 * c["flat"]), b["flat"] <= c["flat"] + 0.05),
              ("47 mean luminance %.0f (20..235)" % b["hero_mean"], 20 <= b["hero_mean"] <= 235),
              ("47 pure black / white %.0f %% (< 30)" % (100 * b["hero_extreme"]), b["hero_extreme"] < 0.30)]
    for t, ok in checks: print("  %-50s %s" % (t, "ok" if ok else "BAD"))
    ok = all(o for t, o in checks)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
