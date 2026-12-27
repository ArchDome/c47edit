"""A bird's eye film of guards on their rounds, from a recording (mansion_watch.py's format). No game.

    python tools/re/guard_film.py REC.json OUT.mp4 [--from 160] [--rounds 2] [--speed 2] [--still SEC,SEC,... --out DIR]

Every man: dot, facing, view cone clipped by the map's walls, his path, his name and what he is doing right now. Red =
a point of the way in is in his view (`way`, with the engine's own sight from mansion_route.py), orange = not. In the
last round 47's planned way is drawn as a moving dot. --still writes single frames (film seconds) instead of the film.

Another level: add an entry to SCENES (the panels to draw, the men's names and texts) and, if 47 shall walk, a function
that returns his track. Everything else (when a man walks, how long he still stands) is read off the recording.
"""
import ctypes, json, math, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [HERE, TOOLS]
import cv2
import numpy as np
from PIL import Image, ImageDraw
import levelmap as LM

W, H, FPS = 1920, 1440, 30
RED, ORANGE, BLUE, GREEN, CYAN, INK = (255, 70, 55), (255, 170, 50), (95, 170, 255), (80, 215, 120), (70, 230, 255), (20, 22, 27)
FOV, RANGE = 140, 3000


# ------------------------------------------------------------------ C1_4, Lee Hong's mansion
def _lee(p):
    x, z = p[0], p[2]
    return "the bedroom" if z > 12490 and x > -40 else "his office" if z > 12330 and x < -40 else "the sun room" if x < -270 else "the living room"


def _hall(p): return "the far end of the hall" if p[2] > 11600 else "the front of the hall"


# recording name: (name on the map, panel or None = by height, on the way out, at the far spot, on the way back, at his post)
C14_MEN = {
    "Lobby2": ("Lobby 2", "walks to the bathroom", "in the bathroom", "walks back to the lobby", "watches the lobby"),
    "Lobby3": ("Lobby 3", "walks to the training hall", "in the training hall", "walks back to the lobby", "watches the lobby"),
    "StairsDown": ("Foot of the stairs", "walks to the side room", "faces the side room wall", "walks back to the stairs", "guards the stairs"),
    "PanicStairs": ("Stairs", "walks down off the stairs", "looks out of the window", "walks back up the stairs", "guards the landing"),
    "PanicLobby1": ("Lobby 1", "walks to the corner window", "looks out of the window", "walks back to the lobby", "watches the lobby"),
    "Entrance": ("Entrance guard*", "walks up the hall", "looks up the hall", "walks back to the entrance", "watches the entrance"),
    "PanicEntrancePtrl": ("Entrance patrol", "walks to the west end", "at the west end", "walks back east", "at the east end"),
    "OutEntranceLeft": ("Door, left", "steps aside", "looks along the house", "steps back", "watches the garden"),
    "OutEntranceRight": ("Door, right", "steps aside", "looks along the house", "steps back", "watches the garden"),
    "StairsUp": ("Top of the stairs", "walks to the dining table", "looks out of the window", "walks back to the stairs", "guards the stairs"),
    "PanicLivingRoom": ("Living room", "walks to the bedroom", "in the bedroom", "walks back", "watches the living room"),
    "PanicLivingBalcony": ("Balcony", "walks to the corner", "looks out to sea", "walks back to the door", "watches the door"),
    "HallwayPtrl": ("Hall patrol", _hall), "LeeHong": ("Lee Hong", _lee),
}


def _dock(p):
    return "near end" if p[2] < 11300 else "lift end" if p[2] > 11750 else "middle"


C14_DOCK = {"near end": ("walks to the near end", "looks out to sea"), "lift end": ("walks towards the lift", "looks out to sea"),
            "middle": ("walks to the middle", "looks under the house")}


def c14_rocks(img, view):
    """The rocks of branch garden-route (rr_garden_route.py), the house's legs and the dock, drawn over the sea."""
    import importlib.util
    path = [p for p in (os.path.join(TOOLS, "rr_garden_route.py"), os.path.join(TOOLS, "..", "..", "garden-route", "tools", "rr_garden_route.py")) if os.path.exists(p)][0]
    s = importlib.util.spec_from_file_location("rr_garden_route", path); G = importlib.util.module_from_spec(s); s.loader.exec_module(G)
    a = np.asarray(img).copy(); sea = (a.sum(2) < 120); a[sea] = (27, 52, 74); img = Image.fromarray(a)
    big = img.resize((img.width * 3, img.height * 3), Image.LANCZOS); d = ImageDraw.Draw(big); P = lambda x, z: tuple(3 * v for v in view.px(x, z))
    d.rectangle([*P(-960, 12830), *P(960, 10870)], outline=(70, 100, 125), width=5)                        # the house above
    for poly, _ in G.ROCKS.values(): d.polygon([P(*p) for p in poly], fill=(118, 106, 88), outline=(170, 155, 130), width=4)
    for x, z in G.LEGS: d.rectangle([*P(x - 30, z + 30), *P(x + 30, z - 30)], fill=(15, 18, 22), outline=(120, 130, 140), width=3)
    return big.resize(img.size, Image.LANCZOS), G.LEGS


def c14_way():
    """Points that count as the way in: by the lift up to the office, and below the climb from the rocks to the dock's lift."""
    import mansion_route as MR
    up = MR.points(MR.way("lift"))
    dock = [(-1045, -580, 12050), (-1100, -580, 12090), (-960, -580, 12060), (-770, -640, 12200), (-770, -640, 11880), (-730, -640, 11640)]
    return up, np.vstack([up, np.array(dock, float)])


def c14_47(rec, T, seen, n, t0):
    """47's plan in the round that begins at t0: [(x, y, z, text)] per sample. Never in anybody's view (asserted)."""
    import mansion_route as MR
    pts, _ = c14_way(); p = MR.plan(T, seen[:, :n + 1], 0, n, 2, after=t0); assert p is not None, "no way in in this round"
    go, there = int(np.argmax(p > 0)), int(np.argmax(p == n)); assert not seen[np.arange(go, there + 1), p[go:there + 1]].any()
    met = there + int(np.argmax(seen[there:, n])); print("somebody sees the spot in the office from %.0f s on" % (T[met] - t0))      # Lee Hong comes in
    run = MR.running(pts); out = []
    for i in range(len(T)):
        k = p[i]; q = pts[k]; j = min(i + 3, len(T) - 1); still = p[j] == k and p[max(0, i - 3)] == k
        s = "waits in the lift" if i < go else ("in the office, Lee Hong is coming" if i < met else "face to face with Lee Hong") if i >= there else "waits until nobody looks" if still else \
            "runs across the living room" if run[k] else "sneaks up the stairs" if q[1] > 110 and q[1] < 699 else "sneaks into the office" if q[2] > 12380 else \
            "sneaks through the lobby" if q[1] < 200 else "sneaks to the living room"
        out.append((*q, s) if i < met + 25 else None)                                    # 5 s later his part is over
    print("47 sets off %.0f s into the round, in the office at %.0f s" % (T[go] - t0, T[there] - t0)); return out


SCENES = {"C1_4": dict(
    title="Lee Hong's mansion: how the guards walk now", period=80.0, men=C14_MEN, dock=("bridge", "Dock guard*", _dock, C14_DOCK), boss="LeeHong",
    # title, x y on the screen, world crop (x0, z0, x1, z1), cm per pixel, floor, cut, heights that belong to it[, title at the lower edge]
    panels=[("Ground floor", 14, 80, (-1230, 10560, 985, 13140), 2.08, 60, 420, (0, 520)),
            ("Top floor", 1096, 80, (-630, 11010, 590, 12830), 2.46, 660, 960, (520, 2000), "low"),
            ("Dock", 1096, 836, (-1650, 10880, 1165, 12605), 3.5, -585, -450, (-2000, 0))],
    under={2: c14_rocks}, way=c14_way, hero=c14_47,
    # dial: name, colour, the men who must be away from their posts
    gaps=[("Lobby guards away", ORANGE, ("Lobby2", "Lobby3", "PanicLobby1")), ("Stairs guards away", (190, 130, 255), ("PanicStairs", "StairsDown", "StairsUp")),
          ("Living room and balcony guards away", BLUE, ("PanicLivingRoom", "PanicLivingBalcony"))],
    signs=[(330, 11820, 2, "new rocks under the house"), (-1110, 12420, 2, "lift")],
    dial=(1602, 80, 288),
    notes=["Recorded in the game: 12 guards and Lee Hong.   * Worked out, not filmed in the game yet: dock guard, entrance guard, 47's way."])}


# ------------------------------------------------------------------ reading the recording
def unwrap(a): return np.degrees(np.unwrap(np.radians(a)))


class Man:
    """One man's track, smooth, and what he is doing at any time."""
    def __init__(self, name, rec, T, scene):
        g = np.array([r["g"][name][:4] for r in rec], float); self.name = name; self.T = T
        self.p = g[:, :3]; ker = np.ones(3) / 3; a = unwrap(g[:, 3]); self.yaw = np.convolve(np.pad(a, 1, "edge"), ker, "valid")
        v = np.linalg.norm(np.diff(self.p[:, [0, 2]], axis=0, append=self.p[-1:, [0, 2]]), axis=1) / np.gradient(T); mv = v > 25
        for want, least in ((False, 4), (True, 4)):             # no blips: standing / walking for at least 0.8 s
            i = 0
            while i < len(mv):
                j = i
                while j < len(mv) and mv[j] == mv[i]: j += 1
                if mv[i] == want and j - i < least and i and j < len(mv): mv[i:j] = not want
                i = j
        self.mv = mv; self.scene = scene; self.post = self.p[0]
        self.next = np.full(len(T), len(T) - 1)                   # the sample where his present walk / stand ends
        for i in range(len(T) - 2, -1, -1): self.next[i] = self.next[i + 1] if mv[i + 1] == mv[i] else i + 1
    def at(self, t):
        return np.array([np.interp(t, self.T, self.p[:, k]) for k in range(3)]), float(np.interp(t, self.T, self.yaw))
    def away(self): return np.linalg.norm((self.p - self.post)[:, [0, 2]], axis=1) > 60
    def text(self, t):
        i = min(len(self.T) - 1, int(np.searchsorted(self.T, t))); e = self.next[i]; left = max(0, int(math.ceil(self.T[e] - t)))
        s = self.scene; sec = "" if self.mv[i] else ", %d s left" % left
        if self.name == s["dock"][0]:
            w, st = s["dock"][3][s["dock"][2](self.p[min(e + 1, len(self.p) - 1)] if self.mv[i] else self.p[i])]; return (w if self.mv[i] else st) + sec
        m = s["men"][self.name]
        if callable(m[1]):                                       # a walker without a post
            return ("walks to " + m[1](self.p[e]) if self.mv[i] else "in " + m[1](self.p[i])).replace("in the far", "at the far").replace("in the front", "at the front") + ("" if self.mv[i] or left < 2 else sec)
        far = lambda p: np.linalg.norm((p - self.post)[[0, 2]]) > 60
        if self.mv[i]: return m[2 - 1] if far(self.p[min(e + 1, len(self.p) - 1)]) else m[3]
        return (m[2] if far(self.p[i]) else m[4]) + sec
    def label(self): return self.scene["dock"][1] if self.name == self.scene["dock"][0] else self.scene["men"][self.name][0]


def view_poly(blk, x, y, yaw, rpx):
    """The view cone in pixels; rays at fixed angles (half a degree), so that its edges do not swim while he turns."""
    h, w = blk.shape; a0, a1 = yaw - FOV / 2, yaw + FOV / 2
    a = np.radians(np.r_[a0, np.arange(math.ceil(a0 * 2), math.floor(a1 * 2) + 1) / 2, a1]); r = np.arange(2.0, rpx, 1.0)
    px = (x + np.sin(a)[:, None] * r); py = (y - np.cos(a)[:, None] * r); ix, iy = px.astype(int), py.astype(int)
    out = (ix < 0) | (iy < 0) | (ix >= w) | (iy >= h); stop = out | blk[np.clip(iy, 0, h - 1), np.clip(ix, 0, w - 1)]
    k = np.where(stop.any(1), stop.argmax(1), len(r) - 1); q = np.c_[x + np.sin(a) * r[k], y - np.cos(a) * r[k]]
    return np.vstack([[x, y], q])


# ------------------------------------------------------------------ the film
class Film:
    def __init__(self, tag, path, start, rounds, speed):
        s = self.s = SCENES[tag]; rec = json.load(open(path)); self.start, self.speed, self.P = start, speed, s["period"]; self.end = start + rounds * self.P
        self.rounds = rounds; rec = [r for r in rec if r["t"] < self.end + self.P]; T = self.T = np.array([r["t"] for r in rec])
        self.men = [Man(n, rec, T, s) for n in rec[0]["g"]]; self.panels = []
        for k, (title, x, y, crop, cpp, floor, cut, hs, *low) in enumerate(s["panels"]):
            m = LM.Map(tag, crop=crop, floor=floor, cut=cut, mpp=cpp / 100, use_zones=False); v = m.view; blk = m.blockers() | np.isnan(m.G)
            a = np.asarray(LM.base_image(v, m.G, m.walls, m.cover, None, None)).astype(float); dark = a.sum(2) < 200
            g = a.mean(2, keepdims=True); a = np.where(dark[..., None], a, (a * 0.35 + g * 0.65) * 0.56 + [4, 8, 14]); im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
            if k in s.get("under", {}):                          # open water: only the legs stand in the way of a view
                im, legs = s["under"][k](im, v); blk = np.zeros((v.h, v.w), bool)
                for lx, lz in legs: (x0, y0), (x1, y1) = v.px(lx - 30, lz + 30), v.px(lx + 30, lz - 30); blk[max(0, int(y0)):max(0, int(y1) + 1), max(0, int(x0)):max(0, int(x1) + 1)] = True
            self.panels.append(dict(title=title, x=x, y=y, v=v, blk=blk, im=im, hs=hs, low=bool(low)))
        import mansion_route as MR
        up, allp = s["way"](); self.n = len(up) - 1; self.wayp = up; _, seen, by = MR.seen_table(rec, allp, MR.Sight())
        # the living room is crossed at a run: there a man within 2 m notices him whichever way he faces
        room = seen.copy(); run = np.r_[MR.running(up), np.zeros(len(allp) - len(up), bool)]
        for r_i, r in enumerate(rec):
            for g in r["g"].values():
                d = allp - np.array(g[:3]); room[r_i] |= run & (np.hypot(d[:, 0], d[:, 2]) < 200) & (np.abs(d[:, 1]) < 200)
        ker = np.ones(5, bool); self.red = {n: np.convolve(by[n].any(1), ker, "same") if n in by else np.zeros(len(T), bool) for n in rec[0]["g"]}
        self.hero0 = self.end - self.P; self.hero = s["hero"](rec, T, room, self.n, self.hero0) if s.get("hero") else None
        slack = room[:, :self.n + 1].copy(); raw = slack.copy()
        for q in range(1, 4): slack[q:] |= raw[:-q]; slack[:-q] |= raw[q:]
        self.starts = MR.windows(T, MR.reach(slack, 0, self.n, 2)[1][:, 0])
        aw = {m.name: m.away() for m in self.men}
        self.gaps = [(lab, col, MR.windows(T, np.all([aw[n] for n in who], 0))) for lab, col, who in s["gaps"]]
        self.base = self.still_layer(); self.place_labels()

    def where(self, y): return [k for k, p in enumerate(self.panels) if p["hs"][0] <= y < p["hs"][1]][0]
    def scr(self, k, x, z): p = self.panels[k]; a, b = p["v"].px(x, z); return a + p["x"], b + p["y"]

    def still_layer(self):
        """Everything that never moves: maps, paths, the way in, headings, the legend."""
        im = Image.new("RGB", (W, H), INK); f = LM.font(28, True)
        for p in self.panels: im.paste(p["im"], (p["x"], p["y"]))
        big = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(big); k0 = (self.T >= self.start) & (self.T <= self.end)
        for m in self.men:                                       # the paths
            for k in range(len(self.panels)):
                q = [tuple(2 * c for c in self.scr(k, a[0], a[2])) for a in m.p[k0] if self.where(a[1]) == k]
                if len(q) > 1: d.line(q, fill=(235, 225, 190, 120), width=4, joint="curve")
        L = 0.0; last = None                                     # 47's way, dotted
        for a, b in zip(self.wayp, self.wayp[1:]):
            L += math.dist(a, b)
            if last is None or L - last >= 34:
                last = L; x, y = self.scr(self.where(a[1]), a[0], a[2]); d.ellipse([2 * x - 6, 2 * y - 6, 2 * x + 6, 2 * y + 6], fill=CYAN + (230,))
        im.paste(big.resize((W, H), Image.LANCZOS), (0, 0), big.resize((W, H), Image.LANCZOS)); d = ImageDraw.Draw(im)
        for p in self.panels:
            w = d.textlength(p["title"], font=f); y = p["y"] + (p["v"].h - 52 if p["low"] else 0); d.rounded_rectangle([p["x"] + 6, y + 6, p["x"] + w + 26, y + 46], 8, fill=INK); d.text((p["x"] + 16, y + 9), p["title"], font=f, fill=(255, 220, 90))
        for x, z, k, t in self.s.get("signs", ()): a, b = self.scr(k, x, z); LM.draw_text(d, (a, b), t, LM.font(24, True), fill=(225, 205, 165), outline=INK, anchor="mm")
        d.text((16, 18), self.s["title"], font=LM.font(38, True), fill=(255, 255, 255))
        x = 16; y = 1350; f = LM.font(26)
        for col, t in ((RED, "he can see the way in"), (ORANGE, "he can't"), (CYAN, "47 and his quiet way in, from the lift to the office")):
            d.ellipse([x, y, x + 24, y + 24], fill=col); d.text((x + 34, y - 3), t, font=f, fill=(235, 235, 235)); x += 34 + d.textlength(t, font=f) + 44
        for i, t in enumerate(self.s["notes"]): d.text((16, 1394 + 30 * i), t, font=LM.font(24), fill=(170, 176, 186))
        return np.asarray(im)

    def frame_time(self, i): return min(self.end - 0.01, self.start + i / FPS * self.speed)
    def frames(self): return int(self.rounds * self.P / self.speed * FPS)

    def state(self, t):
        """[(key, panel, x, y, yaw, colour, name, text)] of everybody at t."""
        i = min(len(self.T) - 1, int(np.searchsorted(self.T, t))); out = []
        for m in self.men:
            p, yaw = m.at(t); k = self.where(p[1]); red = bool(self.red[m.name][i]); out.append((m.name, k, *self.scr(k, p[0], p[2]), yaw, RED if red else ORANGE, m.label(), m.text(t)))
        if self.hero and t >= self.hero0 and self.hero[i]:
            h = np.array([a[:3] if a else (0, 0, 0) for a in self.hero], float); p = [np.interp(t, self.T, h[:, k]) for k in range(3)]; k = self.where(p[1])
            out.append(("47", k, *self.scr(k, p[0], p[2]), None, CYAN, "47", self.hero[i][3]))
        return out

    F1, F2 = (24, True), (21, False)

    def place_labels(self):
        """Where each label sits in every frame: beside its man, off the others, and it changes sides only when it must."""
        d = ImageDraw.Draw(Image.new("RGB", (8, 8))); f1, f2 = LM.font(*self.F1), LM.font(*self.F2); n = self.frames(); side = {}; pos = {}; self.lab = []; size = {}
        def width(s, f): 
            if (s, f.size) not in size: size[(s, f.size)] = d.textlength(s, font=f)
            return size[(s, f.size)]
        def over(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
        for i in range(n):
            st = self.state(self.frame_time(i)); dots = [(s[2] - 14, s[3] - 14, s[2] + 14, s[3] + 14) for s in st]; done = []; row = {}
            for j, s in sorted(enumerate(st), key=lambda a: (a[1][0] != "47", a[1][0])):
                key, k, x, y = s[:4]; w = max(width(s[6], f1), width(s[7], f2)) + 16; h = 56; p = self.panels[k]
                lim = (p["x"], p["y"] + (0 if p["low"] else 50), p["x"] + p["v"].w, p["y"] + p["v"].h - (52 if p["low"] else 0)); best = None
                for q, (dx, dy) in enumerate(((18, -h / 2), (-18 - w, -h / 2), (-w / 2, 20), (-w / 2, -20 - h), (16, 14), (16, -14 - h), (-16 - w, 14), (-16 - w, -14 - h),
                                              (18, 48), (18, -48 - h), (-18 - w, 48), (-18 - w, -48 - h), (-w / 2, 66), (-w / 2, -66 - h))):
                    b = [x + dx, y + dy, x + dx + w, y + dy + h]
                    sx = max(0, lim[0] - b[0]) - max(0, b[2] - lim[2]); sy = max(0, lim[1] - b[1]) - max(0, b[3] - lim[3]); b = [b[0] + sx, b[1] + sy, b[2] + sx, b[3] + sy]
                    c = sum(over(b, o) for o in done) * 3 + sum(over(b, o) * (60 if st[u][0] == "47" else 14) for u, o in enumerate(dots)) + 60 * q + (0 if side.get(key) == q else 2500)
                    if best is None or c < best[0]: best = (c, q, b)
                side[key] = best[1]; b = best[2]; o = pos.get(key); goal = np.array([b[0] - x, b[1] - y])
                pos[key] = goal if o is None else o + (goal - o) * 0.22; done.append(b); row[key] = (x + pos[key][0], y + pos[key][1], w, h)
            self.lab.append(row)

    def dial(self, d, t):
        """The round as a clock (drawn at 2x) with the gaps as arcs."""
        x, y, w = self.s["dial"]; c = (x + w / 2) * 2, (y + 150) * 2; P = self.P; r0 = self.start + (t - self.start) // P * P; now = t - r0; A = lambda s: s / P * 360 - 90
        rows = [("Good moment to leave the lift", GREEN, self.starts)] + self.gaps; rad = 2 * 132; out = []
        for lab, col, ws in rows:
            d.ellipse([c[0] - rad, c[1] - rad, c[0] + rad, c[1] + rad], outline=(58, 63, 74, 255), width=22); best = []
            for a, b in ws:
                a, b = max(a, r0) - r0, min(b, r0 + P) - r0
                if b - a >= 2: d.arc([c[0] - rad, c[1] - rad, c[0] + rad, c[1] + rad], A(a), A(b), fill=col + (255,), width=22); best.append((a, b))
            out.append((lab, col, best)); rad -= 32
        an = math.radians(A(now)); d.line([c[0] + math.cos(an) * 70, c[1] + math.sin(an) * 70, c[0] + math.cos(an) * 290, c[1] + math.sin(an) * 290], fill=(255, 255, 255, 255), width=8)
        return out, now

    def draw(self, i):
        t = self.frame_time(i); a = self.base.copy(); st = self.state(t); rnd = int((t - self.start) // self.P) + 1
        for col in (ORANGE, RED):                                # cones first
            mask = np.zeros((H, W), np.uint8)
            for s in st:
                if s[5] != col: continue
                p = self.panels[s[1]]; q = view_poly(p["blk"], s[2] - p["x"], s[3] - p["y"], s[4], RANGE / p["v"].cpp); one = np.zeros((p["v"].h, p["v"].w), np.uint8)
                cv2.fillPoly(one, [np.round(q * 16).astype(np.int32)], 105, cv2.LINE_AA, 4); sub = mask[p["y"]:p["y"] + p["v"].h, p["x"]:p["x"] + p["v"].w]; np.maximum(sub, one, out=sub)
            al = mask[..., None].astype(np.uint16); a = ((a * (255 - al) + np.array(col, np.uint16) * al) // 255).astype(np.uint8)
        ov = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); D = lambda *v: [2 * q for q in v]
        for key, k, x, y, yaw, col, nm, tx in st:                # dots and facings, at 2x
            lx, ly, lw, lh = self.lab[i][key]; ex, ey = min(max(x, lx), lx + lw), min(max(y, ly), ly + lh)
            if math.hypot(ex - x, ey - y) > 24: d.line(D(x, y, ex, ey), fill=(255, 255, 255, 150), width=3)
            r = 11 if key != "47" else 13; c2 = BLUE if key == self.s["boss"] else col
            if yaw is not None:
                q = math.radians(yaw); f = lambda s, u: (2 * (x + math.sin(q + u) * s), 2 * (y - math.cos(q + u) * s)); d.polygon([f(25, 0), f(12, 1.0), f(12, -1.0)], fill=c2 + (255,), outline=(0, 0, 0, 255))
            d.ellipse(D(x - r, y - r, x + r, y + r), fill=c2 + (255,), outline=(0, 0, 0, 255) if key != "47" else (255, 255, 255, 255), width=4 if key != "47" else 6)
        rows, now = self.dial(d, t); ov = ov.resize((W, H), Image.BILINEAR); im = Image.fromarray(a); im.paste(ov, (0, 0), ov)
        bx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(bx)
        for s in st: x, y, w, h = self.lab[i][s[0]]; d.rounded_rectangle([x, y, x + w, y + h], 7, fill=INK + (205,), outline=(CYAN + (255,)) if s[0] == "47" else None, width=2)
        im.paste(bx, (0, 0), bx); d = ImageDraw.Draw(im); f1, f2 = LM.font(*self.F1), LM.font(*self.F2)
        for s in st:
            x, y, w, h = self.lab[i][s[0]]; d.text((x + 8, y + 3), s[6], font=f1, fill=BLUE if s[0] == self.s["boss"] else CYAN if s[0] == "47" else (255, 255, 255)); d.text((x + 8, y + 29), s[7], font=f2, fill=(222, 226, 232))
        x, y, w = self.s["dial"]; d.text((x + w / 2, y + 143), "%d s" % now, font=LM.font(34, True), fill=(255, 255, 255), anchor="mm")
        d.text((x + w / 2, y + 168), "of %d" % self.P, font=LM.font(18), fill=(190, 196, 206), anchor="mm"); yy = y + 304; f = LM.font(21, True); g = LM.font(21)
        for lab, col, ws in rows:
            d.rounded_rectangle([x + 4, yy + 4, x + 20, yy + 20], 4, fill=col); words = lab.split(); line = ""
            for q in words + [None]:
                if q is None or d.textlength(line + " " + q, font=f) > w - 36: d.text((x + 28, yy), line, font=f, fill=(255, 255, 255)); yy += 25; line = q or ""
                else: line = (line + " " + q).strip()
            for a0, b0 in ws[:3]:
                on = a0 <= now <= b0; d.text((x + 28, yy), "%d to %d s: %d s" % (round(a0), round(b0), round(b0) - round(a0)), font=f if on else g, fill=col if on else (190, 196, 206)); yy += 25
            yy += 10
        txt = "Round %d of %d: %s  (double speed)" % (rnd, self.rounds, "with 47 on his quiet way in" if self.hero and t >= self.hero0 else "the guards") if self.speed == 2 else "Round %d of %d" % (rnd, self.rounds)
        d.text((W - 16, 24), txt, font=LM.font(28, True), fill=CYAN if self.hero and t >= self.hero0 else (255, 220, 90), anchor="ra")
        return im


FILM = None
def _init(args): global FILM; FILM = Film(*args); cv2.setNumThreads(1)
def _part(job):
    a, b, out = job; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                                           "-crf", "21", "-pix_fmt", "yuv420p", "-threads", "2", out], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(FILM.draw(i).tobytes())
    p.stdin.close(); assert p.wait() == 0; return out


def main():
    a = sys.argv; opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
    if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)          # below normal; the helpers inherit it
    args = (opt("--level", "C1_4"), a[1], opt("--from", 160.0), opt("--rounds", 2), opt("--speed", 2.0))
    if "--still" in a:
        _init(args)
        for s in opt("--still", "").split(","): p = os.path.join(opt("--out", "."), "frame_%s.png" % s); FILM.draw(int(float(s) * FPS)).save(p); print(p)
        return
    n = int(args[3] * SCENES[args[0]]["period"] / args[4] * FPS); step = 5 * FPS; tmp = a[2] + ".parts"; os.makedirs(tmp, exist_ok=True)
    jobs = [(i, min(n, i + step), os.path.join(tmp, "%04d.mp4" % i)) for i in range(0, n, step)]
    with mp.Pool(opt("--jobs", 8), _init, (args,)) as pool: parts = pool.map(_part, jobs, 1)
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join("file '%s'\n" % os.path.basename(p) for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", lst, "-c", "copy", "-movflags", "+faststart", a[2]], check=True)
    for p in parts + [lst]: os.remove(p)
    os.rmdir(tmp); print(a[2], "%.0f s, %.1f MB" % (n / FPS, os.path.getsize(a[2]) / 1e6))


if __name__ == "__main__": main()
