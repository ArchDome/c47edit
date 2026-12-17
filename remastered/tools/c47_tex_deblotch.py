"""Offline anti-tiling test ("de-blotch"): flatten the large light/dark patches of a tiling texture so the repeat is harder
to see, keep the fine detail (cracks, grain) and the colours. Idea borrowed from runtime anti-tiling shaders
(Repetitionless, Unity stochastic texturing): what gives a repeat away is the low-frequency blotch, not the grain.

Method: luminance L; L_low = wrap-around (tileable) gaussian blur of L, sigma = SIGMA_FRAC * texture size;
L_new = L - STRENGTH * (L_low - mean(L)); RGB scaled by L_new / L. Wrap-around blur keeps the result tileable.

Writes only to the output folder (default tasks/notes/img/deblotch); never touches mod/assets.
  python tools/c47_tex_deblotch.py NAME [NAME ...] [--strength 0.8] [--sigma 0.12] [--out DIR]
NAME = a PNG name in mod/assets/textures (without folder). For each: NAME_deblotch.png and NAME_compare.png
(left: 3x3 tiled original, right: 3x3 tiled result, downscaled to <= 1536 px wide).
"""
import os, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "mod", "assets", "textures")

def blur_wrap(a, sigma):
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (np.pi ** 2) * (sigma ** 2) * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))

def deblotch(img, strength, sigma_frac):
    a = np.asarray(img.convert("RGBA"), dtype=np.float64) / 255.0
    rgb, alpha = a[..., :3], a[..., 3:]
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    low = blur_wrap(lum, sigma_frac * max(lum.shape))
    new = np.clip(lum - strength * (low - lum.mean()), 0.0, 1.0)
    scale = np.where(lum > 1e-4, new / np.maximum(lum, 1e-4), 1.0)[..., None]
    out = np.clip(rgb * scale, 0.0, 1.0)
    return Image.fromarray((np.concatenate([out, alpha], axis=2) * 255 + 0.5).astype(np.uint8), "RGBA")

def tile3(img):
    w, h = img.size
    t = Image.new("RGB", (w * 3, h * 3))
    for y in range(3):
        for x in range(3):
            t.paste(img.convert("RGB"), (x * w, y * h))
    return t

def main():
    args = sys.argv[1:]
    def opt(name, default):
        if name in args:
            i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
        return default
    strength = float(opt("--strength", 0.8)); sigma = float(opt("--sigma", 0.12))
    out = opt("--out", os.path.join(ROOT, "tasks", "notes", "img", "deblotch"))
    os.makedirs(out, exist_ok=True)
    for name in args:
        src = Image.open(os.path.join(TEX, name if name.lower().endswith(".png") else name + ".png"))
        res = deblotch(src, strength, sigma)
        base = os.path.splitext(os.path.basename(name))[0]
        res.save(os.path.join(out, base + "_deblotch.png"))
        a, b = tile3(src), tile3(res)
        comp = Image.new("RGB", (a.width * 2 + 16, a.height), (255, 255, 255))
        comp.paste(a, (0, 0)); comp.paste(b, (a.width + 16, 0))
        if comp.width > 1536:
            comp = comp.resize((1536, round(comp.height * 1536 / comp.width)), Image.LANCZOS)
        comp.save(os.path.join(out, base + "_compare.png"))
        print("%s %dx%d -> %s" % (name, src.width, src.height, base + "_compare.png"))

if __name__ == "__main__":
    main()
