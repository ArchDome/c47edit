"""The picture of the whole way to Agent Smith and back (basement_route.py), no game.  python tools/re/basement_route_plan.py OUT.jpg"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
from PIL import Image, ImageDraw
import levelmap as LM, rr_basement_shift as R, basement_shift as P, basement_route as Q
BLUE, GREEN, YELLOW, ORANGE, RED = (70, 215, 255), (110, 235, 120), (255, 220, 40), (255, 160, 70), (255, 90, 60)


def base(crop, floor, cut, mpp):
    m = LM.Map("C1_4", crop=crop, floor=floor, cut=cut, mpp=mpp, use_zones=False, use_pf=False)
    return m.view, LM.base_image(m.view, m.G, m.walls, m.cover, m.water, None).convert("RGB")


def main():
    rt = Q.Route(); f, big = LM.font(20, True), LM.font(28, True); low, hall = ((1250, 1700, 3900, 3550), -620, -250), ((2550, 1700, 3900, 2800), -20, 150)
    down, in_ = rt.way(Q.HALL, Q.DOOR, Q.STAIRS), rt.way(Q.STAIRS, P.WAIT); cell = (1850., -600., 2130.); out, up = rt.way(cell, Q.STAIRS), rt.way(Q.STAIRS, Q.DOOR, Q.HALL)
    def panel(spec, title, draw, mpp):
        v, im = base(*spec, mpp); d = ImageDraw.Draw(im); draw(d, v); LM.draw_text(d, (14, 10), title, big, fill=(255, 230, 90)); return im
    line = lambda d, v, w, c, n=6: d.line([v.px(p[0], p[2]) for p in w], fill=c, width=n)
    def dot(d, v, p, n, c, text="", dx=18, dy=-12):
        x, y = v.px(p[0], p[2]); d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=c, outline=(0, 0, 0)); d.text((x - 6, y - 12), n, font=f, fill=(0, 0, 0)); LM.draw_text(d, (x + dx, y + dy), text, f, fill=c)
    def man(d, v, p, yaw, text, dx=20, dy=8, c=RED):
        LM.draw_char(d, v, p, yaw, c, r=12); x, y = v.px(p[0], p[2]); LM.draw_text(d, (x + dx, y + dy), text, f)
    def rounds(d, v):
        line(d, v, [R.WAY_STAIRS[0]] + R.WAY_STAIRS[2], ORANGE, 4); man(d, v, R.WAY_STAIRS[0], R.WAY_STAIRS[1], "stairs guard's post"); man(d, v, R.WAY_STAIRS[2][-1], 0, "he looks round here, %d s" % R.WAY_STAIRS[5], c=ORANGE)
    def draw_in(d, v):
        rounds(d, v); line(d, v, in_, BLUE); line(d, v, P.WAY + P.INSIDE, BLUE); man(d, v, R.TALK_A, 340, "door guard", 16, 6); man(d, v, R.TALK_B, 160, "new man", 16, -26)
        c = (1408., -600., 2546.); line(d, v, [P.HIDE, c], YELLOW, 4); dot(d, v, c, "c", YELLOW, "coin", -30, 18)
        dot(d, v, Q.STAIRS, "2", BLUE, "wait on the stairs", -190, -40); dot(d, v, P.WAIT, "3", BLUE, "wait in the corner", 10, 16); dot(d, v, cell, "4", BLUE, "Smith", -80, -8)
    def draw_out(d, v):
        rounds(d, v); line(d, v, out, GREEN); man(d, v, R.EMPTY, 0, "door guard: no post any more", -60, -44); man(d, v, (1300., 0, 2400.), 270, "the other man, on his round", 0, 18)
        dot(d, v, cell, "5", GREEN, "wait with the door shut", -10, 20); dot(d, v, Q.STAIRS, "6", GREEN, "wait on the stairs", -190, -40)
    def draw_hall(d, v):
        line(d, v, [R.WAY_HALL[0]] + R.WAY_HALL[2], ORANGE, 4); man(d, v, R.WAY_HALL[0], 240, "guard at the stairs' door", -120, -44); man(d, v, R.WAY_HALL[2][-1], 270, "looks round here", -60, 16, ORANGE); man(d, v, (2701., 0, 2540.), 180, "hall guard", -40, 18)
        line(d, v, down[:next(i for i, p in enumerate(down) if p[1] < -5) + 6], BLUE); dot(d, v, Q.HALL, "1", BLUE, "start, and 7 = back", -200, 10)
    a, b = panel(low, "IN", draw_in, .0165), panel(low, "OUT, after Smith has fled", draw_out, .0165); h = panel(hall, "The hall above the stairs", draw_hall, .0165)
    W = a.width + b.width + 20; im = Image.new("RGB", (W, a.height + max(h.height, 640) + 30), (14, 18, 22)); im.paste(a, (0, 0)); im.paste(b, (a.width + 20, 0)); im.paste(h, (0, a.height + 20)); d = ImageDraw.Draw(im); x, y = h.width + 40, a.height + 24
    d.text((x, y), "Below: listen for the code phrase. When it has been answered, go.", font=big, fill=(255, 230, 90)); y += 50
    for n, c, s in (("1", BLUE, "Hall: the guard at the door walks off once a minute. 47 slips through behind his back."),
                    ("2", BLUE, "Stairs: nobody looks here. After the answer the stairs guard walks off: 8.6 s to set off in."),
                    ("3", BLUE, "Corner by Smith's door: nobody looks here. At the next talk throw the coin past both men, then go in."),
                    ("4", BLUE, "Smith is freed and runs alone; every guard who sees him shoots at him. He does not wait for 47."),
                    ("5", GREEN, "47 stays inside, door shut. Nobody keeps an empty cell: after the next answer he walks out, 12 s to set off in."),
                    ("6", GREEN, "Stairs: wait until the guard upstairs walks off again."), ("7", GREEN, "Hall: back among the guests, where the suit is allowed.")):
        d.ellipse([x, y, x + 30, y + 30], fill=c); d.text((x + 9, y + 3), n, font=f, fill=(0, 0, 0)); d.text((x + 44, y + 4), s, font=f, fill=(235, 235, 235)); y += 42
    y += 14; X = x + 190; w = (W - X - 40) / 64.0; t = lambda s: X + s * w; ov = Q.answer(); so = R.WAY_STAIRS[4]; sl = P.length([R.WAY_STAIRS[0]] + R.WAY_STAIRS[2]) / P.WALK * 2 + R.WAY_STAIRS[5]
    ho = R.WAY_HALL[4]; hl = P.length([R.WAY_HALL[0]] + R.WAY_HALL[2]) / P.WALK * 2 + R.WAY_HALL[5]
    for lab, bars in (("code phrase", [(0, 3.9, "", (120, 90, 50)), (3.9, ov, "talk", (200, 70, 50))]), ("stairs guard", [(ov + so, ov + so + sl, "away from his post", (60, 140, 80))]), ("guard upstairs", [(ov + ho, 64, "away", (60, 140, 80))]),
                      ("47 may set off", [(ov, ov + 8.6, "2 to 3, 5 to 6", (50, 150, 180)), (ov + 40.3, ov + 51, "1 to 2, 6 to 7", (50, 150, 180))])):
        d.text((x, y + 6), lab, font=f, fill=(230, 230, 230))
        for s0, s1, s, c in bars: d.rectangle([t(s0), y, t(s1), y + 34], fill=c); d.text((t(s0) + 6, y + 5), s, font=f, fill=(255, 255, 255))
        y += 42
    for s in range(0, 64, 10): d.text((t(s), y), "%d s" % s, font=f, fill=(160, 160, 160))
    d.text((x, y + 34), "Worked out from the level's own walls and floors. Not played yet.", font=f, fill=(170, 170, 170)); im.save(sys.argv[1], quality=88); print(sys.argv[1], im.size, os.path.getsize(sys.argv[1]) // 1000, "kB")


if __name__ == "__main__": main()
