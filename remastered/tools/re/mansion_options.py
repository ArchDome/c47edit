"""C1_4: where can 47 wait in or near Lee Hong's office, and get out again unseen? Three options, no game.

    python tools/re/mansion_options.py REC.json [--jobs N] | REC.json --picture OUT.jpg

A = nothing changed: the sun room's north end as a waiting place. B = Lee Hong stops at the sun room's window (seconds, or
until a second of the guards' clock). C = he stops in his office and 47 comes up behind him from the stairs.
The guards are the recording's; Lee Hong's own loop is cut out of it and put back with the stops, at every offset the
recording's length gives (he starts at a random one of his three points, so his loop lies anywhere against the clock).
"""
import copy, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path[:0] = [HERE, TOOLS]
import numpy as np
import mansion_route as MR, rr_mansion_patrols as R

HQ = {"office": (-200.0, 12600.0, 0.0), "bedroom": (400.0, 12600.0, 0.0), "sun room": (-536.0, 12000.0, -70.0)}     # his three points, the way they face
# from the stairs up behind him while he stands in the office: running to 2.7 m, then sneaking to 1 m
RUN_UP, SNEAK_UP = MR.STRAIGHT[2][:-3] + [(-120, 700, 12340)], [(-120, 700, 12340), (-180, 700, 12400), (-200, 700, 12500)]


def loop(rec):
    """One loop of Lee Hong's from the recording: [x, y, z, yaw] per 0.2 s, from his arrival in the office on."""
    g = np.array([r["g"]["LeeHong"][:4] for r in rec]); near = np.hypot(g[:, 0] + 200, g[:, 2] - 12600) < 15
    s = [i + 1 for i in range(len(g) - 1) if near[i + 1] and not near[i]]; return g[s[3]:s[4]]


def with_stops(rec, stops, clock=None, offset=0.0):
    """The recording with Lee Hong standing `stops` = {place: seconds}; clock: he leaves the sun room at that second of the guards' round."""
    L = loop(rec); at = {k: int(np.argmin(np.hypot(L[:, 0] - x, L[:, 2] - z) + (np.arange(len(L)) if k == "office" else 0) * .01)) for k, (x, z, _) in HQ.items()}
    out = []; i = int(offset / 0.2) % len(L); hold = None; done = None
    for r in rec:
        place = [k for k in at if at[k] == i]
        if place and place[0] in (("sun room",) if clock is not None else stops) and done != place[0]:
            k = place[0]
            if hold is None: hold = r["t"]
            go = abs((r["t"] - clock + 0.1) % R.PERIOD - 0.1) < 0.15 if clock is not None else r["t"] - hold >= stops[k]
            if go: hold = None; done = k
        else: go = True
        x = L[i].copy()
        if not go: x[0], x[2], x[3] = HQ[place[0]]
        else:
            i = (i + 1) % len(L)
            if not place: done = None
        q = dict(r["g"]); q["LeeHong"] = [*map(float, x), "sim"]; out.append({"t": r["t"], "g": q})
    return out


def after(rounds, n):
    """'5 of 7, at most 1 missed in a row'"""
    miss = run = 0
    for r in range(n): run = 0 if r in rounds else run + 1; miss = max(miss, run)
    return len(rounds), miss


def job(a):
    """One recording with Lee Hong's stops: (option, the rounds that have a way in and out / to him, windows, office times)."""
    path, kind, stop, clock, off = a; rec = json.load(open(path)); si = MR.Sight(); P = R.PERIOD; n = int(rec[-1]["t"] // P)
    r = rec if kind == "A" else with_stops(rec, {"sun room" if kind == "B" else "office": stop} if stop else {}, clock, off)
    if kind in "AB":
        tr = MR.trips(r, si, MR.HOPS if kind == "A" else [MR.STRAIGHT, MR.HOPS[2]])[2]; best = {}
        for t in tr:
            k = int(t["hops"][0][0] // P)
            if t["hops"][-1][1] < n * P and (k not in best or t["stay"][0] > best[k]["stay"][0]): best[k] = t
        return a, sorted(best), [[round(b - c, 1) for c, b, _ in t["hops"]] for t in best.values()], [[round(float(x), 1) for x in t["stay"]] for t in best.values()], [[(round(b % P), round(c % P)) for b, c, _ in t["hops"]] for t in best.values()], n
    T = np.array([q["t"] for q in r]); p1, p2 = MR.even(RUN_UP, MR.RUN_STEP), MR.even(SNEAK_UP, MR.STEP)[1:]; pts = np.vstack([p1, p2]); seen = MR.seen_table(r, pts, si)[1]
    for i, q in enumerate(r):
        for g in q["g"].values(): d = pts - np.array(g[:3]); seen[i] |= (np.arange(len(pts)) < len(p1)) & (np.hypot(d[:, 0], d[:, 2]) < 200) & (np.abs(d[:, 1]) < 200)
    ok, d = MR.through(seen); g = np.array([q["g"]["LeeHong"][:4] for q in r]); on = np.hypot(g[:, 0] + 200, g[:, 2] - 12600) < 8; best = {}
    for c, b in MR.windows(T, on):                       # behind him while he stands, 1 s left for the wire
        for x, y in MR.windows(T, ok):
            lo, hi = max(x, c - d), min(y - MR.DT, c + stop - 1.0 - d)
            if hi - lo >= 3 and hi < n * P: best[int(lo // P)] = (lo, hi)
    return a, sorted(best), [[round(y - x, 1)] for x, y in best.values()], [], [[(round(x % P), round(y % P))] for x, y in best.values()], n


COL = {"A": (90, 235, 110), "B": (80, 190, 255), "C": (255, 160, 50), "L": (255, 220, 60)}
TEXT = [("A", "A  Nothing in the level changes", ["1  waits on the upper stairs (nobody ever looks there)", "2  runs to the sun room, by the vases, as Lee Hong", "    leaves it; waits there until he has left the office",
              "3  sneaks to the office, by the low cabinet: 2 to 10 s", "4  runs out while Lee Hong goes back to the sun room", "Tightest moment: 3.0 s. In 6 rounds of 7."]),
        ("B", "B  Lee Hong stops 15 s at the sun room's window", ["1  waits on the upper stairs", "2  runs straight to the office while he looks out", "3  has 7 to 13 s there in most rounds", "4  runs out the same way", "Tightest moment: 3.0 s. In 6 to 7 rounds of 7."]),
        ("C", "C  Lee Hong stops 6 s in his office", ["1  waits on the upper stairs", "2  runs up behind him, sneaks the last steps", "5  stands 1 m behind him, 1 s left for the wire", "    then no guard ever looks into the office",
              "Tightest moment: 3.0 s, mostly 4.8 s. In every round."])]


def picture(rec, out):
    """The top floor from above with the three options and Lee Hong's loop."""
    from PIL import Image, ImageDraw
    import levelmap as LM
    m = LM.Map("C1_4", crop=(-650, 11180, 620, 12800), floor=660, cut=960, mpp=0.0115, use_zones=False); v = m.view
    img = LM.base_image(v, m.G, m.walls, m.cover, m.water, None).convert("RGB"); d = ImageDraw.Draw(img); f = lambda n, b=True: LM.font(n, b)
    def line(way, col, off=0.0, w=6, dash=False):
        q = np.array([v.px(p[0], p[2]) for p in way], float); t = np.gradient(q, axis=0); t /= np.maximum(1e-6, np.linalg.norm(t, axis=1))[:, None]; q += np.c_[-t[:, 1], t[:, 0]] * off
        q = np.c_[np.interp(*(lambda L: (np.arange(0, L[-1], 4), L, q[:, 0]))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])),
                  np.interp(*(lambda L: (np.arange(0, L[-1], 4), L, q[:, 1]))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]))]
        for i in range(0, len(q) - 1):
            if not dash or i % 5 < 3: d.line([tuple(q[i]), tuple(q[i + 1])], fill=col, width=w)
        for i in range(30, len(q) - 5, 60):                                          # which way he goes
            a = q[i + 3] - q[i - 3]; a /= max(1e-6, np.linalg.norm(a)); b = np.array([-a[1], a[0]]); d.polygon([tuple(q[i] + a * 13), tuple(q[i] - a * 6 + b * 10), tuple(q[i] - a * 6 - b * 10)], fill=col)
    line([p[:3] for p in loop(rec)], COL["L"], w=3, dash=True); up = [MR.ON_STAIRS] + MR.STRAIGHT[2][1:]
    line(MR.HOPS[0][2], COL["A"], -9); line(MR.HOPS[1][2], COL["A"]); line(MR.HOPS[2][2], COL["A"], 5)
    line(up, COL["B"], 0); line(MR.HOPS[2][2], COL["B"], 13); line(RUN_UP + SNEAK_UP[1:], COL["C"], 9)
    def spot(p, t, col, dx=0, dy=0):
        x, y = v.px(p[0], p[2]); x += dx; y += dy; d.ellipse([x - 19, y - 19, x + 19, y + 19], fill=(15, 20, 26), outline=col, width=4); LM.draw_text(d, (x - 7, y - 14), t, f(23), fill=(255, 255, 255))
    spot(MR.ON_STAIRS, "1", (255, 255, 255)); spot(MR.SUN_ROOM, "2", COL["A"]); spot(MR.OFFICE, "3", (255, 255, 255), 14, -6); spot(SNEAK_UP[-1], "5", COL["C"], 0, 0)
    for t, x, z in (("OFFICE", -420, 12630), ("SUN ROOM", -590, 11960), ("BEDROOM", 330, 12740), ("LIVING ROOM", -110, 11720), ("STAIRS", -120, 11290)): LM.draw_text(d, v.px(x, z), t, f(20), fill=(225, 230, 235))
    for k, t in (("sun room", "B: stops here 15 s"), ("office", "C: stops here 6 s")):
        x, y = v.px(*HQ[k][:2]); d.rectangle([x - 9, y - 9, x + 9, y + 9], fill=COL["L"], outline=(0, 0, 0)); LM.draw_text(d, (x + 14, y - (28 if k == "office" else -10)), t, f(17), fill=COL["L"])
    W = 640; page = Image.new("RGB", (img.width + W, max(img.height, 1000)), (18, 22, 27)); page.paste(img, (0, 0)); d = ImageDraw.Draw(page); x, y = img.width + 24, 20
    d.text((x, y), "47 in Lee Hong's office: three ways", font=f(27), fill=(255, 255, 255)); y += 54
    for k, t, rows in TEXT:
        d.rectangle([x, y + 4, x + 16, y + 26], fill=COL[k]); d.text((x + 26, y), t, font=f(21), fill=COL[k]); y += 36
        for r in rows: d.text((x + 26, y), r, font=f(18, False), fill=(222, 226, 230)); y += 27
        y += 22
    d.text((x, y), "Yellow dashes: Lee Hong's walk, 31 s a loop.", font=f(18, False), fill=COL["L"]); y += 27
    d.text((x, y), "Worked out from a recording, not played yet.", font=f(18, False), fill=(222, 226, 230))
    page.save(out, quality=90); print(out, page.size)


def main():
    import multiprocessing as mp
    if "--picture" in sys.argv: return picture(json.load(open(sys.argv[1])), sys.argv[sys.argv.index("--picture") + 1])
    path = sys.argv[1]; rec = json.load(open(path)); P = R.PERIOD; print("Lee Hong's loop: %.1f s" % (len(loop(rec)) * .2)); offs = (0.0, 6.0, 12.0, 18.0, 24.0)
    plans = [("A", 0, None, 0.0)] + [("B", s, None, o) for s in (9.0, 12.0, 15.0, 18.0) for o in offs] + [("B", 0, c, o) for c in (30.0, 35.0, 40.0) for o in offs] + [("C", s, None, o) for s in (4.0, 6.0, 8.0) for o in offs]
    with mp.Pool(int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 8) as pool: res = pool.map(job, [(path, *p) for p in plans], 1)
    for key in dict.fromkeys((p[0], p[1], p[2]) for p in plans):
        x = [r for r in res if r[0][1:4] == key]; hit = [after(r[1], r[5]) for r in x]; w = [m for r in x for m in r[2]]; st = [q for r in x for q in r[3]]
        print("%s %s: rounds with a way, per start of his loop %s; most rounds missed in a row %d" % (key[0], "nothing changed" if key[0] == "A" else "until second %.0f of the round" % key[2] if key[2] else "%.0f s" % key[1],
              " ".join("%d/%d" % (h[0], r[5]) for h, r in zip(hit, x)), max(h[1] for h in hit)))
        if w: print("    set-off windows, shortest of each hop: %s s%s" % (" ".join("%.1f" % min(c) for c in zip(*w)), "; in the office at least %.1f..%.1f, at most %.1f..%.1f s" % (
            min(q[0] for q in st), max(q[0] for q in st), min(q[1] for q in st), max(q[1] for q in st)) if st else "")); print("    e.g. seconds of the round:", x[0][4][:3] or x[1][4][:3])
    dead = [{"t": r["t"], "g": {k: v for k, v in r["g"].items() if k != "LeeHong"}} for r in rec]; T = np.array([r["t"] for r in rec])
    ok, d = MR.through(MR.hop_table(dead, MR.Sight(), *MR.HOPS[2][1:])[1]); print("Lee Hong dead: out to the stairs, set off", ["%.0f-%.0f" % (a % P, b % P) for a, b in MR.windows(T, ok) if b - a > 5])


if __name__ == "__main__": main()
