"""A film from above of 47's garrote in Lee Hong's office (mansion_garrote.py's plan), in real time. No game.

    python tools/re/garrote_film.py REC.json OUT.mp4 [--still SEC,SEC --out DIR] [--jobs 8]

REC = a recording with Lee Hong on the guards' clock (mansion_garrote.new_rec's, or the game's). The same map, view cones
and encoder as guard_film.py; the top floor only.
"""
import ctypes, json, math, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [HERE, TOOLS]
import cv2
import numpy as np
from PIL import Image, ImageDraw
import guard_film as GF, levelmap as LM, mansion_garrote as G, mansion_route as MR, rr_mansion_patrols as R

W, H, FPS = GF.W, GF.H, GF.FPS
CROP, CPP, MX, MY = (-640, 11200, 600, 12800), 1.18, 14, 70
GREY = (150, 155, 165)


class Garrote:
    def __init__(self, path):
        rec = json.load(open(path)); si = MR.Sight(); q = self.q = G.Plan(rec, si); x = q.walk("lift", si, after=100.0); r = x["round"]; self.T = q.T; T = q.T
        t_in = T[int(np.argmax(x["legs"][1][1] > 0))]; t_app = T[int(np.argmax(x["legs"][2][1] > 0))]; t_wire = t_app + q.d_app; t_grab = t_wire + G.WIRE; t_drag = t_grab + G.GRAB; t_away = t_drag + q.d_drag
        go, idx = q.leave(t_away + 0.6); t_on = go + q.d_out; self.r0 = t_in // R.PERIOD * R.PERIOD; self.start, self.end = t_in - 6, t_on + 4
        def at(p, d, t0): return lambda t: tuple(np.array([np.interp((t - t0) / d, np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)]))
        W0, S0, E0 = (lambda p: (lambda t: tuple(p)))(G.WAIT), (lambda t: tuple(G.STRIKE)), (lambda t: tuple(G.SPOT47)); drag = at(q.p_drag, q.d_drag, t_drag)
        spare = lambda w: "%.0f s to choose from" % math.floor(w[1] - w[0])
        self.steps = [(self.start, "Waits on the upper stairs", "nobody ever looks there", lambda t: tuple(MR.ON_STAIRS)), (t_in, "Sneaks to the office", spare(r["in"]) + "; the guards look away", at(q.p_in, q.d_in, t_in)),
                      (t_in + q.d_in, "Waits to the right of the door", "Lee Hong walks past, 2 m away, and never sees him", W0), (t_app, "Comes up behind Lee Hong", spare(r["strike"]) + " while he looks out", at(q.p_app, q.d_app, t_app)),
                      (t_wire, "Garrotes him", "nobody within 6 m, nobody can see it", S0), (t_grab, "Drags the body to the east wall", "no guard ever looks there", lambda t: drag(max(t, t_drag))),
                      (t_away, "Lets go", "", E0), (go, "Sneaks back to the stairs", "%.0f s to spare; or 38 s in the next round" % math.floor(r["at once"]), at(q.p_out, q.d_out, go)), (t_on, "Out", "down to the lift when the lobby is clear", lambda t: tuple(MR.ON_STAIRS))]
        self.dead = t_wire; lee = np.array(R.LEE["way"][-1]); off = lee - np.array(G.STRIKE); self.t_drag, self.t_away = t_drag, t_away
        self.body = lambda t: np.array(drag(min(max(t, t_drag), t_away))) + off * 0.8 if t > t_drag else lee
        seen = [n for n in rec[0]["g"] if n != "LeeHong" and rec[0]["g"][n][1] > 520]; sc = GF.SCENES["C1_4"]; rec = [a for a in rec if a["t"] < self.end + 90]; Tm = np.array([a["t"] for a in rec])
        self.men = [GF.Man(n, rec, Tm, sc) for n in seen + ["LeeHong"]]
        m = LM.Map("C1_4", crop=CROP, floor=660, cut=960, mpp=CPP / 100, use_zones=False); self.v = m.view; self.blk = m.blockers() | np.isnan(m.G)
        a = np.asarray(LM.base_image(self.v, m.G, m.walls, m.cover, None, None)).astype(float); dark = a.sum(2) < 200; g = a.mean(2, keepdims=True)
        a = np.where(dark[..., None], a, (a * 0.35 + g * 0.65) * 0.56 + [4, 8, 14]).clip(0, 255).astype(np.uint8)
        im = Image.new("RGB", (W, H), GF.INK); im.paste(Image.fromarray(a), (MX, MY)); d = ImageDraw.Draw(im); d.text((16, 14), "47 beside Lee Hong's office door", font=LM.font(38, True), fill=(255, 255, 255))
        for t, x, z in (("OFFICE", -330, 12330), ("SUN ROOM", -420, 12110), ("BEDROOM", 430, 12770), ("LIVING ROOM", 60, 11640), ("STAIRS", -60, 11265)): LM.draw_text(d, self.px(x, z), t, LM.font(22, True), fill=(190, 196, 206), outline=GF.INK, anchor="mm")
        for p, c in ((q.p_in, GF.CYAN), (q.p_out, GF.GREEN)):
            for u in p[::3]: a0, b0 = self.px(u[0], u[2]); o = 0 if c == GF.CYAN else 5; d.ellipse([a0 + o - 2, b0 + o - 2, a0 + o + 2, b0 + o + 2], fill=c)
        d.text((1096, 860), "Worked out from a game recording, not played yet.", font=LM.font(23), fill=(170, 176, 186)); d.text((1096, 890), "New for this: Lee Hong stops at both windows.", font=LM.font(23), fill=(170, 176, 186)); self.base = np.asarray(im)

    def px(self, x, z): a, b = self.v.px(x, z); return a + MX, b + MY
    def frames(self): return int((self.end - self.start) * FPS)

    def draw(self, i):
        t = self.start + i / FPS; a = self.base.copy(); k = max(j for j, s in enumerate(self.steps) if s[0] <= t + 1e-6); me = self.steps[k][3](t); st = []
        for m in self.men:
            p, yaw = m.at(t); boss = m.name == "LeeHong"
            if boss and t >= self.dead: p = self.body(t); st.append((m.name, *self.px(p[0], p[2]), None, GREY, "Lee Hong", "the garrote" if t < self.steps[5][0] else "dead")); continue
            ph = t % R.PERIOD; tx = m.text(t)
            if boss: tx = "looks out of the window" if p[0] < -440 and (p[2] > 12500 or abs(p[2] - 12000) < 40) and not m.mv[min(len(m.T) - 1, int(np.searchsorted(m.T, t)))] else "walks to his office" if R.LEE["sun_until"] <= ph < 50 else tx
            st.append((m.name, *self.px(p[0], p[2]), yaw, GF.BLUE if boss else GF.ORANGE, "Lee Hong" if boss else m.label(), tx))
        for col in (GF.ORANGE, GF.BLUE):
            mask = np.zeros((self.v.h, self.v.w), np.uint8)
            for s in st:
                if s[4] != col: continue
                one = np.zeros_like(mask); cv2.fillPoly(one, [np.round(GF.view_poly(self.blk, s[1] - MX, s[2] - MY, s[3], GF.RANGE / CPP) * 16).astype(np.int32)], 105, cv2.LINE_AA, 4); mask = np.maximum(mask, one)
            al = mask[..., None].astype(np.uint16); sub = a[MY:MY + self.v.h, MX:MX + self.v.w]; sub[:] = ((sub * (255 - al) + np.array(col, np.uint16) * al) // 255).astype(np.uint8)
        ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); st.append(("47", *self.px(me[0], me[2]), None, GF.CYAN, "47", self.steps[k][1][0].lower() + self.steps[k][1][1:]))
        for key, x, y, yaw, col, _, _ in st:
            r = 15 if key == "47" else 13
            if yaw is not None:
                q = math.radians(yaw); f = lambda s, u: (2 * (x + math.sin(q + u) * s), 2 * (y - math.cos(q + u) * s)); d.polygon([f(29, 0), f(14, 1.0), f(14, -1.0)], fill=col + (255,), outline=(0, 0, 0, 255))
            d.ellipse([2 * v for v in (x - r, y - r, x + r, y + r)], fill=col + (255,), outline=(255, 255, 255, 255) if key == "47" else (0, 0, 0, 255), width=5)
            if col == GREY and t >= self.steps[5][0]: d.line([2 * (x - 7), 2 * (y - 7), 2 * (x + 7), 2 * (y + 7)], fill=(0, 0, 0, 255), width=6); d.line([2 * (x - 7), 2 * (y + 7), 2 * (x + 7), 2 * (y - 7)], fill=(0, 0, 0, 255), width=6)
        c = (1500 * 2, 1130 * 2); ph = t % R.PERIOD; A = lambda s: s / R.PERIOD * 360 - 90; box = lambda r: [c[0] - r, c[1] - r, c[0] + r, c[1] + r]; w = self.q.t
        d.ellipse(box(330), outline=(58, 63, 74, 255), width=36); d.arc(box(330), A(w["at the window"]), A(w["leaves the window"]), fill=GF.BLUE + (255,), width=36); d.ellipse(box(280), outline=(58, 63, 74, 255), width=36); d.arc(box(280), A(14), A(64), fill=GF.ORANGE + (255,), width=36)
        an = math.radians(A(ph)); d.line([c[0] + math.cos(an) * 130, c[1] + math.sin(an) * 130, c[0] + math.cos(an) * 345, c[1] + math.sin(an) * 345], fill=(255, 255, 255, 255), width=10)
        ov = ov.resize((W, H), Image.BILINEAR); im = Image.fromarray(a); im.paste(ov, (0, 0), ov); d = ImageDraw.Draw(im); f1, f2 = LM.font(24, True), LM.font(21); done = []
        for key, x, y, yaw, col, nm, tx in sorted(st, key=lambda s: (s[0] != "47", s[0] != "LeeHong")):
            wd = max(d.textlength(nm, font=f1), d.textlength(tx, font=f2)) + 16; best = None
            for u, (dx, dy) in enumerate(((22, 14), (-wd / 2, -84), (-22 - wd, 14), (22, -70), (-wd / 2, 26), (-22 - wd, -70), (22, 80), (-wd / 2, 90)) if key != "LeeHong" else ((-wd / 2, -84), (-22 - wd, -70), (22, -70), (-22 - wd, 14), (-wd / 2, 26), (22, 14))):
                b = [min(max(MX, x + dx), MX + self.v.w - wd), min(max(MY, y + dy), MY + self.v.h - 56)]; b += [b[0] + wd, b[1] + 56]
                over = sum(max(0, min(b[2], o[2]) - max(b[0], o[0])) * max(0, min(b[3], o[3]) - max(b[1], o[1])) for o in done + [(s[1] - 16, s[2] - 16, s[1] + 16, s[2] + 16) for s in st]); 
                if best is None or over + u < best[0]: best = (over + u, b)
            b = best[1]; done.append(b); d.rounded_rectangle(b, 7, fill=GF.INK, outline=GF.CYAN if key == "47" else None, width=2); d.text((b[0] + 8, b[1] + 3), nm, font=f1, fill=col if key in ("47", "LeeHong") else (255, 255, 255)); d.text((b[0] + 8, b[1] + 29), tx, font=f2, fill=(222, 226, 232))
        x0, y0 = 1096, 84
        for j, (t0, a1, b1, _) in enumerate([s for s in self.steps if s[1] != "Lets go"]):
            kk = [s[1] for s in self.steps].index(a1); on = kk == k or (a1.startswith("Drags") and self.steps[k][1] == "Lets go"); past = t0 < t and not on; col = GF.CYAN if on else (120, 200, 140) if past else (150, 156, 166)
            if on: d.rounded_rectangle([x0 - 8, y0 - 8, 1904, y0 + 68], 10, fill=(38, 46, 58))
            d.text((x0 + 4, y0), "%d" % (j + 1), font=LM.font(30, True), fill=col); d.text((x0 + 44, y0), a1, font=LM.font(28, True), fill=(255, 255, 255) if on else col); d.text((x0 + 44, y0 + 35), b1, font=LM.font(22), fill=(200, 206, 216) if on else (130, 136, 146))
            s = "%d s" % round(t0 % R.PERIOD); d.text((1894, y0 + 2), s if j else "", font=LM.font(26, True), fill=col, anchor="ra"); y0 += 84
        d.text((1500, 1122), "%d s" % ph, font=LM.font(40, True), fill=(255, 255, 255), anchor="mm"); d.text((1500, 1156), "of the 80 s round", font=LM.font(18), fill=(190, 196, 206), anchor="mm")
        for y, col, tx in ((1330, GF.BLUE, "Lee Hong at the office window"), (1362, GF.ORANGE, "the guards upstairs look away")): d.rounded_rectangle([1330, y, 1350, y + 20], 4, fill=col); d.text((1360, y - 4), tx, font=LM.font(23), fill=(235, 235, 235))
        return im


def init(path): GF.FILM = Garrote(path); cv2.setNumThreads(1)


def main():
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
    if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)          # below normal; the helpers inherit it
    init(a[1]); n = GF.FILM.frames(); print("%.0f s, %d frames; steps:" % (n / FPS, n), ", ".join("%s %.1f" % (s[1], s[0] - GF.FILM.r0) for s in GF.FILM.steps))
    if "--still" in a:
        for s in opt("--still", "").split(","): p = os.path.join(opt("--out", "."), "garrote_%s.png" % s); GF.FILM.draw(int(float(s) * FPS)).save(p); print(p)
        return
    step = 5 * FPS; tmp = a[2] + ".parts"; os.makedirs(tmp, exist_ok=True); jobs = [(i, min(n, i + step), os.path.join(tmp, "%04d.mp4" % i)) for i in range(0, n, step)]
    with mp.Pool(opt("--jobs", 8), init, (a[1],)) as pool: parts = pool.map(GF._part, jobs, 1)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.basename(p) for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", lst, "-c", "copy", "-movflags", "+faststart", a[2]], check=True)
    for p in parts + [lst]: os.remove(p)
    os.rmdir(tmp); print(a[2], "%.0f s, %.1f MB" % (n / FPS, os.path.getsize(a[2]) / 1e6))


if __name__ == "__main__": main()
