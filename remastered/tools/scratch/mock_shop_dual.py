"""Before / after MOCK-UP of the laptop shop's [2x] boxes at the owner's layout (853x480 units), without a game: a real
640x480 test picture of the page (its boxes at x 392), the letters cut from that same picture and moved to where the old
rule (if the page's shift counts: page x 285.5) and the new one (right edge at 421, on the text line) put them.
python tools/scratch/mock_shop_dual.py SHOT OUT"""
import sys
from PIL import Image, ImageDraw, ImageFont
src = Image.open(sys.argv[1]).convert("RGB")
rows = [(168, True), (183, False), (213, False), (258, False)]           # text line top of each pistol (page y), ticked
two = (392, 172, 409, 184)                                               # the "2x" letters in the shot, relative to line 168
fill = src.crop((499, 100, 534, 113)); L, R = fill.crop((0, 0, 5, 13)), fill.crop((30, 0, 34, 13))
clean = src.copy()
for y, _ in rows: clean.paste(src.crop((371, y, 391, y + 18)), (391, y))
def light(dst, im, x, y, gain=1.0):
    """The letters only: a pixel is laid down where it is brighter than what is there."""
    for j in range(im.height):
        for i in range(im.width):
            p = im.getpixel((i, j))
            if p[1] > 95:
                q = tuple(min(255, int(c * gain)) for c in p); a = dst.getpixel((x + i, y + j))
                dst.putpixel((x + i, y + j), tuple(max(u, v) for u, v in zip(q, a)))
before, after = clean.copy(), clean.copy()
for k, (y, _) in enumerate(rows):
    g = src.crop((two[0], rows[0][0] + 4, two[2] - 1, rows[0][0] + 16))
    light(before, g, 286, y + 4)
    on = 1.5 if k == 0 else 0.95
    light(after, L, 396, y - 1, on); light(after, g, 401, y + 1, on); light(after, R, 417, y - 1, on)
W, Z = 853, 2
out = Image.new("RGB", (560 * Z, 2 * (255 * Z + 44)), (20, 20, 20)); d = ImageDraw.Draw(out); f = ImageFont.load_default(24)
for i, (im, t) in enumerate(((before, "MOCK-UP, not a game picture - BEFORE (where I think it sits at 2560x1440)"), (after, "MOCK-UP, not a game picture - AFTER (first gun: 2x on; the others: off)"))):
    y = i * (255 * Z + 44); d.text((10, y + 8), t, fill=(255, 220, 120), font=f)
    out.paste(im.crop((45, 90, 605, 345)).resize((560 * Z, 255 * Z), Image.LANCZOS), (0, y + 44))
out.save(sys.argv[2]); print(sys.argv[2], out.size)
