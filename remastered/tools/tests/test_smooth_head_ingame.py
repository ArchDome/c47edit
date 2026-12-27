"""Headless test: with smooth_head (c47_smooth_head.py) 47's head is still THERE in game, from every side.

python tools/tests/test_smooth_head_ingame.py            # control, level 1, level 2: PASS if every smoothed picture keeps >= 85 % of the
                                                          # control's skin pixels around 47
python tools/tests/test_smooth_head_ingame.py --stock    # level 1 built WITHOUT the restore groups (the first, broken build): expected FAIL

Why: the engine's joint-blend stage (HPVD, HitmanDlc 0xfdb4a1f) scales every SOURCE point in place (helper 0xfe776c0). The first smooth_head
build used 47's live head points as sources, so every frame they were multiplied by the butterfly weights and the skull vanished (only a neck
stub above the collar; test_feature_load only checked "alive, not black"). The static test (test_smooth_head.py) now models that stage too.
For each variant it builds a PRIVATE copy of an UNSMOOTHED C1_1 (the install's own; when the build already smooths the head, the
clean GOG level: see source(); the build/ install is only read), loads it lockstep with `god 1`, and takes 5 pictures:
the start view (47's back), then four after turning the camera about 90 degrees each (sides, front: his face, which also drives the head's
pose keys; NOTE: in lockstep the turns do not move the camera, so these 5 are all his back), plus the C3_1 limo start shot at
1280x720 (<variant>_face.png: his face in profile). Skin pixels = warm, not brick-red, in the box around his head. Pictures: tools/test-results/smooth_head_ingame/.
"""
import os, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import c47spk as S
import c47_smooth_head as SH

RUN_ALONE = False
STOCK = "--stock" in sys.argv            # module switch for tests/mutate.py: level 1 without the restore groups (the first, broken build)
MUTATE = [("const", "STOCK", True)]
OUT =os.path.join(TOOLS, "test-results", "smooth_head_ingame")
BOX = (0.35, 0.45, 0.65, 0.85)          # x0, y0, x1, y1 as fractions of the picture: 47's head in the third-person view (C1_1 start, 640x480)
MIN_RATIO = 0.85                         # the broken build scored 0.65-0.73 in every picture, a working one ~1.0

def skin(path, box=None):
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    bx = box or BOX
    a = a[int(bx[1] * h):int(bx[3] * h), int(bx[0] * w):int(bx[2] * w)]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (r > 90) & (g > 0.45 * r) & (g < 0.92 * r) & (b < g) & (r - b > 35)     # skin: warm; brick red has g < 0.45 r
    return int(m.sum())

FRESH = os.path.join(headless.C47, "Hitman Codename 47 GOG FRESH")
_SRC = {}

def source(rel):
    """The UNSMOOTHED level every variant starts from: the test install's own level, or, when the build already smooths 47's head
    (features.ini smooth_head = yes: apply() finds nothing to edit), the clean GOG level the build started from."""
    if rel not in _SRC:
        own = os.path.join(headless.GAME, rel)
        _SRC[rel] = own if SH.apply(S.Level(own), log=lambda *a: None) else os.path.join(FRESH, rel)
        print("source of %s: %s" % (rel, _SRC[rel]))
    return _SRC[rel]

def run(name, edit):
    path, rel = headless.private_level("C1_HongKong")
    shots = []
    try:
        lv = S.Level(source(os.path.join("C1_HongKong", "C1_1.zip")))
        n = edit(lv)
        lv.dirty.add(lv.objects[0]); lv.save(path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=180)
        try:
            g.advance(5)
            for i in range(5):
                p = os.path.join(OUT, "%s_%d.png" % (name, i)); g.shot(p); shots.append(p)
                if i < 4: g.turn(180); g.advance(1.0)
            alive = g.alive()
        finally:
            g.close()
        return dict(edited=n, alive=alive, skin=[skin(p) for p in shots])
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

FACE_BOX = (860 / 1280, 200 / 720, 1110 / 1280, 520 / 720)     # 47's face in the C3_1 limo start shot (profile, the face pose keys at work)

def run_face(name, edit):
    """The C3_1 limo start shot at 1280x720 (same timing as tools/c47_faceting_probe.py): 47's face from the side. Returns the skin count."""
    path, rel = headless.private_level("C3_BudapestHotel")
    try:
        lv = S.Level(source(os.path.join("C3_BudapestHotel", "C3_1.zip")))
        edit(lv); lv.dirty.add(lv.objects[0]); lv.save(path)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=240, res="1280x720")
        try:
            g.step(30); g.advance(1.4)
            a = g.sysinterface() + 0xa75; old = g.p.read(a, 4); g.p.write(a, bytes(4)); g.step(2)     # HUD off, as the probe does
            p = os.path.join(OUT, "%s_face.png" % name)
            try: g.shot(p)
            finally: g.p.write(a, old)
        finally:
            g.close()
        return skin(p, FACE_BOX)
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True)
    variants = [("control", lambda lv: 0)]
    if stock: variants.append(("level1_norestore", lambda lv: len(SH.apply(lv, levels=1, restore=False))))
    else: variants += [("level1", lambda lv: len(SH.apply(lv, levels=1))), ("level2", lambda lv: len(SH.apply(lv, levels=2)))]
    res = {n: run(n, e) for n, e in variants}
    for n, e in variants: res[n]["skin"].append(run_face(n, e))
    base = res["control"]["skin"]
    print("control skin pixels per picture:", base)
    ok = res["control"]["alive"]
    for n, r in res.items():
        if n == "control": continue
        ratios = [(s / b if b else 1.0) for s, b in zip(r["skin"], base)]
        if not r["edited"]: print("WARNING: %s smoothed nothing (no head record?): the comparison is control vs control" % n)
        good = r["alive"] and all(x >= MIN_RATIO for x, b in zip(ratios, base) if b >= 150)
        print("%-18s edited %d alive %s skin %s ratio %s %s" % (n, r["edited"], r["alive"], r["skin"], " ".join("%.2f" % x for x in ratios), "ok" if good else "HEAD MISSING"))
        ok &= good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
