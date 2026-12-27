r"""Signs and posters drawn new from the game's own small textures: same layout, colours, light and dirt, clean letters (owner, 2026-12-24).
  python tools/c47_tex_redraw.py [NAME ...]      writes <name>.png, <name>_b.png, <name>_c.png (other versions) to mod/assets/textures_redraw (not in git)
What each sign says, how sure that is and what each version assumes: tasks/notes/signs-1224.md. A sign is used when SIGNS in c47_tex_options.py says "redraw"
(or "redraw_b", "redraw_c"); no sign does so far.
How: every flat part (paper, letters, frame ...) is a mask at the new size, from a font, a drawing or the original's own outline; its colour is the original's,
taken only from texels that lie wholly in that part and spread over it, so light and stains stay and no old pixel steps come along.
Fonts: TW-Kai (CNS11643, OFL 1.1, cns11643.gov.tw) for brush writing, in FONTS below; Windows' Microsoft YaHei Bold, Yu Gothic Bold (Japanese), Arial and Bahnschrift for print."""
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
OUT = os.path.join(os.path.dirname(HERE), "mod", "assets", "textures_redraw")
FONTS = os.path.join(U.ROOT, "source-art", "fonts")
WIN = r"C:\Windows\Fonts"
KAI = os.path.join(FONTS, "TW-Kai-98_1.ttf"); HEI = os.path.join(WIN, "msyhbd.ttc"); GOTHIC = os.path.join(WIN, "YuGothB.ttc")
ARIAL = os.path.join(WIN, "arial.ttf"); ARIALB = os.path.join(WIN, "arialbd.ttf"); BLACK = os.path.join(WIN, "ariblk.ttf"); DIN = os.path.join(WIN, "bahnschrift.ttf")
SS = 3                                                   # drawings are made this much larger, then shrunk

def source(n): return np.asarray(Image.open(os.path.join(U.SRC, n + ".png")).convert("RGBA")).astype(np.float32)
def size(a, k): return a.shape[1] * k, a.shape[0] * k
def up(a, k, how=cv2.INTER_CUBIC): return cv2.resize(a.astype(np.float32), size(a, k), interpolation=how)

def spread(rgb, known, blur=0.0):
    """colours of the `known` texels carried over the whole picture (nearest one), then softened."""
    idx = ndi.distance_transform_edt(~known, return_distances=False, return_indices=True); f = rgb[idx[0], idx[1]]
    return ndi.gaussian_filter(f, (blur, blur, 0)) if blur else f

def fill(rgb, hole, r=3):
    """the paper under the letters: `hole` texels filled from around them."""
    return cv2.inpaint(np.clip(rgb, 0, 255).astype(np.uint8), hole.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA).astype(np.float32)

def grain(shape, amount, seed=1):
    """paper / paint grain: noise at two sizes, mean 0."""
    r = np.random.default_rng(seed); a = r.normal(size=shape)
    n = ndi.gaussian_filter(a, 0.8) * 2.6 + ndi.gaussian_filter(r.normal(size=shape), 4) * 9
    return (n / n.std() * amount)[..., None].astype(np.float32)

def glyph(c, font, bold=0, weight=None):
    f = ImageFont.truetype(font, 400)
    if weight: f.set_variation_by_axes(weight)
    im = Image.new("L", (400 * max(1, len(c)) + 400, 700)); ImageDraw.Draw(im).text((120, 100), c, font=f, fill=255, stroke_width=bold)
    return im.crop(im.getbbox())

def text(shape, k, items):
    """mask (0..1) of `items` = (string, font, bold, (x0, y0, x1, y1) in texels of the original[, weight]): each one stretched into its box."""
    h, w = shape; im = Image.new("L", (w * k * SS, h * k * SS))
    for it in items:
        x0, y0, x1, y1 = (int(round(v * k * SS)) for v in it[3]); g = glyph(it[0], it[1], it[2], it[4] if len(it) > 4 else None)
        g = g.resize((max(1, x1 - x0), max(1, y1 - y0)), Image.LANCZOS); im.paste(255, (x0, y0), g)
    return np.asarray(im.resize((w * k, h * k), Image.BOX)).astype(np.float32) / 255

def shapes(shape, k, draw):
    """mask of a drawing: draw(d, s) with s turning texels into pixels."""
    h, w = shape; im = Image.new("L", (w * k * SS, h * k * SS)); s = lambda *v: [round(x * k * SS) for x in v]
    draw(ImageDraw.Draw(im), s); return np.asarray(im.resize((w * k, h * k), Image.BOX)).astype(np.float32) / 255

def cells(rgb, k, xs, ys):
    """a picture made of straight boards: cut at the texel lines xs / ys, each piece enlarged by itself, so the light inside a board runs on and its edges are sharp."""
    h, w = rgb.shape[:2]; out = np.zeros((h * k, w * k, 3), np.float32)
    for y0, y1 in zip((0, *ys), (*ys, h)):
        for x0, x1 in zip((0, *xs), (*xs, w)):
            c = np.pad(rgb[y0:y1, x0:x1], ((2, 2), (2, 2), (0, 0)), "edge"); out[y0 * k:y1 * k, x0 * k:x1 * k] = np.clip(up(c, k)[2 * k:-2 * k, 2 * k:-2 * k], c.min((0, 1)), c.max((0, 1)))
    return out

def ragged(m, k, amount, seed):
    """a mask with torn paper edges: pushed about by noise, `amount` in texels."""
    r = np.random.default_rng(seed); yy, xx = np.mgrid[:m.shape[0], :m.shape[1]].astype(np.float32); d = []
    for _ in "xy":
        n = ndi.gaussian_filter(r.normal(size=m.shape), 1.1 * k); f = ndi.gaussian_filter(r.normal(size=m.shape), 0.22 * k); d.append((n / n.std() + 0.45 * f / f.std()) * amount * k)
    return cv2.remap(m.astype(np.float32), xx + d[0].astype(np.float32), yy + d[1].astype(np.float32), cv2.INTER_LINEAR)

def creases(shape, k, lines, seed=11):
    """light and dark side by side along old folds; lines = (x0, y0, x1, y1) in texels. Returns a factor for the colour."""
    out = np.zeros(shape, np.float32); yy, xx = np.mgrid[:shape[0], :shape[1]].astype(np.float32) / k; wob = ndi.gaussian_filter(np.random.default_rng(seed).normal(size=shape), k); wob = wob / wob.std() * 0.10
    for x0, y0, x1, y1 in lines:
        L = np.hypot(x1 - x0, y1 - y0); d = ((xx - x0) * (y1 - y0) - (yy - y0) * (x1 - x0)) / L + wob; out += 0.13 * np.exp(-((d - 0.12) / 0.12) ** 2) - 0.17 * np.exp(-((d + 0.12) / 0.14) ** 2)
    return (1 + out)[..., None]

def over(base, colour, mask): return base + (colour - base) * mask[..., None]
def save(n, rgb, alpha=None, bleed=True):
    a = np.full(rgb.shape[:2], 255.0) if alpha is None else alpha; os.makedirs(OUT, exist_ok=True)
    im = Image.fromarray(np.clip(np.dstack([rgb, a]) + 0.5, 0, 255).astype(np.uint8), "RGBA")
    if alpha is not None and bleed: im, _ = U.dilate_rgba(im)
    im.save(os.path.join(OUT, n + ".png")); print("  %s.png %dx%d" % (n, *im.size), flush=True)

def boxes_down(ink, gap=1):
    """(x0, y0, x1, y1) of each character in one column of writing: runs of rows with ink."""
    r = ink.any(1); out = []; y = 0
    while y < len(r):
        if r[y]:
            e = y
            while e < len(r) and r[e:e + gap].any(): e += 1
            x = np.nonzero(ink[y:e].any(0))[0]; out.append((int(x[0]), y, int(x[-1]) + 1, e)); y = e
        y += 1
    return out

# ------------------------------------------------------------------ raised gold letters (restaurant board, banners)
def gold(bg, colour, m, k, depth, shadow, seed=3):
    """letters `m` raised over `bg`: a soft shadow down and right, a round edge lit from the top left."""
    s = ndi.shift(ndi.gaussian_filter(m, 0.9 * k), (0.9 * k, 0.9 * k), order=1); out = bg * (1 - shadow * s[..., None])
    d = ndi.gaussian_filter(ndi.distance_transform_edt(m > 0.5), 1.3); h = np.sqrt(np.clip(1 - (1 - np.clip(d / depth, 0, 1)) ** 2, 0, 1)); h = ndi.gaussian_filter(h, 0.2 * k)
    gy, gx = np.gradient(h * depth); colour = colour * np.array([1.0, 0.95, 0.80]); lit = (gx * 0.6 + gy * 0.8) / np.sqrt(gx ** 2 + gy ** 2 + 1)
    c = colour * (1 + 0.55 * np.minimum(lit, 0))[..., None]; hi = np.clip(lit, 0, 1)[..., None]; c = c + (np.array([255, 240, 170]) - c) * hi * 0.85
    return over(out, c + grain(m.shape, 3.0, seed), m)

BOLD = dict(zip("王福飯店", (9, 5, 2, 8)))
def board(n, c):
    """the four squares of the restaurant sign."""
    k = 8; o = source(n); rgb = o[..., :3]; ink = rgb[..., 1] > 112; ink[:9] = ink[-8:] = False; ink[:, :7] = ink[:, -8:] = False
    ys, xs = np.nonzero(ink); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    bg = cells(fill(rgb, ndi.binary_dilation(ink, iterations=3)), k, (1, 5, 6, 58, 59, 63), (1, 5, 6, 58, 59, 63)); bg = bg + grain(bg.shape[:2], 2.5)
    solid = ink & (rgb[..., 1] > 140) & (rgb[..., 2] < 110); col = up(spread(rgb, solid, 1.5), k)
    save(n, gold(bg, col, text(ink.shape, k, [(c, KAI, BOLD[c], box)]), k, 11, 0.6))

def banner(n, words):
    k = 8; o = source(n); rgb = o[..., :3]; warm = rgb[..., 0] - rgb[..., 2]
    if n == "Calligraphy_01": ink = warm > 45
    else: ink = (warm > 62) & (rgb[..., 0] > 95)
    ink[:, :14] = ink[:, 50:] = False; lab, c = ndi.label(ink, np.ones((3, 3))); sz = ndi.sum(ink, lab, range(1, c + 1)); ink &= np.isin(lab, 1 + np.nonzero(sz >= 4)[0])
    items = []
    for ch, (y0, y1) in zip(words, CELLS[n]):
        ys, xs = np.nonzero(ink[y0:y1]); items.append((ch, KAI, 2 if ch in "瓊繡隨靜" else 5, (xs.min(), y0 + ys.min(), xs.max() + 1, y0 + ys.max() + 1)))
    hole = ndi.binary_dilation(ink, iterations=2) | (warm > 14) & ndi.binary_dilation(ink, iterations=7); clean = fill(rgb, hole)
    # the blue dragons: woven figure on dark cloth. The figure's outline is made sharp at three depths of colour, cloth and figure keep their own light
    lum = clean.mean(2); lo = ndi.gaussian_filter(ndi.percentile_filter(lum, 25, 15), 3); hi = ndi.gaussian_filter(ndi.percentile_filter(lum, 97, 15), 3); f = ndi.gaussian_filter(up((lum - lo) / np.maximum(hi - lo, 14), k), 0.22 * k)
    st = sum(np.clip((f - t) / 0.05 + 0.5, 0, 1) for t in (0.30, 0.50, 0.72)) / 3; dark = up(spread(clean, lum < lo + 3, 2.5), k); light = up(spread(clean, lum > lo + 0.75 * (hi - lo), 1.8), k)
    yy, xx = np.mgrid[:st.shape[0], :st.shape[1]]; weave = 1 + 0.045 * np.sin(xx * np.pi / 2 + (yy // 2 % 2) * np.pi)[..., None]
    bg = over(dark, light, st * 0.92) * weave; bg = bg + grain(bg.shape[:2], 3.0)
    col = up(spread(rgb, ink & (warm > np.percentile(warm[ink], 45)), 2.0), k); al = np.asarray(U.alpha_up(o[..., 3].astype(np.uint8), size(ink, k))).astype(np.float32)
    save(n, gold(bg, col, text(ink.shape, k, items), k, 5, 0.55), al)

CELLS = {"Calligraphy_01": [(8, 39), (41, 74), (76, 110), (110, 141), (143, 175), (176, 212), (213, 245)],
         "Calligraphy_02a": [(4, 26), (26, 48), (48, 69), (69, 90), (90, 110), (110, 128), (128, 147), (147, 167), (167, 184), (184, 205), (205, 223), (223, 245)]}

# ------------------------------------------------------------------ black writing on a pale board
def black(n, k, items, dark=150, tag="", bold_shadow=0.0, noise=3.5):
    o = source(n); rgb = o[..., :3]; lum = rgb.mean(2); ink = ndi.binary_dilation(lum < dark)
    if n == "Sign_04": keep = np.zeros_like(ink); keep[3:59, 8:25] = True; ink &= keep
    if n == "Sign_08": ink[:, :22] = False
    clean = fill(rgb, ink); bg = cells(clean, k, (2, 3, 28, 29, 30), (2, 62)) if n == "Sign_04" else up(clean, k); bg = bg + grain(bg.shape[:2], noise)
    solid = lum < np.percentile(lum[ink], 22); solid &= ink; col = up(spread(rgb, solid, 1.5), k)
    m = text(ink.shape, k, items); wear = np.clip(1.05 - 0.10 * np.abs(grain(m.shape, 1.0, 7)[..., 0]), 0.75, 1)       # paint a little thin in places
    al = None if o[..., 3].min() >= 250 else np.asarray(U.alpha_up(o[..., 3].astype(np.uint8), size(ink, k))).astype(np.float32)
    return n + tag, over(bg, col + grain(m.shape, 2.5, 5), m * wear), al

def street():
    """the original's own words (Japanese: a photo of a Tokyo shopping street sign), then two Hong Kong ones."""
    for tag, words, font, bold in (("", "綾瀬幼稚園通り商店会", GOTHIC, 9), ("_b", "跌打醫館專治筋骨痛症", HEI, 0), ("_c", "永興堂參茸海味藥材行", HEI, 0)):
        p = 54.6 / len(words); save(*black("Sign_04", 16, [(c, font, bold, ((11.6, 4 + p * i + 0.1, 20.6, 4 + p * (i + 1) - 0.1) if c == "り" else (9.1, 4 + p * i + 0.25, 22.9, 4 + p * (i + 1) - 0.25))) for i, c in enumerate(words)], tag=tag))

def clinic(): save(*black("Sign_06", 16, [("痔", KAI, 5, (2.5, 2, 28.5, 14.6)), ("瘺", KAI, 1, (3, 16, 27, 29.8))], dark=165))

def skin():
    B = [(24, 2, 34, 29), (39, 2, 49, 30), (54, 2, 66, 30), (73, 2, 84, 29), (89, 1, 102, 31), (107, 1, 121, 31)]
    save(*black("Sign_08", 8, [(c, KAI, 4, b) for c, b in zip("科專膚皮康健", B)], dark=135))

# ------------------------------------------------------------------ door notice, traffic sign
def notice():
    n, k = "C3_SignNotice_04", 8; o = source(n)[..., :3]; sh = o.shape[:2]
    rect = lambda *b: shapes(sh, k, lambda d, s: d.rectangle(s(*b), fill=255))
    def flat(sel, blur): return up(spread(o, sel, blur), k)
    r, g, b = o[..., 0], o[..., 1], o[..., 2]; H = sh[0] * k, sh[1] * k
    blue = (b > 180) & (r < 70); white = (o.min(2) > 235); white[:24] = False; red = (r > 230) & (g < 40)
    out = np.full((*H, 3), 9.0); out = over(out, flat(blue, 2.0), rect(2, 2, 125.8, 23)); out = over(out, flat(white, 4.0), rect(2, 24.6, 125.8, 61.8))
    out = over(out, np.full(3, 252.0), text(sh, k, [("NOTICE", ARIALB, 6, (33, 7.1, 100.8, 18.9))]))
    ink = np.array([18.0, 18, 20])
    out = over(out, ink, text(sh, k, [("AUTHORIZED", ARIAL, 5, (10.8, 28, 80.8, 36)), ("PERSONNEL", ARIAL, 5, (13.3, 39, 78.7, 47)), ("ONLY", ARIAL, 5, (31.7, 50, 60.3, 58))]))
    cx, cy = 103.2, 42.5
    def man(d, s):
        d.ellipse(s(100.7, 29.7, 105.7, 34.9), fill=255)
        d.polygon(s(98.2, 35.6, 106.2, 35.4, 111.6, 38, 111.4, 39.5, 106.6, 38.6, 106.2, 45, 105.6, 57, 101, 57, 100.6, 45, 100.2, 39, 95.2, 39.3, 95, 38), fill=255)
    out = over(out, np.array([4.0, 4, 4]), shapes(sh, k, man))
    def ban(d, s):
        d.ellipse(s(cx - 16.4, cy - 16.4, cx + 16.4, cy + 16.4), fill=255); d.ellipse(s(cx - 13.4, cy - 13.4, cx + 13.4, cy + 13.4), fill=0)
        d.line(s(cx - 10.4, cy - 10.4, cx + 10.4, cy + 10.4), fill=255, width=s(3)[0])
    out = over(out, np.array([250.0, 14, 12]), shapes(sh, k, ban))
    d = 1 - 0.10 * np.clip(ndi.gaussian_filter(np.random.default_rng(4).normal(size=H), 26) * 26, 0, 1)      # a trace of dirt, the original is clean
    save(n, (out + grain(H, 1.6)) * d[..., None])

def lorry():
    n, k = "C3_TrafficSign_03", 8; o = source(n); rgb = o[..., :3]; sh = rgb.shape[:2]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    yy, xx = np.mgrid[:64, :64]; rad = np.hypot(xx + 0.5 - 32, yy + 0.5 - 32.3); al = o[..., 3] > 200
    red = al & (r > 105) & (g < 45); grey = (rad < 21.5) & (rgb.min(2) > 150); dark = (rad < 21.5) & (rgb.max(2) < 58); rim = al & (rad > 30.4) & (np.abs(r - g) < 40)
    ell = lambda x0, y0, x1, y1: shapes(sh, k, lambda d, s: d.ellipse(s(x0, y0, x1, y1), fill=255))
    ys, xs = np.nonzero(al); box = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    out = up(spread(rgb, rim, 2.0), k); disc = ell(*box); out = over(out, up(spread(rgb, red, 1.6), k), ell(box[0] + 0.9, box[1] + 0.9, box[2] - 0.9, box[3] - 0.9))
    out = over(out, up(spread(rgb, grey, 1.8), k), ell(9.3, 10.1, 54.6, 54.6))
    def car(d, s):
        d.rectangle(s(28.9, 18.7, 48.2, 32.8), fill=255)                                                        # the box
        d.polygon(s(20.2, 25.2, 21.3, 20.1, 28.4, 20.1, 28.4, 26, 29, 26, 29, 32.8, 11, 32.8, 10.7, 31.8, 10.9, 29.8, 11.6, 28, 12.7, 26.7, 14.2, 25.8, 16, 25.4), fill=255)     # bonnet and cab
        d.polygon(s(21.4, 25.0, 22.4, 21.6, 27.3, 21.6, 27.3, 25.0), fill=0); d.rectangle(s(28.35, 20.1, 28.9, 26.6), fill=0)       # window, gap behind the cab
        for x in (15.8, 41.4):
            d.ellipse(s(x - 3.7, 32.3 - 3.7, x + 3.7, 32.3 + 3.7), fill=0); d.ellipse(s(x - 2.95, 32.6 - 2.95, x + 2.95, 32.6 + 2.95), fill=255)
        d.rectangle(s(21, 30.2, 23, 32.8), fill=255)
        for sg, x in ((1, 15.2), (-1, 49.3)):                                                                   # arrows
            d.polygon(s(x, 44.5, x + sg * 3.6, 41, x + sg * 3.6, 43.3, x + sg * 8, 43.3, x + sg * 8, 45.9, x + sg * 3.6, 45.9, x + sg * 3.6, 48), fill=255)
    m = np.maximum(shapes(sh, k, car), text(sh, k, [("8", DIN, 0, (25.8, 40, 29.7, 48.9), [600, 75]), ("m", DIN, 0, (32.2, 42.8, 39.1, 48.9), [600, 75])]))
    dc = up(spread(rgb, dark, 2.0), k); out = over(out, dc, m); line = shapes(sh, k, lambda d, s: d.rectangle(s(10.6, 35.1, 48.2, 35.8), fill=255)); out = over(out, dc, line * 0.75)
    rivets = shapes(sh, k, lambda d, s: [d.ellipse(s(x - 0.95, y - 0.95, x + 0.95, y + 0.95), fill=255) for x, y in ((24.8, 7), (40.3, 7), (23, 57.8), (38.8, 57.8))])
    out = over(out, out * 0.45 + 8, rivets); save(n, out + grain(out.shape[:2], 3.2), disc * 255)

# ------------------------------------------------------------------ wall posters
def poly(sh, k, pts): return shapes(sh, k, lambda d, s: d.polygon(s(*pts), fill=255))

def curve(p, n=14):
    """smooth line through the points p (Catmull-Rom)."""
    p = np.array(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=i == len(q) - 3):
            out.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return np.array(out)

def carp(d, s):
    """idea c: a carp leaping out of the waves, nose up and right (paper cut), in the place and slant of the original's white shape."""
    P = lambda pts: s(*np.asarray(pts, float).ravel()); mid = curve([(24.9, 31.6), (23.9, 36.3), (21.6, 41), (18.2, 45), (15.2, 47.8)], 30)
    g = np.gradient(mid, axis=0); g /= np.hypot(*g.T)[:, None]; side = np.c_[-g[:, 1], g[:, 0]]; u = np.linspace(0, 1, len(mid))
    half = np.interp(u, *curve([(0, 0.5), (0.07, 1.7), (0.18, 2.9), (0.36, 3.9), (0.58, 3.4), (0.8, 1.9), (1, 1.05)]).T)
    at = lambda a, v: np.array([np.interp(a, u, mid[:, j]) + np.interp(a, u, side[:, j]) * v for j in (0, 1)])
    for sg, a0, a1, tip in ((-1, 0.36, 0.76, 6.0), (1, 0.34, 0.50, 6.4), (1, 0.70, 0.82, 4.2)):                       # back fin, two belly fins
        w = lambda a: np.interp(a, u, half) * 0.8
        d.polygon(P(np.vstack([curve([at(a0, sg * w(a0)), at(a0 + (a1 - a0) * 0.45, sg * tip * 0.86), at(a1, sg * tip)]), curve([at(a1, sg * tip), at(a1 - 0.03, sg * (w(a1) + 1)), at(a1, sg * w(a1))])])), fill=255)
    e, t, n = mid[-1], g[-1], side[-1]; L = lambda a, v: e + t * a + n * v                                          # tail: two lobes
    for sg in (1, -1): d.polygon(P(np.vstack([curve([L(-1.5, sg * 0.9), L(2, sg * 1.7), L(5, sg * 4.2), L(7.6, sg * 5.4)]), curve([L(7.6, sg * 5.4), L(6.0, sg * 2.6), L(3.4, 0), L(-1.5, 0)])])), fill=255)
    d.polygon(P(np.vstack([mid + side * half[:, None], (mid - side * half[:, None])[::-1]])), fill=255); th = s(0.34)[0]
    for i, a in enumerate(np.arange(0.31, 0.90, 0.075)):                                                            # scales, cut out
        w = np.interp(a, u, half) - 0.55
        for v in np.arange(-3 + (i % 2) * 0.75, 3.6, 1.5):
            if abs(v) + 0.6 < w: b = np.linspace(-1.25, 1.25, 11); d.line(P([at(a + 0.036 * np.cos(x), v + 0.72 * np.sin(x)) for x in b]), fill=0, width=th, joint="curve")
    d.line(P([at(0.235 - 0.05 * (v / 2.4) ** 2, v) for v in np.linspace(-2.5, 2.5, 15)]), fill=0, width=s(0.45)[0], joint="curve")
    x, y = at(0.11, -0.7); d.ellipse(s(x - 0.5, y - 0.5, x + 0.5, y + 0.5), fill=0)
    for tag in (1, -1): d.line(P(curve([at(0.03, tag * 0.9), at(0.04, tag * 2.0), at(0.10, tag * 2.9)])), fill=255, width=s(0.3)[0])      # barbels
    for x, y in ((19.6, 54.6), (24.2, 54.6), (21.9, 57.0)):                                                        # waves
        for r, c in ((2.6, 255), (2.0, 0), (1.45, 255), (0.85, 0)): d.pieslice(s(x - r, y - r, x + r, y + r), 180, 360, fill=c)

def bauhinia(d, s):
    """idea b: the bauhinia, Hong Kong's flower (white on red since the 1990 flag design): five petals turning one way, each with a red vein."""
    cx, cy, R = 17.9, 47.6, 9.3
    for i in range(5):
        a0 = np.radians(-85 + 72 * i); A = lambda r, w: (cx + np.cos(a0 + 0.42 * r * r + w) * r * R, cy + np.sin(a0 + 0.42 * r * r + w) * r * R)
        c = curve([A(0.62, 0.42), A(0.34, 0.40), A(0.10, 0), A(0.34, -0.46), A(0.66, -0.54), A(0.90, -0.40), A(1.0, -0.13), A(0.97, 0.10), A(0.84, 0.29), A(0.62, 0.42)])
        d.polygon(s(*c.ravel()), fill=255)
    for i in range(5):
        a0 = np.radians(-85 + 72 * i); A = lambda r, w: (cx + np.cos(a0 + 0.42 * r * r + w) * r * R, cy + np.sin(a0 + 0.42 * r * r + w) * r * R)
        d.line(s(*curve([A(0.13, -0.1), A(0.3, -0.14), A(0.52, -0.09)]).ravel()), fill=0, width=s(0.42)[0], joint="curve")
        x, y = A(0.64, -0.08); d.ellipse(s(x - 0.55, y - 0.55, x + 0.55, y + 0.55), fill=0)

def turned(m, deg, cx, cy, k): return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).rotate(deg, Image.BICUBIC, center=(cx * k, cy * k))).astype(np.float32) / 255

def wall1():
    n, k = "Posters_01", 16; o = source(n); rgb = o[..., :3]; sh = rgb.shape[:2]; H = sh[0] * k, sh[1] * k; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    strip = ragged(poly(sh, k, (3, 4, 17, 4, 17, 39, 3, 39)), k, 0.10, 21); sheet = ragged(poly(sh, k, (12, 23.6, 30, 24, 27, 60, 6.1, 58, 7.3, 40)), k, 0.10, 22)
    inside = np.zeros(sh, bool); inside[24:60, 6:30] = True; inside[4:39, 3:17] = True
    low = o[..., 3].copy(); q = spread(np.dstack([low] * 3), ~ndi.binary_dilation(inside, iterations=1), 0.8)[..., 2]; smoke = np.clip(ndi.gaussian_filter(up(np.where(inside, q, low), k), 0.4 * k), 0, 255)
    S0 = np.zeros(sh, bool); S0[4:39, 3:17] = True; paper = S0 & (rgb.mean(2) > 135); base = np.zeros((*H, 3))
    pap = up(spread(rgb, paper, 1.3), k); R0 = np.zeros(sh, bool); R0[25:58, 9:27] = True; R0[:40, :18] = False; white = R0 & (np.minimum(g, b) > 95); redp = R0 & (r > 1.9 * g) & (r > 40) & ~ndi.binary_dilation(white, iterations=1)
    rc = up(spread(rgb, redp, 1.3), k); wc = up(spread(rgb, white & (np.minimum(g, b) > 140), 1.8), k)
    soot = np.clip(ndi.gaussian_filter(up(1 - np.clip(fill(rgb, white)[..., 0] / 125, 0, 1), k), 0.6 * k), 0, 1)       # the burnt corner darkens the design too
    worn = np.clip(1.25 - 0.16 * np.abs(grain(H, 1.0, 31)[..., 0]) - 0.12 * np.abs(grain(H, 1.0, 32)[..., 0]), 0.6, 1)      # the white ink has thin places
    fold = creases(H, k, ((5, 42.6, 30, 44.4), (18.6, 22, 16.4, 62))); fold2 = creases(H, k, ((2, 21.4, 18, 21.5),), 12)
    fu = np.maximum(turned(text(sh, k, [("福", KAI, 10, (9.3, 40.4, 25.7, 56.8))]), -5, 17.5, 48.5, k), turned(text(sh, k, [(c, KAI, 9, (17.8 + 2.7 * i, 28.3, 20.3 + 2.7 * i, 32)) for i, c in enumerate("恭賀新禧")]), -5, 23.5, 30, k))
    flower = np.maximum(shapes(sh, k, bauhinia), turned(text(sh, k, [("1997", ARIALB, 0, (18.8, 28.6, 28.0, 32.4))]), -5, 23.5, 30.5, k))
    for tag, design, words in (("", fu, ("專治跌打損傷", "中醫骨科診所")), ("_b", flower, ("慶祝香港回歸", "中西區街坊會")), ("_c", shapes(sh, k, carp), ("恭祝各界同胞", "中秋佳節快樂"))):
        out = over(base, rc * fold + grain(H, 4.5, 2), sheet); out = over(out, (wc * (1 - 0.55 * soot[..., None]) + grain(H, 3.5, 6)) * fold, design * worn * np.minimum(sheet, 1))
        near = np.clip(ndi.shift(ndi.gaussian_filter(strip, 0.35 * k), (0.3 * k, 0.3 * k), order=1), 0, 1); out *= (1 - 0.45 * near)[..., None]           # the strip's shadow
        out = over(out, pap * fold2 + grain(H, 4.0, 8), strip); rows = [(5, 9.6), (10.6, 15.4), (16.4, 21.1), (22.1, 26.8), (27.8, 32.1), (33.1, 37.3)]
        it = [(c, HEI, 0, (x0, y0, x1, y1)) for (x0, x1), w in zip(((10.6, 15.4), (4.8, 9.6)), words) for c, (y0, y1) in zip(w, rows)]
        fade = np.interp(np.arange(H[0]) / k, (0, 14, 36), (0.95, 0.85, 0.62)); ink = text(sh, k, it) * fade[:, None] * np.clip(worn + 0.1, 0, 1); out = over(out, np.array([34.0, 22, 26]), ink)
        save(n + tag, out, np.maximum(smoke, 255 * np.maximum(strip, sheet)), bleed=False)

def leaflet(sh, k, base, quad, tone, seed):
    """the notice of C1_Sign_03 (torn paper, red frame, heading, two fields, black WARNING bar), small, set into `quad` (corners from the top left, clockwise)."""
    W, H = 480, 720; im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); F = lambda f, z: ImageFont.truetype(f, z)
    d.rectangle((24, 24, W - 25, H - 25), outline=(214, 62, 62), width=13)
    for i, t in enumerate(("AUTHORIZATION", "IS REQUIRED TO", "OPEN THIS FILE")): d.text((W / 2, 92 + 50 * i), t, font=F(ARIAL, 44), fill=(66, 60, 54), anchor="mm", stroke_width=1)
    d.rectangle((58, 250, W - 59, 392), outline=(130, 122, 108), width=3); d.rectangle((95, 428, W - 96, 494), outline=(130, 122, 108), width=3)
    for y, t, z in ((294, "restricted", 58), (346, "material", 58), (460, "case no. 47", 46)): d.text((W / 2, y), t, font=F(ARIAL, z), fill=(48, 44, 40), anchor="mm", stroke_width=1)
    d.rectangle((92, 530, W - 93, 582), fill=(24, 16, 12)); d.text((W / 2, 556), "WARNING!", font=F(ARIAL, 40), fill=(225, 215, 192), anchor="mm"); d.rectangle((92, 582, W - 93, 650), outline=(110, 104, 94), width=3)
    for y, x in ((603, 135), (625, 170)): d.line((x, y, W - x, y), fill=(120, 113, 102), width=7)
    D = np.float32(quad) * k; M = cv2.getPerspectiveTransform(np.float32([(0, 0), (W, 0), (W, H), (0, H)]), D); size_ = (sh[1] * k, sh[0] * k)
    art = cv2.warpPerspective(np.asarray(im).astype(np.float32), M, size_, flags=cv2.INTER_AREA, borderValue=(255, 255, 255)); m = ragged(cv2.warpPerspective(np.full((H, W), 1, np.float32), M, size_, flags=cv2.INTER_LINEAR), k, 0.13, seed)
    s = np.clip(ndi.shift(ndi.gaussian_filter(m, 0.35 * k), (0.25 * k, 0.25 * k), order=1), 0, 1); base = base * (1 - 0.45 * s[..., None])
    return over(base, art / 255 * tone + grain(m.shape, 3.0, seed), m), m

def wall2():
    n, k = "Posters_02", 16; o = source(n); rgb = o[..., :3]; sh = rgb.shape[:2]; H = sh[0] * k, sh[1] * k; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    blue = ragged(poly(sh, k, (10, 3, 30, 3, 30, 42, 10, 42)), k, 0.10, 41); inside = np.zeros(sh, bool); inside[3:42, 10:30] = True; inside[31:61, 2:25] = True; inside[4:21, 3:15] = True
    q = spread(np.dstack([o[..., 3]] * 3), ~ndi.binary_dilation(inside), 0.8)[..., 0]; smoke = np.clip(ndi.gaussian_filter(up(np.where(inside, q, o[..., 3]), k), 0.4 * k), 0, 255)
    violet = (b > r + 14) & (b > 105); burnt = np.zeros(sh, bool); burnt[21:32, 6:16] = True; burnt &= rgb.max(2) < 95; bc = up(spread(rgb, violet | burnt, 1.0), k)
    Y0 = np.zeros(sh, bool); Y0[5:20, 5:13] = True; yel = Y0 & (r > 165) & (g > 140) & (b < 140); W0 = np.zeros(sh, bool); W0[33:59, 4:23] = True
    warm = W0 & (rgb.min(2) > 30) & (np.abs(r - g) < 32); top = np.array([246, 237, 205.0])
    shade = ndi.maximum_filter(np.where(warm, g, 0), 3); wt = up(ndi.gaussian_filter(spread(np.dstack([shade] * 3), shade > 0), (1.2, 1.2, 0)), k) / 245 * top; yt = up(spread(rgb, yel, 1.5), k)
    texts = (("", ("招租啟事", "本樓吉屋出租", "交通十分方便", "有意請洽樓下")), ("_b", ("街坊通告", "本月初八日晚", "本街酬神演戲", "敬請街坊參加")), ("_c", ("招聘工人", "誠聘男女工人", "無須工作經驗", "薪金福利面議")))
    fold = creases(H, k, ((9, 22.6, 31, 22.3), (22.7, 2, 22.5, 43)), 13)
    for tag, cols in texts:
        out = over(np.zeros((*H, 3)), bc * fold + grain(H, 4.0, 2), blue); it = []
        for i, w in enumerate(cols):
            x1 = 29.3 - (0 if i == 0 else 4.15 + (i - 1) * 3.45); s, y, p = (3.5, 4.2, 9.2) if i == 0 else (2.7, 4.6, 4.3)
            it += [(c, HEI, 0, (x1 - s, y + p * j, x1, y + p * j + (5.2 if i == 0 else 3.3))) for j, c in enumerate(w)]
        thin = np.clip(1.2 - 0.2 * np.abs(grain(H, 1.0, 33)[..., 0]), 0.6, 1); out = over(out, np.array([26.0, 27, 40]), text(sh, k, it) * 0.86 * thin); burn = up(ndi.gaussian_filter(burnt.astype(np.float32), 0.8), k); out *= (1 - 0.6 * np.clip(burn, 0, 1))[..., None]
        out, m1 = leaflet(sh, k, out, ((4.7, 4.1), (14.9, 4.5), (13.6, 21), (3.2, 20.6)), yt, 51); out, m2 = leaflet(sh, k, out, ((2.6, 33), (22.8, 31.1), (24.9, 59.8), (5.3, 61)), wt, 52)
        save(n + tag, out, np.maximum(smoke, 255 * np.maximum(blue * (1 - np.clip(burn * 1.6 - 0.5, 0, 1)), np.maximum(m1, m2))), bleed=False)

JOBS = {"C1_Sign_01": lambda: board("C1_Sign_01", "王"), "C1_Sign_01a": lambda: board("C1_Sign_01a", "福"), "C1_Sign_01b": lambda: board("C1_Sign_01b", "飯"),
        "C1_Sign_01c": lambda: board("C1_Sign_01c", "店"), "Calligraphy_01": lambda: banner("Calligraphy_01", "瑞景瓊樓開錦繡"),
        "Calligraphy_02a": lambda: banner("Calligraphy_02a", "動靜叶清音知水仁山隨所會"), "Sign_04": street, "Sign_06": clinic, "Sign_08": skin,
        "Posters_01": wall1, "Posters_02": wall2, "C3_SignNotice_04": notice, "C3_TrafficSign_03": lorry}

if __name__ == "__main__":
    bad = [a for a in sys.argv[1:] if a not in JOBS]
    if bad: print(__doc__); sys.exit(2)
    for name in sys.argv[1:] or JOBS: print(name, flush=True); JOBS[name]()
