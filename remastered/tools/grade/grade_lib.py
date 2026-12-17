"""Colour grades for c47gfx's LUT pass (plugins/c47gfx/src/post.rs): grade maths -> 32^3 LUT -> .bmp strip, and the
offline preview that applies a LUT to a frame exactly the way the shader does (FS_FINAL lookup()).

A grade is a dict of parameters (missing keys = neutral), evaluated in this order on display RGB 0..1:
  wb      [r, g, b] white-balance multipliers (warm = r up / b down; green tint = g up)
  exposure            stops (2 ** exposure)
  lift    [r, g, b]   raises the blacks toward this offset (x + lift * (1 - x))
  gamma   [r, g, b]   mid-tones (> 1 brighter)        x ** (1 / gamma)
  gain    [r, g, b]   highlights / overall multiplier
  contrast            S-curve amount around 0.5 (0 = none, 0.3 = the old built-in, negative = flatter)
  sat                 saturation (1 = unchanged), luma-preserving (Rec.601 luma like the shader's luma())
  shadows [r, g, b]   split tone: added with weight (1 - luma)^2
  highs   [r, g, b]   split tone: added with weight luma^2
  haze    [r, g, b, k] a veil: mix toward colour (r, g, b) by k, stronger in the darks (k * (0.55 + 0.45 * (1 - luma)))
The "current" grade of a chapter is post.rs builtin() (tones(ch)), reproduced bit for bit by builtin_lut(ch).

LUT layout (post.rs load_bmp / ReShade strip): N slices of N x N side by side, width N*N, height N; red across a slice,
green down (image row 0 = green 0), blue across slices. N = 32.
"""
import struct
import numpy as np

N = 32
LUMA = np.array([0.299, 0.587, 0.114], dtype=np.float64)

def _v(p, k, d):
    x = p.get(k, d)
    return np.asarray(x, dtype=np.float64)

def grade_rgb(c, p):
    """Apply grade p to an (..., 3) float array in 0..1. Returns a new array, clamped to 0..1."""
    c = np.asarray(c, dtype=np.float64).copy()
    c *= _v(p, "wb", [1, 1, 1])
    c *= 2.0 ** float(p.get("exposure", 0.0))
    lift = _v(p, "lift", [0, 0, 0]); c = c + lift * (1.0 - c)
    c *= _v(p, "gain", [1, 1, 1])
    c = np.clip(c, 0.0, 1.0)
    c = c ** (1.0 / _v(p, "gamma", [1, 1, 1]))
    k = float(p.get("contrast", 0.0))
    if k:
        s = c * c * (3.0 - 2.0 * c); c = c + (s - c) * k
    l = (c @ LUMA)[..., None]
    c = l + (c - l) * float(p.get("sat", 1.0))
    l = np.clip((c @ LUMA)[..., None], 0.0, 1.0)
    c = c + (1.0 - l) ** 2 * _v(p, "shadows", [0, 0, 0]) + l ** 2 * _v(p, "highs", [0, 0, 0])
    hz = p.get("haze")
    if hz:
        col = np.asarray(hz[:3], dtype=np.float64); f = hz[3] * (0.55 + 0.45 * (1.0 - l))
        c = c * (1.0 - f) + col * f
    return np.clip(c, 0.0, 1.0)

def grid():
    """(N, N*N, 3) image of the identity LUT input: row g, column b*N + r."""
    i = np.arange(N) / (N - 1.0)
    g, b, r = np.meshgrid(i, i, i, indexing="ij")          # [g][b][r]
    return np.stack([r, g, b], axis=-1).reshape(N, N * N, 3)

def lut_from_grade(p):
    """uint8 (N, N*N, 3) LUT strip for grade p (None = identity)."""
    x = grid()
    y = x if not p else grade_rgb(x, p)
    return (y * 255.0 + 0.5).astype(np.uint8)

# ---- post.rs builtin() / tones(), for the "current" candidates (keep in step with post.rs)
TONES = {
    1: (0.85, [-0.030, 0.015, 0.050], [0.060, 0.020, -0.050]),
    2: (0.72, [-0.020, 0.000, 0.050], [0.000, 0.010, 0.020]),
    3: (0.88, [0.020, 0.000, -0.010], [0.060, 0.035, -0.040]),
    4: (0.95, [-0.020, 0.030, -0.010], [0.040, 0.030, -0.040]),
    5: (0.60, [-0.020, 0.020, 0.040], [0.000, 0.020, 0.020]),
    0: (0.80, [-0.025, 0.010, 0.040], [0.045, 0.015, -0.035]),
}
def builtin_lut(ch):
    """post.rs fill_builtin() for chapter ch, in float32 like the Rust code."""
    f = np.float32
    sat, sh, hi = TONES.get(ch, TONES[0])
    x = grid().astype(f); r, g, b = x[..., 0], x[..., 1], x[..., 2]
    l = f(0.299) * r + f(0.587) * g + f(0.114) * b
    c = [l + (v - l) * f(sat) for v in (r, g, b)]
    out = []
    for v in c:
        v = np.clip(v, 0, 1).astype(f); s = v * v * (f(3) - f(2) * v); out.append(v + (s - v) * f(0.3))
    ws, wh = (f(1) - l) * (f(1) - l), l * l
    out = [np.clip(out[i] + ws * f(sh[i]) + wh * f(hi[i]), 0, 1) for i in range(3)]
    return (np.stack(out, -1) * f(255) + f(0.5)).astype(np.uint8)

# ---- .bmp strip I/O (24-bit, bottom-up: what load_bmp reads)
def write_bmp(path, lut):
    h, w, _ = lut.shape
    stride = (w * 3 + 3) & ~3
    rows = b""
    for y in range(h - 1, -1, -1):                       # bottom-up
        row = lut[y][:, ::-1].tobytes()                  # BGR
        rows += row + bytes(stride - len(row))
    hdr = b"BM" + struct.pack("<IHHI", 54 + len(rows), 0, 0, 54)
    dib = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(rows), 2835, 2835, 0, 0)
    with open(path, "wb") as f: f.write(hdr + dib + rows)

def read_bmp(path):
    b = open(path, "rb").read()
    off, w, h, bpp = struct.unpack_from("<I", b, 10)[0], *struct.unpack_from("<ii", b, 18), struct.unpack_from("<H", b, 28)[0]
    n = abs(h); stride = (w * bpp // 8 + 3) & ~3
    out = np.zeros((n, w, 3), np.uint8)
    for y in range(n):
        src = y if h < 0 else n - 1 - y
        row = np.frombuffer(b, np.uint8, w * bpp // 8, off + src * stride).reshape(w, bpp // 8)
        out[y] = row[:, 2::-1][:, :3] if bpp == 24 else row[:, [2, 1, 0]]
    return out

# ---- the shader's lookup, offline
def apply_lut(img, lut, strength=1.0, hud=None):
    """img uint8 (H, W, 3) -> uint8, as FS_FINAL: c = scene texel (byte / 255); lookup() samples the RGBA8 LUT texture
    with GL_LINEAR at texel-exact coordinates (x = r*(n-1) + slice*n, y = g*(n-1): bilinear inside a slice), mixes two
    slices by the blue fraction, then mix(c, lut, grade) and the 8-bit back buffer. hud: bool mask of pixels drawn after
    the pass (left as they are)."""
    n = lut.shape[0]
    L = lut.astype(np.float64) / 255.0
    c = img.astype(np.float64) / 255.0
    fr, fg, fb = c[..., 0] * (n - 1), c[..., 1] * (n - 1), c[..., 2] * (n - 1)
    r0 = np.minimum(np.floor(fr).astype(int), n - 2); g0 = np.minimum(np.floor(fg).astype(int), n - 2)
    s0 = np.floor(fb).astype(int); s1 = np.minimum(s0 + 1, n - 1)
    wr, wg, wb = (fr - r0)[..., None], (fg - g0)[..., None], (fb - s0)[..., None]
    def slice_(s):
        x0 = s * n + r0
        a = L[g0, x0] * (1 - wr) + L[g0, x0 + 1] * wr
        b = L[g0 + 1, x0] * (1 - wr) + L[g0 + 1, x0 + 1] * wr
        return a * (1 - wg) + b * wg
    out = slice_(s0) * (1 - wb) + slice_(s1) * wb
    out = c + (out - c) * strength
    res = np.clip(np.floor(out * 255.0 + 0.5), 0, 255).astype(np.uint8)
    if hud is not None: res[hud] = img[hud]
    return res

def hud_mask(raw, black):
    """Pixels drawn after the pass: in `black` (the frame graded with an all-black LUT at strength 1) they are not black."""
    return black.astype(int).max(axis=-1) > 6
