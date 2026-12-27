"""Bake the statistics' font (New Rocker, SIL OFL 1.1, the owner's pick of 2026-12-10) into plugins/c47menu/src/sa_font.bin.

python tools/sa_font_bake.py       (needs Pillow; run again only when the font or the sizes change)
The plugin draws the glyphs as smoothed quads (sa_font.rs): GDI's glyph bitmaps have no smoothing, which turns this face to jags.
File: "SAF1", u16 atlas w, h, em, 0; 95 x (u16 x, y, w, h; i16 left, top; f32 advance) for 32..126: `left` from the pen, `top` above
the baseline; one more entry = the red dry-brush rule; then the atlas' alpha, 4 bits per pixel (low nibble first)."""
import os, random, struct
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FONT = os.path.join(HERE, "fonts", "NewRocker-Regular.ttf"); OUT = os.path.join(ROOT, "plugins", "c47menu", "src", "sa_font.bin")
W, H, EM, SLANT, PAD = 1024, 512, 80, 0.21, 5
SS = 4                                                       # drawn 4 x as large and averaged down

def glyph(ch, font):
    """-> (alpha image, left, top, advance) of the slanted glyph, all in pixels of the EM size"""
    adv = font.getlength(ch) / SS
    s = EM * SS * 2; ox, base = s // 2, int(s * 0.65)
    im = Image.new("L", (s * 2, s), 0); ImageDraw.Draw(im).text((ox, base), ch, font=font, fill=255, anchor="ls")
    im = im.transform(im.size, Image.AFFINE, (1, SLANT, -SLANT * base, 0, 1, 0), resample=Image.BICUBIC)
    box = im.getbbox()
    if not box: return None, 0, 0, adv
    x0 = (box[0] - ox) // SS; y0 = (base - box[1] + SS - 1) // SS           # whole pixels of the small size
    x1 = -((ox - box[2]) // SS); y1 = (base - box[3]) // SS
    cut = im.crop((ox + x0 * SS, base - y0 * SS, ox + x1 * SS, base - y1 * SS))
    return cut.resize((x1 - x0, y0 - y1), Image.BOX), x0, y0, adv

def rule(w, h):
    """the logo's red dry-brush stroke: thick at the left, frayed to the right"""
    im = Image.new("L", (w * SS, h * SS), 0); d = ImageDraw.Draw(im); rng = random.Random(47)
    for k in range(w * SS):
        t = k / (w * SS); th = h * SS * 0.8 * (1 - t) ** 0.6 + SS
        if rng.random() < t * 0.55: continue
        j = rng.uniform(-0.12, 0.12) * th; m = h * SS / 2 + j
        d.line((k, m - th / 2, k, m + th / 2), fill=int(255 * (1 - 0.5 * t)))
    return im.resize((w, h), Image.BOX)

def main():
    font = ImageFont.truetype(FONT, EM * SS); atlas = Image.new("L", (W, H), 0); x = y = PAD; row = 0; out = []
    items = [glyph(chr(c), font) for c in range(32, 127)] + [(rule(480, 10), 0, 0, 480.0)]
    order = sorted(range(len(items)), key=lambda i: -(items[i][0].height if items[i][0] else 0)); at = {}
    for i in order:
        im = items[i][0]
        if im is None: at[i] = (0, 0, 0, 0); continue
        if x + im.width + PAD > W: x = PAD; y += row + PAD; row = 0
        if y + im.height + PAD > H: raise SystemExit("the atlas is too small")
        atlas.paste(im, (x, y)); at[i] = (x, y, im.width, im.height); x += im.width + PAD; row = max(row, im.height)
    b = b"SAF1" + struct.pack("<4H", W, H, EM, 0)
    for i, (im, l, t, a) in enumerate(items): b += struct.pack("<4H2hf", *at[i], l, t, a)
    p = [min(15, (v + 8) // 17) for v in atlas.tobytes()]
    b += bytes(p[i] | p[i + 1] << 4 for i in range(0, len(p), 2))
    open(OUT, "wb").write(b); print("%s: %d bytes, atlas filled to line %d of %d" % (OUT, len(b), y + row, H))
if __name__ == "__main__": main()
