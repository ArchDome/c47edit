"""Q35: the game's M60 is the shop's hi-res M60 (35 pieces put together as the shop shows them, one mesh; feature
m60_hires, tools/rr_m60_model.py). Static checks (~10 s) + the game (unless --no-game).

  - the built level's Items/RifleM60/M60 has the shop model's vertex count (the 35 pieces, not the stock 57)
  - lined up: a single similarity fit (rotation + scale + shift) maps the shop scene's pieces - each through its own
    and its groups' placement, as the laptop draws them - onto the built mesh with every piece within 0.01 units
    (a piece with a gap or an offset leaves its own residual), the fit turning less than 0.5 deg and scaling 0.99-1.01
  - frame: the muzzle (front end centre) within 0.2 units of the stock M60's, the length within 1 % of the stock's,
    so hands, muzzle flash and cartridge boxes still line up
  - stats and hold pose: rr_m60_model on the clean C1_1 changes nothing but that mesh - the RifleM60 item group's
    properties (stats, animations, hold) and every child's position / matrix are byte-identical before and after
  - picture: test-results/m60_model/side_by_side.png - top row the shop's model (its pieces as the shop places them),
    bottom row the level's M60, side and top views, same camera; the two rows must match (golden.compare score
    <= 4 % of tiles) and the picture must match its golden (golden.check m60_model/side_by_side; --bless once)
  - in the game: the level loads, 47 takes the M60 (giveall + item menu) and fires it; the first-person shot goes
    next to the shop render in test-results/m60_model/in_hand_vs_shop.png (for eyes)

usage: test_m60_model.py [--level BUILT_C1_1.zip] [--no-game] [--stock] [--bless]
  default level build/release/C1_HongKong/C1_1.zip; --stock = the clean install's (old model): expected FAIL.
Skipped (not failed) when m60_hires is off in mod/features.ini and no --level is given.
"""
import os, sys, configparser, tempfile, shutil
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S, c47mesh as M, c47lvl as L
import rr_m60_model as R

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]       # tests/mutate.py: the old (stock) M60 must turn this red
RUN_ALONE = True                          # the game part takes the M60 from the item menu (timing, as test_glb_import)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
LEVEL = os.path.join(FRESH if STOCK else os.path.join(C47, "build", "release"), "C1_HongKong", "C1_1.zip")
forced = "--level" in sys.argv
if forced: LEVEL = sys.argv[sys.argv.index("--level") + 1]
cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def feature(key):
    sec = next((s for s in cp.sections() if cp.has_option(s, key)), None)
    return True if sec is None else cp.getboolean(sec, key)      # build_mod: a missing switch is on
if not forced and not STOCK and not feature("m60_hires"):
    print("skip (m60_hires off)"); sys.exit(0)
OUT = os.path.join(TOOLS, "test-results", "m60_model"); os.makedirs(OUT, exist_ok=True)
tempfile.tempdir = os.path.join(C47, "build", "tmp"); os.makedirs(tempfile.tempdir, exist_ok=True)

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def verts(lv, o): return np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").reshape(-1, 3).astype(np.float64)

# ---- the shop's model (pieces in M60_Main_group's frame, as the laptop scene places them) and the level's M60
parts = R.shop_parts(S.Level(R.laptop_zip(FRESH)))
check("the shop has the 35 M60_Hires pieces", len(parts) == R.N_PARTS, "(%d)" % len(parts))
A = np.vstack([v for _, _, v in parts])
lv = S.Level(LEVEL)
mo = R._find(lv, R.TARGET)
rot, pos = R.placement(lv, mo)
B = verts(lv, mo) @ rot + pos                                       # the level's M60 in its item group's frame
fl = S.Level(os.path.join(FRESH, "C1_HongKong", "C1_1.zip")); so = R._find(fl, R.TARGET)
r0, p0 = R.placement(fl, so); STOCK_V = verts(fl, so) @ r0 + p0
check("the level's M60 has the shop model's vertex count", len(B) == len(A), "(%d verts, shop %d, stock %d)" %
      (len(B), len(A), len(STOCK_V)))

# ---- lined up: one similarity fit, every piece's residual (Umeyama)
if len(B) == len(A):
    ma, mb = A.mean(0), B.mean(0); a, b = A - ma, B - mb
    U, sv, Vt = np.linalg.svd(a.T @ b / len(A))
    d = np.eye(3); d[2, 2] = np.sign(np.linalg.det(U @ Vt))
    Rf = U @ d @ Vt; s = float((sv * np.diag(d)).sum() / (a ** 2).sum() * len(A))
    fitted = s * a @ Rf + mb
    ang = np.degrees(np.arccos(np.clip((np.trace(Rf) - 1) / 2, -1, 1)))
    k, worst = 0, ("", 0.0)
    for name, _, v in parts:
        e = float(np.abs(fitted[k:k + len(v)] - B[k:k + len(v)]).max()); k += len(v)
        if e > worst[1]: worst = (name, e)
    check("every shop piece lands where the shop puts it (no gaps / offsets)", worst[1] <= 0.01,
          "(worst piece %s off by %.4f)" % worst)
    check("the fit only shifts and scales the shop model", ang < 0.5 and 0.99 <= s <= 1.01, "(turn %.3f deg, scale %.4f)" % (ang, s))
else:
    check("every shop piece lands where the shop puts it (no gaps / offsets)", False, "(vertex counts differ)")

# ---- frame: muzzle and length as the stock M60's
def front(V):                                                       # front end: x of the tip, y / z centre of the
    e = V[V[:, 0] < V[:, 0].min() + 0.1]                            # tip face (the hi-res ring is 1 unit deep)
    return np.array([V[:, 0].min(), (e[:, 1].min() + e[:, 1].max()) / 2, (e[:, 2].min() + e[:, 2].max()) / 2])
tip, stip = front(B), front(STOCK_V)
check("muzzle where the stock M60's is", np.abs(tip - stip).max() <= 0.2, "(%s vs stock %s)" % (np.round(tip, 2), np.round(stip, 2)))
ln, sln = np.ptp(B[:, 0]), np.ptp(STOCK_V[:, 0])
check("length as the stock M60's", abs(ln / sln - 1) <= 0.01, "(%.2f vs %.2f)" % (ln, sln))

# ---- stats and hold pose: the step changes nothing but the M60 mesh (rr_m60_model on the clean C1_1)
def flat(entries):                                                   # nested DBL blocks by value, not identity
    return [[flat(x.entries) if isinstance(x, S.DBL) else x for x in e] for e in entries]
def snapshot(z):
    l = S.Level(z); g = [o for o in l.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == "RifleM60"][0]
    kids = sorted(("/".join(o.path[o.path.index("RifleM60"):] + [o.name]), tuple(np.round(L.get_pos(l, o), 5)),
                   tuple(np.round(np.array(L.get_rot(l, o)).ravel(), 5)), l.header(o.hoff)[5])
                  for o in l.objects if "RifleM60" in o.path)
    return flat(g.dbl.entries), kids, sum(1 for o in l.objects if "RifleM60" in o.path or o.name == "RifleM60")
tmpd = tempfile.mkdtemp(prefix="c47_m60test_")
try:
    out = os.path.join(tmpd, "C1_1.zip")
    note = R.apply_zip(os.path.join(FRESH, "C1_HongKong", "C1_1.zip"), out, FRESH)
    before, after = snapshot(os.path.join(FRESH, "C1_HongKong", "C1_1.zip")), snapshot(out)
    check("RifleM60's properties (stats, animations, hold) unchanged by the step", before[0] == after[0], "(%s)" % note)
    check("RifleM60's children: same objects, positions and matrices", before[1:] == after[1:], "(%d objects)" % before[2])
finally:
    shutil.rmtree(tmpd, ignore_errors=True)

# ---- picture: shop model (fitted into the item frame) over the level's M60, side and top views
def render(V, tris, w, h, view):
    """Orthographic z-buffer render, grey Lambert (two-sided). view 'side': x right, y up; 'top': x right, z down."""
    X0, X1 = -12.0, 116.0
    if view == "side": P = np.stack([V[:, 0], -V[:, 1], V[:, 2]], 1); Y0, Y1 = -16.0, 28.0
    else: P = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); Y0, Y1 = -20.0, 20.0
    sc = min(w / (X1 - X0), h / (Y1 - Y0))
    sx = (P[:, 0] - X0) * sc; sy = (P[:, 1] - Y0) * sc
    img = np.zeros((h, w), np.float32); zb = np.full((h, w), np.inf, np.float32)
    L_ = np.array([0.4, -0.5, -0.77]); L_ /= np.linalg.norm(L_)
    for t in tris:
        q = P[list(t)]; n = np.cross(q[1] - q[0], q[2] - q[0]); nn = np.linalg.norm(n)
        if nn == 0: continue
        shade = 50 + 190 * abs(float(n @ L_) / nn)
        xs, ys = sx[list(t)], sy[list(t)]
        x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), w - 1)
        y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), h - 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        l2 = 1 - l0 - l1
        inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        z = l0 * q[0, 2] + l1 * q[1, 2] + l2 * q[2, 2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]; hit = inside & (z < sub)
        sub[hit] = z[hit]; img[y0:y1 + 1, x0:x1 + 1][hit] = shade
    return np.repeat(img[:, :, None], 3, 2).astype(np.uint8)

def mesh_tris(m):
    import struct
    t = np.array(struct.unpack("<%dH" % (3 * m["p"][12]), m["tris"]), int).reshape(-1, 3) >> 1
    q = np.array(struct.unpack("<%dH" % (4 * m["p"][11]), m["quads"]), int).reshape(-1, 4) >> 1
    return np.vstack([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if len(q) else t

shop_parts, shop_m, _ = R.model_in_group(R.laptop_zip(FRESH))
SV = np.frombuffer(shop_m["verts"], "<f4").reshape(-1, 3).astype(np.float64)
W, H = 640, 220
rows = []
for V, m in ((SV, shop_m), (B, M.mesh_raw(lv, mo))):
    rows.append(np.hstack([render(V, mesh_tris(m), W, H, "side"), render(V, mesh_tris(m), W, H, "top")]))
pic = Image.fromarray(np.vstack(rows)); dr = ImageDraw.Draw(pic)
dr.text((6, 4), "shop model (laptop M60_Hires pieces as placed)", fill=(255, 200, 0))
dr.text((6, H + 4), "level M60 (Items/RifleM60/M60)", fill=(255, 200, 0)); print("     level:", LEVEL)
pic.save(os.path.join(OUT, "side_by_side.png"))
import golden
sc, _ = golden.compare(rows[0], rows[1])
check("the level's M60 looks like the shop's model (side + top)", sc <= golden.LIMIT, "(%.1f %% of tiles differ; %s)" %
      (100 * sc, os.path.join(OUT, "side_by_side.png")))
check("picture matches its golden", golden.check("m60_model", "side_by_side", pic).ok)

# ---- the game: 47 holds and fires it
if "--no-game" not in sys.argv and ok:
    sys.path.insert(0, HERE)
    import test_glb_import as T
    check("in game: the level loads, 47 takes the M60 and fires it",
          T.part3(LEVEL, key="m60_model", out=OUT, chapter="C1_HongKong", item="m60", fp_keys=("f1",)))
    shots = [os.path.join(OUT, n) for n in ("third_person.png", "fire_0.png") if os.path.exists(os.path.join(OUT, n))]
    if shots:
        g = Image.open(shots[0]).convert("RGB"); s = Image.fromarray(rows[0][:, :W]).resize((g.width, int(H * g.width / W)))
        both = Image.new("RGB", (g.width, g.height + s.height)); both.paste(g, (0, 0)); both.paste(s, (0, g.height))
        both.save(os.path.join(OUT, "in_hand_vs_shop.png")); print("     in hand vs shop:", os.path.join(OUT, "in_hand_vs_shop.png"))
print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
