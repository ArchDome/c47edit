"""Golden pictures: compare a lockstep screenshot with a stored, blessed one (visual regression check).

    import golden
    r = golden.check("post_bloom", "on", img)          # img: PIL image or HxWx3 array (e.g. g.shot(path))
    res["looks like its golden"] = r.ok                  # r.score / r.limit / r.why / r.diff printed by check()

Why: many picture tests judge fixed pixel boxes ("the HUD ink is at (10,10)-(112,54)", "the fog sits in FOG_BOX").
When the camera, FOV, resolution or load timing changes (2026-12-21: plugins loading before the renderer switched the
real widescreen FOV on), those boxes quietly look at something else. A golden check of the same frame says so loudly
("the scene moved: look at the diff picture, fix the boxes, re-bless") and also catches any visible change to the
feature itself that the box numbers miss.

Metric (numpy only - the laptop has no cv2/scipy): the picture is cut into TILE x TILE tiles (scaled with the
height: 16 px at 480 lines). For each tile, per RGB channel:
  - structure: 1 - SSIM (7x7 box windows; C1/C2 as in the SSIM paper) - shapes, edges, text moved or changed;
  - colour: mean |diff| / 255 - a grade, fog or brightness change SSIM shrugs off.
A tile has CHANGED when max(structure, colour * COLOUR_W) > TILE_LIMIT. score = the fraction of the judged tiles
that changed; FAIL when score > LIMIT. Why a fraction and not the worst tile: only the FIRST shot of a lockstep run is
byte-identical run to run; after a shot (frames at dt 0 still advance frame-counted animations: a walker, a sign) a
few tiles differ - up to 0.235 in one tile, 14 of 1200 tiles, on an unchanged build. A real feature change moves
hundreds of tiles (bloom strong 31 %, SSAO 46 %, FXAA 64 % of C1_1 / C1_2). Measured noise and limits: HEADLESS.md
"Golden pictures". For a small element (a HUD panel) pass region=(x0, y0, x1, y1) (fractions): the pictures are
cropped to it (tiles start at its corner), so the fraction is of the panel, not of the screen.

Masks: parts that legitimately vary (a clock, an fps readout, a blinking cursor): rectangles as FRACTIONS of the
picture, (x0, y0, x1, y1) in 0..1, so they survive a resolution change. Tiles more than half masked are skipped.

Where goldens live: tools/test-results/goldens/<COMPUTERNAME>/<test>/<name>.png (+ .json: size, when, git head).
Per machine, because another GPU/driver renders other pixels. Git-ignored game imagery: never commit or upload.
Env C47_GOLDENS=<dir> points elsewhere (e.g. a worktree reusing the main checkout's goldens).
Blessing: ONLY an explicit "--bless" on the test's command line (or env C47_BLESS=1) writes a golden. A missing golden
is a FAIL that says how to bless - never a silent pass. A test under mutate.py (env C47_MUTATE) never blesses.
On a FAIL the diff picture goes to tools/test-results/golden_diff/<test>_<name>.png: golden | now | difference
(x4) with the failing tiles boxed in red.
"""
import datetime, json, os, socket, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
RESULTS = os.path.join(TOOLS, "test-results")
DIFF_DIR = os.path.join(RESULTS, "golden_diff")
TILE_LIMIT = 0.02     # a tile counts as changed above this (1 - SSIM, or colour * COLOUR_W)
LIMIT = 0.04          # fraction of changed tiles; noise <= 1.2 %, one frame later <= 2.75 % (HEADLESS.md)
COLOUR_W = 4.0        # a mean colour shift of 1/4 % of full scale per tile weighs like 1 % structure loss
TILE_AT_480 = 16

def root():
    d = os.environ.get("C47_GOLDENS")
    if d: return d
    machine = os.environ.get("COMPUTERNAME") or socket.gethostname() or "this_pc"
    return os.path.join(RESULTS, "goldens", machine)

def blessing():
    """--bless on the command line or C47_BLESS=1 - never under mutate.py."""
    if os.environ.get("C47_MUTATE"): return False
    return "--bless" in sys.argv or os.environ.get("C47_BLESS") == "1"

def _arr(img):
    if isinstance(img, str): img = Image.open(img)
    if isinstance(img, Image.Image): img = np.asarray(img.convert("RGB"))
    return np.asarray(img, dtype=np.float32)[:, :, :3]

def _box_mean(a, r=3):
    """Mean over (2r+1)^2 windows, edge-padded (cumulative sums: no scipy)."""
    k = 2 * r + 1
    p = np.pad(a.astype(np.float64), ((r + 1, r), (r + 1, r), (0, 0)), mode="edge")   # float64: float32 cumsums
    # lose the variance of flat bright areas (the AO buffer view gave 1 - SSIM = 11)
    c = p.cumsum(0).cumsum(1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def ssim_map(a, b):
    """Per-pixel SSIM per channel (HxWx3), 7x7 box windows, values in 0..255."""
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = _box_mean(a), _box_mean(b)
    va = _box_mean(a * a) - ma * ma; vb = _box_mean(b * b) - mb * mb; cov = _box_mean(a * b) - ma * mb
    return ((2 * ma * mb + c1) * (2 * cov + c2)) / ((ma * ma + mb * mb + c1) * (va + vb + c2))

def mask_array(shape, masks):
    h, w = shape[:2]; m = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in masks or ():
        m[int(round(y0 * h)):int(round(y1 * h)), int(round(x0 * w)):int(round(x1 * w))] = True
    return m

def compare(gold, now, masks=(), tile=None, region=None):
    """-> (fraction of judged tiles changed, tiles) where tiles = [(x0, y0, x1, y1, structure, colour, tile score)]
    for the judged tiles (not masked, inside region if given)."""
    a, b = _arr(gold), _arr(now)
    t = tile or max(8, int(round(TILE_AT_480 * a.shape[0] / 480.0)))
    m = mask_array(a.shape, masks)
    ox = oy = 0
    if region:                         # crop to it: tiles start at its corner, nothing outside it is looked at
        H, W = a.shape[:2]
        x0, y0 = int(round(region[0] * W)), int(round(region[1] * H))
        x1, y1 = int(round(region[2] * W)), int(round(region[3] * H))
        a, b, m, ox, oy = a[y0:y1, x0:x1], b[y0:y1, x0:x1], m[y0:y1, x0:x1], x0, y0
    h, w = a.shape[:2]
    s = 1.0 - ssim_map(a, b)
    d = np.abs(a - b) / 255.0
    tiles = []
    for y0 in range(0, h, t):
        for x0 in range(0, w, t):
            y1, x1 = min(h, y0 + t), min(w, x0 + t)
            if m[y0:y1, x0:x1].mean() > 0.5: continue
            st = float(s[y0:y1, x0:x1].reshape(-1, 3).mean(0).max())
            co = float(d[y0:y1, x0:x1].reshape(-1, 3).mean(0).max())
            tiles.append((x0 + ox, y0 + oy, x1 + ox, y1 + oy, st, co, max(st, co * COLOUR_W)))
    return (sum(tt[6] > TILE_LIMIT for tt in tiles) / len(tiles) if tiles else 1.0), tiles

class Result:
    def __init__(self, ok, score, limit, why, diff=None, golden=None):
        self.ok, self.score, self.limit, self.why, self.diff, self.golden = ok, score, limit, why, diff, golden
    def __bool__(self): return self.ok
    def __repr__(self): return "golden %s: %s (%s)" % ("ok" if self.ok else "FAIL", self.why, self.golden)

def _head():
    try: return subprocess.run(["git", "-C", TOOLS, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                               timeout=10).stdout.strip()
    except Exception: return ""

def write_diff(test, name, gold, now, tiles, limit):
    a, b = _arr(gold).astype(np.uint8), _arr(now).astype(np.uint8)
    d = np.clip(np.abs(a.astype(np.int16) - b.astype(np.int16)) * 4, 0, 255).astype(np.uint8)
    h, w = a.shape[:2]
    out = Image.new("RGB", (w * 3, h))
    for i, x in enumerate((a, b, d)): out.paste(Image.fromarray(x), (i * w, 0))
    dr = ImageDraw.Draw(out)
    for x0, y0, x1, y1, st, co, sc in tiles:
        if sc > TILE_LIMIT:
            for k in (1, 2): dr.rectangle((k * w + x0, y0, k * w + x1 - 1, y1 - 1), outline=(255, 0, 0))
    os.makedirs(DIFF_DIR, exist_ok=True)
    p = os.path.join(DIFF_DIR, "%s_%s.png" % (test, name)); out.save(p); return p

def check(test, name, img, masks=(), limit=None, tile=None, region=None, quiet=False):
    """Compare img with golden <test>/<name>; bless it instead when blessing(). Prints one line; returns a Result."""
    limit = LIMIT if limit is None else limit
    now = _arr(img)
    gp = os.path.join(root(), test, name + ".png")
    say = (lambda s: None) if quiet else (lambda s: print("golden %s/%s: %s" % (test, name, s), flush=True))
    if blessing():
        os.makedirs(os.path.dirname(gp), exist_ok=True)
        Image.fromarray(now.astype(np.uint8)).save(gp)
        json.dump({"size": [now.shape[1], now.shape[0]], "blessed": datetime.datetime.now().isoformat(timespec="seconds"),
                   "head": _head(), "masks": [list(m) for m in masks], "region": region, "limit": limit},
                  open(gp[:-4] + ".json", "w"), indent=1)
        say("BLESSED -> %s (the run still counts as a FAIL: run again without --bless)" % gp)
        return Result(False, 0.0, limit, "blessed now - re-run without --bless", golden=gp)
    if not os.path.exists(gp):
        why = "NO GOLDEN at %s - look at the picture, then run the test once with --bless" % gp
        say("FAIL " + why); return Result(False, 1.0, limit, why, golden=gp)
    gold = _arr(gp)
    if gold.shape != now.shape:
        why = "size changed: golden %dx%d, now %dx%d (resolution/widescreen change?) - check, then re-bless" % (
            gold.shape[1], gold.shape[0], now.shape[1], now.shape[0])
        say("FAIL " + why); return Result(False, 1.0, limit, why, golden=gp)
    score, tiles = compare(gold, now, masks, tile, region)
    bad = [t for t in tiles if t[6] > TILE_LIMIT]
    w = max(tiles, key=lambda t: t[6]) if tiles else (0, 0, 0, 0, 0.0, 0.0, 0.0)
    if score <= limit:
        say("ok   %d of %d tiles changed = %.1f %% (limit %.1f %%; worst tile %.3f)" % (len(bad), len(tiles), 100 * score,
                                                                                    100 * limit, w[6]))
        return Result(True, score, limit, "%.1f %% changed <= %.1f %%" % (100 * score, 100 * limit), golden=gp)
    dp = write_diff(test, name, gold, now, tiles, limit)
    why = ("%d of %d tiles changed = %.1f %% > limit %.1f %% (worst at x %d-%d y %d-%d: structure %.3f colour %.3f) "
           "- diff picture %s; if the change is intended, re-bless" % (len(bad), len(tiles), 100 * score, 100 * limit,
                                                                       w[0], w[2], w[1], w[3], w[4], w[5], dp))
    say("FAIL " + why)
    return Result(False, score, limit, why, diff=dp, golden=gp)

if __name__ == "__main__":
    # python golden.py A.png B.png [limit]: compare two pictures, print the score (no golden folder involved)
    if len(sys.argv) < 3: sys.exit("usage: golden.py A.png B.png [limit]")
    sc, ts = compare(sys.argv[1], sys.argv[2])
    lim = float(sys.argv[3]) if len(sys.argv) > 3 else LIMIT
    print("%.2f %% of %d tiles changed (limit %.1f %%); worst tile %.4f" % (100 * sc, len(ts), 100 * lim,
                                                                          max(t[6] for t in ts)))
