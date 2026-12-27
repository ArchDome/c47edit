"""CODENAME 47 as on the game's box: our own strokes, drawn after the lettering on the cover. letters(w) -> 'L' picture (255 = ink)."""
from PIL import Image, ImageDraw
W = 4.0; ADV = 6.3; SPACE = 4.6; T = 0.85                      # letter box 4 x 4, step, gap before 47, stroke
G = {"C": [[(4, 0), (1.2, 0), (0, 1.2), (0, 2.8), (1.2, 4), (4, 4)]],
     "O": [[(1.3, 0), (2.7, 0), (4, 1.3), (4, 2.7), (2.7, 4), (1.3, 4), (0, 2.7), (0, 1.3), (1.3, 0)]],
     "D": [[(0, 0), (2.6, 0), (4, 1.4), (4, 2.6), (2.6, 4), (0, 4), (0, 0)]],
     "E": [[(4, 0), (0, 0), (0, 4), (4, 4)], [(0, 2), (3.6, 2)]],
     "N": [[(0, 4), (0, 0), (4, 4), (4, 0)]],
     "A": [[(0, 4), (0, 1), (1, 0), (4, 0), (4, 4)], [(0, 2.3), (4, 2.3)]],
     "M": [[(0, 4), (0, 0), (2, 2), (4, 0), (4, 4)]],
     "4": [[(0, 0), (0, 2.4), (4, 2.4)], [(4, 0), (4, 4)]], "7": [[(0, 0), (2.9, 0), (4, 1.1), (4, 4)]]}
def width(): return 9 * ADV + SPACE + W + T
def letters(w, ss=8):
    k = w * ss / width(); h = round((4 + T) * k); im = Image.new("L", (w * ss, h + -h % ss), 0); d = ImageDraw.Draw(im); x = T / 2; r = T * k / 2
    for c in "CODENAME 47":
        if c == " ": x += SPACE; continue
        for p in G[c]:
            q = [((x + a) * k, (T / 2 + b) * k) for a, b in p]
            for (ax, ay), (bx, by) in zip(q, q[1:]):
                L = ((bx - ax) ** 2 + (by - ay) ** 2) ** .5 or 1; nx, ny = (ay - by) / L * r, (bx - ax) / L * r
                ex, ey = (bx - ax) / L * r, (by - ay) / L * r
                if abs(ax - bx) > 1 and abs(ay - by) > 1: ex = ey = 0       # slanted strokes end flush, straight ones square
                d.polygon([(ax - ex + nx, ay - ey + ny), (bx + ex + nx, by + ey + ny), (bx + ex - nx, by + ey - ny), (ax - ex - nx, ay - ey - ny)], fill=255)
            for a, b in q[1:-1]: d.ellipse([a - r, b - r, a + r, b + r], fill=255)
        x += ADV
    return im.resize((w, im.size[1] // ss), Image.LANCZOS)
