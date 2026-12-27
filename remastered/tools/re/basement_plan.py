"""The plan picture of basement_shift.py: the hallway from above, before and after the coin, and the timing. No game."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
from PIL import Image, ImageDraw
import levelmap as LM, basement_sight as BS, rr_basement_shift as R

CROP = (850, 2080, 2600, 3230)


def far(si, eye, a):
    """How far a level look from `eye` in direction a gets (cm)."""
    d = np.array([math.sin(math.radians(a)), 0, math.cos(math.radians(a))]) * 3000; p = np.cross(d, si.e2); det = (si.e1 * p).sum(1)
    ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = eye - si.a; u = (s * p).sum(1) * inv; q = np.cross(s, si.e1)
    v = (q @ d) * inv; t = (si.e2 * q).sum(1) * inv; h = t[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3) & (t < 1)]
    return 3000 * (h.min() if len(h) else 1)


def draw(out, si, n):
    import basement_shift as P
    m = LM.Map("C1_4", crop=CROP, floor=-620, cut=-330, mpp=0.0125, use_zones=False, use_pf=False); v = m.view
    base = LM.base_image(v, m.G, m.walls, m.cover, m.water, None).convert("RGBA"); f, big = LM.font(20, True), LM.font(30, True)
    coin = n["coin"]; ims = []
    for title, ya, yb, way in (("1  They talk: the new man sees the door and the hallway past his mate", BS.az(R.TALK_A, R.TALK_B), BS.az(R.TALK_B, R.TALK_A), False),
                               ("2  The coin has landed: both backs to the door for %.1f s" % (R.LOOK - P.TURN), BS.az(R.TALK_A, coin), BS.az(R.TALK_B, coin), True)):
        img = base.copy(); ov = Image.new("RGBA", img.size); d = ImageDraw.Draw(ov)
        ma, mb = (P.stepped(R.TALK_A, coin), P.stepped(R.TALK_B, coin)) if way else (R.TALK_A, R.TALK_B)
        for (pos, yaw) in ((ma, ya), (mb, yb)):
            eye = np.array([pos[0], pos[1] + BS.EYE, pos[2]]); pts = [v.px(pos[0], pos[2])]
            for a in np.arange(yaw - 70, yaw + 70.1, 1.0):
                r = far(si, eye, a); pts.append(v.px(pos[0] + r * math.sin(math.radians(a)), pos[2] + r * math.cos(math.radians(a))))
            d.polygon(pts, fill=(255, 60, 40, 70), outline=(230, 30, 20, 255))
        img = Image.alpha_composite(img, ov); d = ImageDraw.Draw(img)
        d.line([v.px(1800, 2245), v.px(1900, 2245)], fill=(255, 200, 40), width=8); LM.draw_text(d, v.px(1775, 2215), "Smith's door", f, fill=(255, 200, 40))
        d.line([v.px(R.POST[0], R.POST[2]), v.px(R.TALK_A[0], R.TALK_A[2])], fill=(255, 150, 60), width=3)
        d.line([v.px(p[0], p[2]) for p in P.VIA_ON], fill=(255, 150, 60), width=3)
        LM.draw_char(d, v, ma, ya, (255, 90, 60), r=13); LM.draw_char(d, v, mb, yb, (255, 90, 60), r=13)
        LM.draw_text(d, v.px(ma[0] + 25, ma[2] + 40), "door guard", f); LM.draw_text(d, v.px(mb[0] - 160, mb[2] + 45), "new man", f)
        x, y = v.px(R.POST[0], R.POST[2]); d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(255, 150, 60), width=3); LM.draw_text(d, (x + 14, y - 24), "his post", f)
        if way:
            d.line([v.px(p[0], p[2]) for p in P.WAY + P.INSIDE], fill=(70, 230, 255), width=6); x, y = v.px(coin[0], coin[2])
            q = n["path"]; stop = int(np.argmax(np.abs(np.diff(q, axis=0)).sum(1) < 1e-6)) or len(q) - 1
            d.line([v.px(P.HIDE[0], P.HIDE[2])] + [v.px(p[0], p[2]) for p in q[:stop + 1]], fill=(255, 220, 40), width=5)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 220, 40), outline=(0, 0, 0)); LM.draw_text(d, (x - 120, y + 14), "coin lands", f, fill=(255, 220, 40))
        x, y = v.px(P.HIDE[0], P.HIDE[2]); d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(70, 230, 255), outline=(0, 0, 0)); LM.draw_text(d, (x + 20, y - 10), "47: niche", f, fill=(70, 230, 255))
        LM.draw_text(d, (14, 10), title, big, fill=(255, 230, 90)); ims.append(img.convert("RGB"))
    W = ims[0].width; H = ims[0].height; im = Image.new("RGB", (W * 2 + 20, H + 330), (14, 18, 22)); im.paste(ims[0], (0, 0)); im.paste(ims[1], (W + 20, 0)); d = ImageDraw.Draw(im)
    d.text((14, H + 290), "Yellow: the coin's real path (coin.rs), out of the niche mouth past both men. It is heard where it first touches the ground.", font=f, fill=(255, 220, 40))
    X0, Y0, cw, chh = 2330, H + 62, 31, 12; d.text((X0 - 100, H + 14), "Aim (degrees) and how long the key is held: green works", font=f, fill=(230, 230, 230))
    for i, row in enumerate(n["marks"]):
        for j, m in enumerate(row): d.rectangle([X0 + j * cw, Y0 + i * chh, X0 + (j + 1) * cw - 2, Y0 + (i + 1) * chh - 2], fill=(70, 200, 90) if m == "#" else (90, 70, 40) if m == "b" else (110, 40, 36))
        if i % 5 == 0: d.text((X0 - 50, Y0 + i * chh - 7), "%d" % P.AIMS[i], font=f, fill=(180, 180, 180))
    for j in range(0, len(P.HOLDS), 4): d.text((X0 + j * cw, Y0 + 16 * chh + 4), "%.2f s" % P.HOLDS[j], font=f, fill=(180, 180, 180))
    t2, t4 = n["talk"]; c = t2 + 2.0; go = c + P.TURN; end = c + R.LOOK; x = lambda t: 330 + t * 74.0; y0 = H + 60
    rows = [("The change, no coin", [(0, t2, "walk up", (150, 110, 60)), (t2, t4, "the code phrase and the answer", (200, 70, 50)), (t4, t4 + 4, "new man to the door", (150, 110, 60))]),
            ("With the coin at %.1f s" % c, [(0, t2, "walk up", (150, 110, 60)), (t2, c, "talk", (200, 70, 50)), (c, go, "", (120, 120, 120)), (go, end, "both look away, %.1f s" % (end - go), (60, 140, 80)), (end, end + P.TURN + R.SAY + .5, "the answer", (200, 70, 50))]),
            ("47", [(go, go + n["way"], "sneaks", (50, 150, 180)), (go + n["way"], go + P.NEED, "door, in, shut", (40, 110, 150)), (go + P.NEED, end, "%.1f s to spare" % n["margin"], (70, 70, 80))])]
    for i, (lab, bars) in enumerate(rows):
        y = y0 + i * 66; d.text((14, y + 8), lab, font=f, fill=(230, 230, 230))
        for a, b, s, col in bars: d.rectangle([x(a), y, x(b), y + 44], fill=col, outline=(14, 18, 22)); d.text((x(a) + 6, y + 10), s, font=f, fill=(255, 255, 255))
    for t in range(0, 26, 2): d.text((x(t), y0 + 3 * 66), "%d s" % t, font=f, fill=(160, 160, 160))
    d.text((14, H + 14), "Seconds since the new man sets off (worked out, not yet played). Grey = they turn (%.1f s, a guess). Red = what a guard sees." % P.TURN, font=f, fill=(200, 200, 200))
    im.save(out, quality=88); print(out, im.size)
