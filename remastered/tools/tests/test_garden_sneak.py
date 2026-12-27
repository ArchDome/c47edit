"""Automated headless test: 47 crosses the rocks under Lee Hong's mansion in his own suit while the dock guard walks his round
(C1_4, garden_route + mansion_patrols; the install's level, with sound: guards hear his steps, footstep_turn on).

round  47 waits (god, invisible) for SECS; every man is recorded. The dock guard stops at his four places by the clock, looks the
       way he should (twice a round under the mansion), never leaves the deck (rr_mansion_patrols.dock_faults).
drain  47, mortal and visible, sneaks from the last sand of the drain's beach over the rocks to the deck in front of the lift,
right  the same from the sand on the right. Only walk, sneak, run, mouse and jump keys. A plan from the recording says where to
       wait (behind the mansion's legs) and when to go on: nobody may see him, with 0.6 s to spare. PASS: he stands on the deck,
       unhurt, no man has left his peaceful routine then or in the 10 s after it.
edge   standing still behind a leg the meter stays empty; beside it, in the open, the meter fills before the guard comes.
door   the two door men see 47 on the forecourt wherever they do with the stock view, and never on the rocks below.
front  the way in over the forecourt, unseen, by a plan from the recording; the control: the door men go for him.
caught (the control) the same start, but he goes without looking when the guard looks under the mansion: the guard attacks.
usage: python test_garden_sneak.py [round] [drain] [right] [caught] [--secs N] [--film [--live = with the game's sound]]   (the recording is kept in test-results/garden_route)
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (os.path.join(TOOLS, "re"), TOOLS, HERE): sys.path.insert(0, p)
import re, struct, zipfile, zlib
import numpy as np
import testcopy, test_garden_route as T, mansion_route as MR, mansion_watch as MW, rr_garden_route as G, rr_mansion_patrols as MP
from pe_util import Bin

RUN_ALONE = True
PARTS = ("round", "drain", "right", "caught", "pillars", "edge", "door", "front"); WANT = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
SECS = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 420.0
REC = os.path.join(T.OUT, "round.json"); INI = ("FootstepTurn=1", "Suspicion=1"); SNEAK = 0x40000
DT = 0.2; SPARE = 3; SWING = 70.0; SPEED = 100.0                            # the plan's time step (s), how many steps early / late, sneaking (cm/s)
JUMP = 4.2; DECK = -580.0; GOAL = (-1045.0, 12050.0); LIVE = "--live" in sys.argv; SOUND = "--sound" in sys.argv or LIVE; AFTER = 10.0; RISK = 10000; BODY = 26.0; STAY = 6.0; AWAY = (5, 9, 12, 13); OUTSIDE = ("bridge", "OutEntranceLeft", "OutEntranceRight", "PanicLivingBalcony")
STARTS = {"drain": ((-1090.0, 10180.0), (-900.0, 10330.0), (-815.0, 10450.0)), "right": ((385.0, 9850.0), (370.0, 10020.0), (375.0, 10085.0))}

class Plan:
    """Places to stand on the rocks 24 cm apart, ways between them, and from every place at every moment the quickest unseen way
    to the deck. Built from a recording of the men."""
    def __init__(self, rec, sand):
        P = [(q[0], G.GATE_Y + 15.0, q[1]) for q in sand]; who = ["sand"] * len(P); land = [False] * len(P)
        for n in range(1, 25):
            s = T.standing(n, edge=30.0, step=24.0); top = G.ROCKS["RR_Route_Rock%d" % n][1]; far = T.depth(G.ROCKS["RR_Route_Rock%d" % n][0], s) >= 40
            P += [(x, top, z) for x, z in s]; who += [n] * len(s); land += list(far)
        first = {1: sand[-1:], 6: sand[-1:]}                  # and every jump's best two spots (the coarse places miss the narrow ones)
        for x, y in [e for e in G.WEB] + [e[::-1] for e in G.WEB] + [("sand", 1), ("sand", 6), (19, "dock")]:
            A = np.array(first[y], float) if x == "sand" else T.standing(x); B = np.array([GOAL]) if y == "dock" else T.standing(y, edge=40.0); j = T.hop(A, B)
            for r, q, l in ((x, j[0], False), (y, j[1], True)) if j else ():
                if r not in ("sand", "dock"): P.append((q[0], G.ROCKS["RR_Route_Rock%d" % r][1], q[1])); who.append(r); land.append(l)
        P.append((GOAL[0], DECK, GOAL[1])); who.append("dock"); land.append(True)
        self.P = P = np.array(P, float); self.who = who; Q = P[:, [0, 2]]; N = len(P); self.goal = N - 1; self.acts = [[] for _ in range(N)]
        web = {frozenset(e) for e in G.WEB} | {frozenset(("sand", 1)), frozenset(("sand", 6)), frozenset((19, "dock"))}; mid = []; legs = np.array(G.LEGS); f25 = np.linspace(0, 1, 25)
        for i in range(N):
            d = np.hypot(*(Q - Q[i]).T); way = Q[i] + f25[:, None, None] * (Q - Q[i])                          # (25, N, 2)
            free = (np.abs(way[:, :, None] - legs).max(3) > 54).all((0, 2)); mine = self.rock(who[i])
            for j in np.where((d > 20) & (d < 400) & free)[0]:
                if who[j] == who[i]:                          # a straight walk: he turns first, then passes the places on the way
                    n = max(2, int(d[j] / SPEED / DT) + 1); on = np.linspace(0, 1, n)[:, None] * (Q[j] - Q[i]) + Q[i]; e = np.hypot(*(on[:, None] - Q[mine]).transpose(2, 0, 1))
                    if who[i] != "sand" and e.min(1).max() > 26: continue                                      # (over the water)
                    self.acts[i].append(("walk", int(j), 3 + round(d[j] / SPEED / DT) + 3, [(0, i), (3, i)] + [(3 + k, mine[int(c)]) for k, c in enumerate(e.argmin(1))]))
                elif frozenset((who[i], who[j])) in web and land[j] and 120 < d[j] <= 200:
                    n = round(JUMP / DT); m = N + len(mid)
                    for f, up in ((0.2, 110), (0.5, 185), (0.8, 110)): mid.append(P[i] + f * (P[j] - P[i]) + [0, up, 0])
                    self.acts[i].append(("jump", int(j), n, [(k, i) for k in range(0, 9)] + [(8, m), (9, m), (10, m + 1), (11, m + 1), (12, m + 2)] + [(k, int(j)) for k in range(12, n + 1)]))
        pts = np.vstack([P, np.array(mid)]); si = MR.Sight(T.INSTALLED)
        side = np.array([(0, 0, 0), (BODY, 0, 0), (-BODY, 0, 0), (0, 0, BODY), (0, 0, -BODY)], float); wide = (pts[None] + side[:, None]).reshape(-1, 3)     # (a shoulder beside the leg is enough for him)
        self.T = np.array([x["t"] for x in rec]); sand_ = [k for k in range(N) if who[k] == "sand"]; air = [k for k in range(N, len(pts)) if not any(x0 < pts[k, 0] < x1 and z0 < pts[k, 2] < z1 for x0, x1, z0, z1 in G.NOGO.values())]; self.eyes_ = []            # (the others are behind the mansion's floor; the game shows whether that holds)
        for n in OUTSIDE:
            on = np.zeros((len(rec), len(pts)), bool); off = on.copy()
            for i, x in enumerate(rec):
                g = x["g"][n]; d = pts - np.array(g[:3]); hor = np.hypot(d[:, 0], d[:, 2]); at = np.degrees(np.arctan2(d[:, 0], d[:, 2]))
                # HitmanDlc 0fdfd2c4: 70 degrees to either side, measured flat; 0fdfd3ed: atan(sin(pitch)) against half his up-and-down
                # view, 45 = no limit. The door men have 30 (rr_mansion_patrols.LEVEL_EYES); 6 more for a nodding head.
                up = np.degrees(np.arctan(np.abs(d[:, 1]) / np.maximum(1.0, np.hypot(hor, d[:, 1])))) < (MP.EYES_HIGH / 2 + 6 if n in MP.LEVEL_EYES else 91)
                turn = lambda q: np.abs((at - q + 180) % 360 - 180)
                look = n != "bridge" or math.hypot(g[0] + 1070, g[2] - 11600) < 60           # he may look round: any way within the swing of his head
                k = turn(g[3]) < 70 + (SWING if look else 8)
                if x["look"][n][2]: k |= turn(x["look"][n][0]) < 74
                f = turn(g[3]) < 76; near = (hor < 200) & (np.abs(d[:, 1]) < 200); k &= up; f &= up
                if (k | f).any(): c = si.from_spot(g, wide).reshape(len(side), -1).any(0); k &= c; f &= c
                on[i] = k | near; off[i] = f | near
            if not (on | off)[:, [k for k in range(len(pts)) if k not in sand_]].any(): continue                                      # he never has a rock in view
            for s in (on, off):
                raw = s.copy()
                for q in range(1, SPARE + 1): s[q:] |= raw[:-q]; s[:-q] |= raw[q:]
                s[:, sand_ + air] = False                                                                                             # (neither the sand nor the air over it is forbidden)
            self.eyes_.append((n, np.stack([on, off, on | off]), np.array([x["g"][n][:3] for x in rec])))
        print("  who has a rock in view at some time: %s" % ", ".join(x[0] for x in self.eyes_), flush=True); self.pts = pts
        # he waits with his eyes on the dock guard: that one is on the screen, the others may be or not
        self.seen = np.any([u[0 if n == "bridge" else 2] for n, u, _ in self.eyes_], axis=0); self.solve()
    def rock(self, n):
        c = self.__dict__.setdefault("cache", {})
        if n not in c: c[n] = [k for k in range(len(self.who)) if self.who[k] == n]
        return c[n]
    def solve(self):
        """best[t, i]: the step he is on the deck (staying AFTER seconds), plus RISK for every step of the way on which a man could
        see him; pick[t, i]: what to do now (-1 = wait). Late he looks for the nearest cover, as a player would; whether anybody
        really sees him the game says. A way is judged by its worst case when he is up to 1.2 s late."""
        nt = len(self.T); N = len(self.P); INF = 10 ** 9; b = np.full((nt + 1, N), INF, dtype=np.int64); self.pick = pick = np.full((nt, N), -1); a = int(AFTER / DT)
        A = [(i, k, j, n, path) for i in range(N) for k, (_, j, n, path) in enumerate(self.acts[i])]; L = max(len(x[4]) for x in A)
        I, K, J, D = (np.array([x[c] for x in A]) for c in range(4)); off = np.zeros((len(A), L), int); pt = np.repeat(I[:, None], L, 1); real = np.zeros((len(A), L), bool)
        I_ = self.pts[I][:, [0, 2]]; to = self.pts[J][:, [0, 2]] - I_; head = np.degrees(np.arctan2(to[:, 0], to[:, 1]))              # the way he looks on that way
        for m, x in enumerate(A): n = len(x[4]); off[m, :n] = [q for q, _ in x[4]]; pt[m, :n] = [q for _, q in x[4]]; real[m, :n] = True
        for t in range(nt - 1, -1, -1):
            b[t] = np.minimum(INF, b[t + 1] + RISK * self.seen[t, :N])
            if t + a < nt: b[t, self.goal] = t + RISK * int(self.seen[t:t + a, self.goal].sum())
            m = np.where(t + D + 6 < nt)[0]
            if not len(m): continue
            c = np.max([b[t + D[m] + q, J[m]] for q in (0, 2, 4, 6)], axis=0); k = c < b[t, I[m]]; m, c = m[k], c[k]
            for n, u, at in self.eyes_:
                if not len(m): break
                w = at[t][[0, 2]] - I_[m]; e = np.abs((np.degrees(np.arctan2(w[:, 0], w[:, 1])) - head[m] + 180) % 360 - 180); mode = np.where(e < 25, 0, np.where(e > 65, 1, 2))[:, None] * np.ones(off.shape[1], int)
                mode[off[m] < 4] = 2; mode[off[m] >= D[m][:, None] - 2] = 2                                 # (while he turns)
                c = c + RISK * (u[mode, t + off[m], pt[m]] & real[m]).sum(1); k = c < b[t, I[m]]; m, c = m[k], c[k]
            for q in np.argsort(-c, kind="stable"): b[t, I[m[q]]] = c[q]; pick[t, I[m[q]]] = K[m[q]]             # (the cheapest is written last)
        self.best = b
    def at(self, p, room, t=None):
        """The place he is at: of the rock (or sand) he stands on. With `t` (a step of the plan) the best one within 30 cm."""
        k = [i for i in range(len(self.who)) if self.who[i] == room]; d = {i: math.hypot(self.P[i, 0] - p[0], self.P[i, 2] - p[2]) for i in k}
        c = [i for i in k if d[i] < 30] if t is not None else []
        return min(c, key=lambda i: self.best[t, i] + 3 * d[i]) if c else min(k, key=d.get)
    def step(self, now): return int(np.searchsorted(self.T, now))

def record():
    r = T.Rig(god=True, sound=SOUND, ini=INI); rec = []
    try:
        q = T.standing(12, edge=34.0)[0]; T.place(r.g, (q[0], -600.0, q[1]), 180.0); w = MW.Watch(r.g); print("  %d men" % len(w.gs), flush=True)
        while r.g.time() < SECS: rec.append(w.snap()); rec[-1]["look"] = {n: eyes(r.g, w.gs[n]) for n in OUTSIDE}; r.g.advance(DT)
    finally: r.close()
    os.makedirs(T.OUT, exist_ok=True); json.dump(rec, open(REC, "w")); bad = MP.dock_faults(rec)
    off = [(abs((x["look"]["bridge"][0] - x["g"]["bridge"][3] + 180) % 360 - 180), round(x["t"], 1)) for x in rec]
    print("  the dock guard's head turns up to %.0f degrees from his body (at %s); it counts %d of %d times" % (*max(off), sum(x["look"]["bridge"][2] for x in rec), len(rec)))
    under = [x for x in rec if abs(x["g"]["bridge"][0] + 1070) < 40 and abs(x["g"]["bridge"][2] - 11600) < 40 and abs((x["g"]["bridge"][3] - 90 + 180) % 360 - 180) < 25]
    print("  %.0f to %.0f s; he looks under the mansion %.0f %% of the time; faults: %s" % (rec[0]["t"], rec[-1]["t"], 100 * len(under) / len(rec), bad[:6] or "none"))
    return {"round: the dock guard walks his round, stops at all four places, looks the right way": not bad, "round: he looks at the mansion from the middle": len(under) > len(rec) * 0.15}

BONE = {}
def eyes(g, t):
    """(way he looks, 0 = +z, 90 = +x; the same from his body; True = the head counts): what the engine's sight test uses. HitmanDlc
    0fdfcf00 takes row 2 of his "Head" bone (vfunc 0x710), or tlo[1] when bit 0x2000 at [tlo+0x44]+0x3c is off, and turns it into the
    world with the matrix at [tlo+0x83c]+0xc (vfunc 0x1a0); then 47 has to be within 70 degrees of it. So a man who looks round while
    he stands sees far behind his body's facing; off the screen only his body counts (measured: part pillars, 47's camera turned away)."""
    p = g.p; mat = lambda a: np.array(struct.unpack("<9f", p.read(a, 36))).reshape(3, 3); sk = p.u32(t + 0x1f6)
    turn = lambda v, m: v[0] * m[2] + v[1] * m[1] + v[2] * m[0]                  # fe77180 / vfunc 0x1a0: row 0 and row 2 change places
    flip = lambda m: np.array([[m[2 - c][2 - r] for c in range(3)] for r in range(3)])        # fe787d0
    if t not in BONE: BONE[t] = next(i for i in range(p.u32(sk)) if p.read(p.u32(sk + 0x14) + 0x4c * i + 0x3c, 5) == b"Head\0")
    i = BONE[t]; pose = flip(mat(p.u32(sk + 0x18) + 0x30 * i + 0xc)); bind = mat(p.u32(t + 0x718) + 36 * i); M = mat(p.u32(t + 0x83c) + 0xc)
    head = turn(flip(np.array([turn(r, bind) for r in pose]))[2], M); body = -turn(np.array(struct.unpack("<3f", p.read(p.u32(t + 4), 12))), M)      # (it points backwards; the engine turns it round, fe78770)
    use = bool(p.u32(p.u32(t + 0x44) + 0x3c) & 0x2000); deg = lambda v: round(math.degrees(math.atan2(v[0], v[2])), 1)
    return deg(head if use else body), deg(body), use

def sneak_on(r, on=True):
    for _ in range(4):
        if bool(r.g.p.u32(r.g.hero() + 0x3034) & SNEAK) == on: return True
        r.g.press("sneak"); r.step(6)
    return False

def go(r, q):
    """Sneaks to q. His position slides back up to 45 cm when he stops: then he aims that much further."""
    ok = r.walk(q, near=14.0)
    for _ in range(2):
        p = r.pos(); d = (q[0] - p[0], q[1] - p[2])
        if math.hypot(*d) <= 22: return True
        k = 1.0 + 28.0 / math.hypot(*d); ok = r.walk((p[0] + d[0] * k, p[2] + d[1] * k), near=6.0, secs=2.0)
    return ok

class Out(Exception): pass

def cross(name, film=None, blind=False):
    rec = json.load(open(REC)); res = {}; P = None if blind else Plan(rec, STARTS[name])
    r = T.Rig(seen=True, rounds=True, sound=SOUND, ini=INI, res="1280x720" if film else "800x600"); g = r.g; log = []; ok = False; why = ""; flim = None; wait = still = 0.0
    try:
        w = MW.Watch(g); a = STARTS[name][0]; T.place(g, (a[0], -600.0, a[1]), 90.0); r.step(20); r.hp0 = r.hp()
        mb = Bin(r.plugins[1]); ft = g.plugin_handles[r.plugins[1]] + mb.exports["c47menu_footturn"] - mb.base          # footstep_turn.rs: what the guards heard
        sus = g.plugin_handles[r.plugins[1]] + mb.exports["c47menu_sus"] - mb.base; said = []; g.capture_log()              # the meters; what the scripts print
        off = [0.0]; peak = [(0, 0.0)]; R0 = np.array([x["t"] for x in rec])
        def look():
            s = w.snap(); bad = {n: v[4] for n, v in s["g"].items() if v[4] not in T.CALM}; bad.update({n: v[0] for n, v in T.men(g).items() if v[0] not in T.CALM})
            q = rec[min(len(rec) - 1, int(np.searchsorted(R0, s["t"])))]["g"]["bridge"]; off[0] = max(off[0], math.dist(q[:3], s["g"]["bridge"][:3]))
            said.extend((round(s["t"], 1), l.strip()[-150:]) for l in g.take_log() if "Min lower" not in l)
            v = s["g"]["bridge"]; p = r.pos(); top = struct.unpack("<16I", g.p.read(sus, 64)); print_ = {t: n for n, t in w.gs.items()} if hasattr(w.gs, "items") else {}
            log.append((round(s["t"], 1), [round(c) for c in v[:4]], v[4], round(q[3]), "looks", eyes(g, w.gs["bridge"]), "47 is at", round(math.degrees(math.atan2(p[0] - v[0], p[2] - v[2]))), [round(float(c)) for c in p], round(math.hypot(v[0] - p[0], v[2] - p[2])),
                                                           bool(g.p.u32(g.hero() + 0x3034) & SNEAK), [g.p.u32(ft + 4 * k) for k in (1, 2, 3, 6, 7, 8, 10, 12, 14)], "meter", top[4], print_.get(top[5], hex(top[5])), "zone", top[10]))
            peak[0] = max(peak[0], (top[4], round(s["t"], 1)))
            if bad: raise Out("%.1f s: %s with 47 at %s" % (s["t"], bad, r.pos().round().tolist()))
            if r.hp() < r.hp0: raise Out("47 was hurt")
            if r.pos()[1] < T.SUNK: raise Out("in the water")
        real = r.step
        def step(n=1):                                         # every half second of his way: does anybody react?
            p = real(n); step.k += n
            if step.k >= 15: step.k = 0; look()
            return p
        step.k = 0; r.step = step
        if film: flim = film(g); r.quick = 40; flim.on = True
        if blind: res.update(caught(r, look)); return res
        i = P.at(r.pos(), "sand"); t0 = g.time(); room = "sand"; r.turn_to(STARTS[name][-1]); sneak_on(r)
        c = P.best[P.step(g.time()), i]; print("  the plan: on the deck at %.0f s, %d steps of %.1f s where somebody might see him" % (P.T[min(len(P.T) - 1, c % RISK)], c // RISK, DT)) if c < 10 ** 9 else None
        while i != P.goal:
            t = P.step(g.time())
            if t >= len(P.pick) - 60: raise Out("the recording is over")
            k = P.pick[t, i]
            if k < 0:
                if P.best[t, i] >= 10 ** 9: raise Out("no unseen way on from %s at %.1f s (place %d, seen now %s)" % (r.pos().round().tolist(), g.time(), i, P.seen[t, i]))
                v = w.snap()["g"]["bridge"]; q = (v[0], v[2])                                               # he keeps an eye on the guard
                if abs(r.off(q)) > 12: r.turn_to(q, tol=6.0)
                r.step(3); wait += 0.1; still += 0.1
                if flim and still > 1.5: flim.on = False                                                     # (a long wait is cut from the clip)
                continue
            still = 0.0
            if flim: flim.on = True; print("  film: %.1f s of the clip" % (flim.n / 30.0))
            how, j, n, _ = P.acts[i][k]; q = (P.P[j, 0], P.P[j, 2]); t1 = g.time(); sneak_on(r)
            a = r.pos(); good = r.jump(q) if how == "jump" else go(r, q); p = r.pos(); r.pace = math.hypot(p[0] - a[0], p[2] - a[2]) / max(0.1, g.time() - t1)
            print("  %6.1f s %s from %s to %s %s: %s, %.1f s (planned %.1f)%s" % (t1, how, P.who[i], P.who[j], [round(c) for c in q], p.round().tolist(), g.time() - t1, n * DT,
                  ", %.0f cm/s" % r.pace if how == "walk" else "" if good else "  NOT there"), flush=True)
            if p[1] < T.SUNK or (how == "jump" and not good): raise Out("the %s to %s failed" % (how, P.who[j]))
            i = P.at(p, P.who[j], min(len(P.pick) - 1, P.step(g.time())))
        arrived = g.time(); print("  on the deck at %.1f s after %.0f s, waited %.0f s of them; the guard was at most %.0f cm off the recording" % (arrived, arrived - t0, wait, off[0]))
        while g.time() < arrived + AFTER: r.step(5)
        q = r.pos(); ok = -1210 < q[0] < -990 and 10890 < q[2] < 12110 and q[1] > -600
    except Out as e:
        why = str(e); print("  FAILED: %s\n  the dock guard (time, x y z facing, state, facing in the recording, 47, distance, 47 sneaks, footstep_turn's counts):" % why)
        for x in log[-24:]: print("   ", x)
        for x in said[-60:]: print("   script", x)
    finally:
        print("  the meter at its highest: %d of 1000 at %.1f s" % peak[0])
        try: r.shot("sneak_%s_end" % name)
        except Exception: pass
        if flim: flim.on = False
        r.close()
        if flim: res["%s: the clip is made" % name] = bool(flim.finish())
    res["%s: he crosses to the deck and nobody notices him" % name] = ok and not why
    return res

def caught(r, look):
    """He stands on a rock in the guard's full view from before the guard comes to the middle."""
    while not 60 <= r.g.time() % MP.PERIOD <= 62: r.g.advance(0.2)
    q = T.spots_seen((-1070.0, 11600.0), 90.0)["rock"]; T.place(r.g, (q[2][0], -600.0, q[2][1]), 0.0); t = r.g.time()
    try:
        while r.g.time() < t + 40: r.step(5)
    except Out as e: print("  on rock %d: %s" % (q[1], e)); return {"caught: in his view on rock %d the dock guard goes for him" % q[1]: "bridge" in str(e)}
    return {"caught: in his view the dock guard goes for him": False}

def watcher(src, p):
    """Test copy: the dock guard stays in the middle and looks under the mansion with his head still; no guard minds the forbidden
    zone; he prints his script's own word for whether he sees 47 (bHitmanVisible: on with the engine's
    ObjectVisible, off 1 s after he lost him) every 0.2 s."""
    z = zipfile.ZipFile(src); out = {}
    for n in z.namelist():
        if not n.lower().endswith(".sdl"): continue
        t = z.read(n).decode("latin1").replace("\r\n", "\n"); u = t.replace('GetSceneInt("HitmanNotAllowedHere")', 'GetSceneInt("RR_NeverSet")')
        if n == T.MEMBER:
            for a, b, k in (("iRRGo = RRStop();", "iRRGo = 1;", 1), ('TrackLinkObj.PlayAnim("UB_LookAround"); }', 'TrackLinkObj.PlayAnim("Stand_Relaxed"); }', None), ('TrackLinkObj.PlayAnim("UB_StandGuard01"); }', 'TrackLinkObj.PlayAnim("Stand_Relaxed"); }', None),
                            ('TrackLinkObj.PlayAnim("UB_StandGuard02"); }', 'TrackLinkObj.PlayAnim("Stand_Relaxed"); }', None),
                            ("function int ValidateAttack(int rObject) {", 'function int ValidateAttack(int rObject) {\n\t\tif (rObject == iRefHitman)\n\t\t{\n\t\t\treturn 0;\n\t\t}', 1),
                            ("function RREnforcerPoll()\n\t{", 'function RREnforcerPoll()\n\t{\n\t\tif (iRRStops)\n\t\t{\n\t\t\tif (bHitmanVisible)\n\t\t\t{\n\t\t\t\tSystem.print("RRVIS yes");\n\t\t\t}\n\t\t\telse\n\t\t\t{\n\t\t\t\tSystem.print("RRVIS no");\n\t\t\t}\n\t\t}', 1)):
                assert u.count(a) == k if k else u.count(a) >= 1, (a, u.count(a)); u = u.replace(a, b)
        if u != t: out[n] = u.encode("latin1")
    testcopy.make(src, p, drop=tuple(os.path.basename(n) for n in out), scripts=out)

def pillars():
    """Does a leg of the house hide 47 from the dock guard? Pairs on the same rock: a spot behind a leg, a spot beside it with the way to
    his eyes free. The engine's own word (the script's ObjectVisible event) after 4 s in each; between them 47 is far off his view."""
    post = np.array((-1070.0, 11600.0)); pairs = []
    for n in range(2, 25):
        p = T.standing(n, edge=30.0)
        if not len(p): continue
        d = p - post; a = np.abs((np.degrees(np.arctan2(d[:, 0], d[:, 1])) - 90 + 180) % 360 - 180); h = T.hidden(p, tuple(post)) & (a < 50); c = np.array([T.clear(tuple(q), tuple(post), 30.0) for q in p]) & (a < 50)
        if not h.any() or not c.any(): continue
        k = p[h][np.hypot(*(p[h][:, None] - p[~h][None]).transpose(2, 0, 1)).min(1).argmax()]; pairs.append((n, k, p[c][np.hypot(*(p[c] - k).T).argmin()]))
    print("  %d pairs: rocks %s" % (len(pairs), [q[0] for q in pairs]), flush=True)
    old = T.build; T.build = lambda p, *a, **k: watcher(T.built(), p); rows = []
    try: r = T.Rig(god=True, seen=True, rounds=True, dress="pillars %x" % zlib.crc32(open(__file__, "rb").read()))            # (dress: only the cached level's name here)
    finally: T.build = old
    g = r.g
    try:
        w = MW.Watch(g); t = w.gs["bridge"]; g.capture_log(); far = (T.BEACH[0], -600.0, T.BEACH[2]); T.place(g, far, 90.0); g.advance(4.0)
        while abs((yaw_of(w) - 90 + 180) % 360 - 180) > 5 and g.time() < 60: g.advance(0.5)
        print("  he stands at %s, looks %s" % ([round(c) for c in w.snap()["g"]["bridge"][:3]], eyes(g, t)), flush=True)
        pairs = [(0, None, None)] + pairs
        for i, (n, hid, clr) in enumerate(pairs):
            got = {}
            for kind, q in ((("leg", hid), ("clear", clr)) if i % 2 else (("clear", clr), ("leg", hid))) + ((("away", clr),) if n in AWAY else ()):
                if n == 0: q = (869.0, 11884.0) if kind == "leg" else tuple(pairs[1][2])                 # controls: in the house, a floor between; on a rock in view
                T.place(g, (q[0], 110.0 if n == 0 and kind == "leg" else -600.0, q[1]), math.degrees(math.atan2(post[1] - q[1], post[0] - q[0])) + (180 if kind == "away" else 0)); t0 = g.time(); look = []; ev = []
                while g.time() - t0 < STAY:
                    g.advance(0.2); e = eyes(g, t); p = r.pos(); v = w.snap()["g"]["bridge"]; look.append((abs((e[0] - math.degrees(math.atan2(p[0] - v[0], p[2] - v[2])) + 180) % 360 - 180), e[2]))
                    for l in g.take_log():
                        m = re.search(r"RRVIS (yes|no)", l)
                        if m and (not ev or ev[-1][1] != m.group(1)): ev.append((round(g.time() - t0, 1), m.group(1)))
                last = ev[-1][1] if ev else "none"
                if n in (0, 3, 5, 13): r.shot("pillar_%d_%s" % (n, kind))
                got[kind] = (last, ev, round(max(x[0] for x in look[2:])), all(x[1] for x in look[2:]), r.pos().round().tolist())
            rows.append((n, got)); print("  rock %2d: behind the leg %s | beside it %s%s" % (n, got["leg"], got["clear"], " | there, camera turned away from him %s" % (got["away"],) if "away" in got else ""), flush=True)
    finally: r.close()
    ctl, rows = rows[0][1], [x[1] for x in rows[1:]]; fair = [x for x in rows if x["clear"][0] == "yes" and x["leg"][2] < 68]; hides = sum(x["leg"][0] == "no" for x in fair)
    print("  (last word of the engine, all its words with the second, degrees off his look, his head counts, 47)\n  %d of %d spots beside a leg are seen; behind the leg he is hidden in %d of those %d" % (sum(x["clear"][0] == "yes" for x in rows), len(rows), hides, len(fair)))
    aw = [x["away"][0] for x in rows if "away" in x]; print("  47 in full view, but the guard off screen: he sees 47 in %d of %d" % (aw.count("yes"), len(aw)))
    return {"pillars, control: in the house, behind its floor, he is hidden": ctl["leg"][0] == "no", "pillars: beside a leg the dock guard sees him": len(fair) >= 5, "pillars: a leg hides him from the dock guard": bool(fair) and hides == len(fair)}

def door_watcher(src, p, aside, high):
    """Test copy: every man with a round stays at his second spot (aside) or at his post; the two door men look `high` degrees up and
    down in all; nobody attacks 47 or minds the forbidden zone; the two print their script's own word for whether they see him."""
    z = zipfile.ZipFile(src); out = {}
    for n in z.namelist():
        if not n.lower().endswith(".sdl"): continue
        t = z.read(n).decode("latin1").replace("\r\n", "\n"); u = t.replace('GetSceneInt("HitmanNotAllowedHere")', 'GetSceneInt("RR_NeverSet")')
        if n == T.MEMBER:
            say = "".join('\t\tif (szNameThis.contains("%s"))\n\t\t{\n\t\t\tif (bHitmanVisible)\n\t\t\t{\n\t\t\t\tSystem.print("RRDOOR %s yes");\n\t\t\t}\n\t\t\telse\n\t\t\t{\n\t\t\t\tSystem.print("RRDOOR %s no");\n\t\t\t}\n\t\t}\n' % (m, m, m) for m in MP.LEVEL_EYES)
            for a, b, k in (("iRRGo = RRAway();", "iRRGo = %d;" % aside, 1), ("SetSight(140.0, %.1f);" % MP.EYES_HIGH, "SetSight(140.0, %.1f);" % high, 2),
                            ("function int ValidateAttack(int rObject) {", 'function int ValidateAttack(int rObject) {\n\t\tif (rObject == iRefHitman)\n\t\t{\n\t\t\treturn 0;\n\t\t}', 1),
                            ("function RREnforcerPoll()\n\t{", "function RREnforcerPoll()\n\t{\n" + say, 1)):
                assert u.count(a) == k, (a, u.count(a)); u = u.replace(a, b)
        if u != t: out[n] = u.encode("latin1")
    testcopy.make(src, p, drop=tuple(os.path.basename(n) for n in out), scripts=out)

def door():
    """The two men beside the front door (LEVEL_EYES): with their lower view they see 47 in his suit on the forecourt, right in front of
    them too, wherever they saw him with the stock view, and never on the rocks below."""
    seen_ = {}; res = {}; crc = zlib.crc32(open(__file__, "rb").read()); lost = []; low = []; n_ = 0; stock_low = 0; nod = 0.0
    for aside in (1, 0):
        for high in (90.0, MP.EYES_HIGH):
            old = T.build; T.build = lambda p, *a, **k: door_watcher(T.built(), p, aside, high)
            try: r = T.Rig(god=True, seen=True, rounds=True, dress="door %d %g %x" % (aside, high, crc))
            finally: T.build = old
            g = r.g
            try:
                w = MW.Watch(g); g.capture_log(); c = T.standing(14).mean(0); far = (c[0], -600.0, c[1]); T.place(g, far, 90.0); g.advance(12.0)       # (deep under the house, out of every door man's view)
                men = {m: next(n for n in w.gs if m in n) for m in MP.LEVEL_EYES}; at = {m: tuple(w.snap()["g"][n]) for m, n in men.items()}
                print("  %s, view %g high: %s" % ("aside" if aside else "at the road", high, {m: [round(c) for c in v[:4]] for m, v in at.items()}), flush=True)
                spots = [("yard", m, d, b, (at[m][0] + d * math.sin(math.radians(at[m][3] + b)), 115.0, at[m][2] + d * math.cos(math.radians(at[m][3] + b)))) for m in at for d in (120, 180, 230, 280, 340, 450, 700) for b in (0, -30, 30, -55, 55)]
                spots += [("rock", None, n, i, (q[0], -600.0, q[1])) for n in (1, 2, 6, 7, 8, 10) for i, q in enumerate(T.standing(n, edge=28.0, step=70.0))]
                for kind, m, d, b, q in spots:
                    to = at[m] if m else at[MP.LEVEL_EYES[0 if q[0] < 0 else 1]]
                    T.place(g, far, 90.0); word = {}
                    for _ in range(25):                      # until both have lost him (their word stays on for 1 s)
                        g.advance(0.2)
                        for l in g.take_log():
                            x = re.search(r"RRDOOR (\w+) (yes|no)", l)
                            if x: word[x.group(1)] = x.group(2)
                        if len(word) == 2 and set(word.values()) == {"no"}: break
                    else: raise RuntimeError("they still see him under the house: %s" % word)
                    T.place(g, q, math.degrees(math.atan2(to[2] - q[2], to[0] - q[0]))); g.advance(0.4); h = r.pos()
                    if (kind == "yard" and (h[1] < 60 or h[1] > 160)) or (kind == "rock" and h[1] < -670) or math.hypot(h[0] - q[0], h[2] - q[2]) > 60: continue      # no ground there
                    yes = set()
                    stock = kind == "yard" and high != 90.0 and seen_.get((aside, 90.0, kind, m, d, b))
                    for k in range(120 if stock else 9):     # at the edge of his view it depends on where his head just is: a whole look round (22 s) there
                        if k >= 9 and yes: break
                        g.advance(0.2)
                        for l in g.take_log():
                            x = re.search(r"RRDOOR (\w+) yes", l)
                            if x: yes.add(x.group(1))
                    seen_[aside, high, kind, m, d, b] = yes
                    if kind == "yard" and d == 230 and b == 0: r.shot("door_%d_%g_%s" % (aside, high, m))
            finally: r.close()
    for (aside, high, kind, m, d, b), yes in seen_.items():
        if high != 90.0 or (aside, MP.EYES_HIGH, kind, m, d, b) not in seen_: continue
        new = seen_[aside, MP.EYES_HIGH, kind, m, d, b]
        if kind == "yard":
            n_ += bool(yes)
            if yes and not new: lost.append((aside, m, d, b))
        else:
            stock_low += bool(yes)
            if new: low.append((aside, d, b, sorted(new)))
    print("  the forecourt: %d spots seen with the stock view, lost with the new one: %s\n  the rocks: %d spots seen with the stock view, still seen: %s" % (n_, lost or "none", stock_low, low or "none"))
    for m in MP.LEVEL_EYES:
        for aside in (1, 0): print("  %s, %s, straight ahead, distance: seen %s" % (m, "aside" if aside else "at the road", [(d, bool(seen_[aside, MP.EYES_HIGH, "yard", m, d, 0])) for d in (120, 180, 230, 280, 340, 450, 700) if (aside, MP.EYES_HIGH, "yard", m, d, 0) in seen_]))
    edge_ = [x for x in lost if x[0] == 1 and abs(x[3]) >= 50]                       # (aside, 50 degrees and more off to the side: they are to leave the forecourt free then)
    return {"door: 47 on the forecourt is seen where the stock view sees him (%d spots; %d lost at the edge of view while they stand aside)" % (n_, len(edge_)): n_ >= 15 and len(lost) == len(edge_) <= 3, "door: with the stock view they do see the rocks (the control)": stock_low >= 3, "door: with the new one nobody sees a rock": not low}

def wide_sight():
    """mansion_route.Sight with the yard and the cliff too (its own box begins at z 10500: the cliff's edge would not hide the yard)."""
    si = MR.Sight(T.INSTALLED); L = si.lev; tr, _, _ = MR.LM.triangles(L); door = lambda n: n.startswith("SDoor") and "Door" in n
    ok = {i: L.byid[i].get("BlockSight") == 1 and not door(L.byid[i].name) for i in np.unique(L.tri_obj)}
    k = np.all(tr.max(1) >= [-1700, -700, 7000], 1) & np.all(tr.min(1) <= [1700, 1100, 13200], 1) & ~L.tri_helper & np.array([ok[i] for i in L.tri_obj])
    si.t = tr[k].astype(float); si.lo, si.hi = si.t.min(1), si.t.max(1); return si

class Seen(Exception): pass

def w_flag(g): from test_syringe_sleep_saves import scene_int; return scene_int(g, "HitmanNotAllowedHere")

def front():
    """From the back of the yard, out of the men's 30 m, in his suit, mortal and visible, nobody's eyes switched off: over the bridge and the
    forecourt in through the front door up to the stairs ("front"), and down the slope on the right to the sand ("slope"). In the suit the
    whole yard is forbidden (the stock box NoGoTraidHQ1, x -903..3097, z 6820..13620). He walks upright through the yard as soon as the
    door men have stepped aside, and sneaks from the bridge / the slope's top on, by the recording, planned anew at every corner (stock
    sneak, 70 cm/s; the playtests' Contracts sneak is 133). Control: before the door men while they look at the road."""
    rec = json.load(open(REC)); si = wide_sight(); res = {}; top = math.degrees(math.asin(math.tan(math.radians(MP.EYES_HIGH / 2)))) + 1.0
    ways = {"front": ([(0, 0, 7400), (0, 0, 9640)], [(0, 0, 9640), (0, 60, 9900)] + MR.FRONT + MR.STAIRS[:3] + [MR.ON_STAIRS]),
            "slope": ([(0, 0, 7400), (0, 0, 8300), (120, 0, 8800), (230, -5, 9040)], [(230, -5, 9040), (300, -50, 9160), (390, -150, 9260), (417, -240, 9400), (385, -500, 9600), (385, -600, 9850)])}
    for name in [n for n in ("control", "front", "slope") if "--" + n in sys.argv] or ("control", "front", "slope"):
        yard, way = ways.get(name, ways["front"]); pts = MR.points(way); si.cache = {}; tm, _, by = MR.seen_table(rec, pts, si); seen = np.zeros((len(tm), len(pts)), bool)
        for n, v in by.items():                              # the door men's new view: nothing steeper than half of EYES_HIGH (atan(sin a), 0fdfd3ed)
            d = pts[None] - np.array([r["g"][n][:3] for r in rec])[:, None]
            seen |= v & (np.degrees(np.arctan2(np.abs(d[..., 1]), np.hypot(d[..., 0], d[..., 2]))) < top) if n.startswith("OutEntrance") else v
        corner = [int(np.linalg.norm(pts - np.array(q, float), axis=1).argmin()) for q in way]; end = len(pts) - 1; why = ""; ok = moved = False
        r = T.Rig(seen=True, rounds=True, ini=INI); g = r.g; w = MW.Watch(g); step = r.step; count = [0]; most = [0]; mb = Bin(r.plugins[1]); sus = g.plugin_handles[r.plugins[1]] + mb.exports["c47menu_sus"] - mb.base
        def look():
            s = w.snap(); bad = {n: v[4] for n, v in s["g"].items() if v[4] not in T.CALM}; bad.update({n: v[0] for n, v in T.men(g).items() if v[0] not in T.CALM})
            most[0] = max(most[0], struct.unpack("<I", g.p.read(sus + 16, 4))[0])
            if name == "control" and moved: print("    %6.1f s  meter %4d  zone %d  %s" % (s["t"], struct.unpack("<I", g.p.read(sus + 16, 4))[0], w_flag(g), {n: [round(c) for c in v[:4]] + [v[4]] for n, v in s["g"].items() if n in MP.LEVEL_EYES}), flush=True)
            if bad or r.hp() != r.hp0: raise Seen("%.1f s: %s%s" % (g.time(), dict(list(bad.items())[:4]), "" if r.hp() == r.hp0 else ", hurt"))
        def watched(n=1):
            p = step(n); count[0] += n
            if count[0] >= 9: count[0] = 0; look()
            return p
        def until(t):
            while g.time() < t: g.advance(0.2); look()
        def go(q):
            if name == "front" and abs(q[0]) < 60 and 10800 < q[2] < 10905: return r.pos()[2] > 10870 or r.walk((0.0, 10770.0)) or r.dist((0.0, 10770.0)) < 45   # the plan waits in the doorway: he waits before the door
            if name == "front" and r.pos()[2] < 10845 < q[2]:   # the front door (leaves at z 10840): stand before its middle, look at it, action, walk straight in
                for k in range(3):
                    r.walk((0.0, 10770.0)); r.turn_to((0.0, 10950.0)); g.press("action"); r.step(45); r.walk((0.0, 10905.0)); print("    %6.1f s  through the front door: %s" % (g.time(), r.pos().round().tolist()), flush=True)
                    if r.pos()[2] > 10870: break
                else: return False
            for k in range(4):                               # (what stops him is a door: he opens it)
                if r.walk((q[0], q[2])): return True
                g.press("action"); r.step(60)
            return False
        try:
            try:
                T.place(g, (yard[0][0], 10.0, yard[0][2]), 90.0); r.step = watched
                if name == "control":
                    while not 58 <= g.time() % MP.PERIOD <= 60: g.advance(0.2); look()
                    moved = True
                    for z in (10480.0, 10560.0): T.place(g, (0.0, 110.0, z), 90.0); until(g.time() + 10)
                else:
                    until((g.time() // MP.PERIOD + 1) * MP.PERIOD + 8.0); t0 = g.time(); ok = all(go(q) for q in yard[1:]); g.press("sneak"); r.step(6)
                    print("  %s: upright through the yard from %.0f to %.1f s, 47 at %s" % (name, t0, g.time(), r.pos().round().tolist()), flush=True); cur = 0
                    while ok and cur < end:
                        i = MR.plan(tm, seen, cur, end, 1, after=g.time() + 0.2)
                        if i is None: why = "no plan from %s at %.1f s" % (pts[cur].round().tolist(), g.time()); ok = False; break
                        off = int(np.argmax(i > cur)); until(float(tm[off])); nxt = min(c for c in corner if c > cur); j = off       # to the next corner, or to where the plan waits 3 s
                        while i[j] < nxt and not (abs(i[j + 15] - i[j]) <= 3 and i[j] > cur + 3): j += 1
                        cur = int(i[j]); ok = go(pts[cur]); print("    %6.1f s (plan %.1f)  at %s, for %s" % (g.time(), tm[j], r.pos().round().tolist(), pts[cur].round().tolist()), flush=True)
                    if ok: until(g.time() + 10)              # and 10 s after that
            except Seen as x: why = str(x); ok = False
            print("  %s: %s, 47 at %s at %.0f s, the meter at most %d of 1000%s" % (name, "there" if ok else "not there", r.pos().round().tolist(), g.time(), most[0], "; " + why if why else ""), flush=True); r.shot("front_" + name)
        finally: r.close()
        if name == "control": res["control: before the door men while they look at the road they go for him"] = moved and "OutEntrance" in why
        else: res["%s: from the back of the yard %s, nobody reacts" % (name, "to the stairs" if name == "front" else "down to the sand")] = ok and not why
    return res

def edge():
    """The owner's rule for the pillars: "47 will have to keep his body at a knife's edge to avoid being seen". The level as it is,
    the meter on, the dock guard in the middle, 47 stands still: right behind a leg the meter stays empty as long as the guard looks;
    beside it, in the open, it fills first, and only then does the guard come. (What a shoulder at the edge does is printed.)"""
    post = (-1070.0, 11600.0); spots = []; res = {}
    for n in range(2, 25):
        p = T.standing(n, edge=30.0)
        if not len(p): continue
        a = np.abs((np.degrees(np.arctan2(p[:, 0] - post[0], p[:, 1] - post[1])) - 90 + 180) % 360 - 180); h = T.hidden(p, post) & (a < 50)
        d = p - post; side = np.c_[-d[:, 1], d[:, 0]] / np.hypot(*d.T)[:, None]; free = lambda k: np.array([T.clear(tuple(q), post, 0.0) for q in p + side * k])
        half = ~h & ~free(0.0) & (free(22.0) ^ free(-22.0)) & (a < 50)
        if h.sum() < 4 or not half.any(): continue
        deep = p[h][np.hypot(*(p[h][:, None] - p[~h][None]).transpose(2, 0, 1)).min(1).argmax()]; o = np.array([T.clear(tuple(q), post, 30.0) for q in p]) & (a < 50); spots.append((n, deep, p[half][np.hypot(*(p[half] - deep).T).argmin()], p[o][np.hypot(*(p[o] - deep).T).argmin()] if o.any() else None))
    spots = sorted(spots, key=lambda x: math.dist(x[1], post))[:6]; print("  rocks %s" % [x[0] for x in spots], flush=True); rows = []; todo = [("behind", x[0], x[1]) for x in spots] + [("shoulder", x[0], x[2]) for x in spots[:4]] + [("open", x[0], x[3]) for x in spots if x[3] is not None][:4]; r = None
    try:
        for kind, n, q in todo:
            if r is None:
                r = T.Rig(god=True, seen=True, rounds=True, ini=INI); g = r.g; w = MW.Watch(g); mb = Bin(r.plugins[1]); sus = g.plugin_handles[r.plugins[1]] + mb.exports["c47menu_sus"] - mb.base
            far = (385.0, -600.0, 9850.0); T.place(g, far, 90.0); g.advance(12.0)        # (nobody sees the sand on the right: the meter empties)
            while True:                                      # until he has just come to the middle and looks under the house
                was = w.snap()["g"]["bridge"]; g.advance(0.2); v = w.snap()["g"]["bridge"]
                if math.hypot(v[0] - post[0], v[2] - post[1]) < 5 and abs((v[3] - 90 + 180) % 360 - 180) < 5 and abs((was[3] - 90 + 180) % 360 - 180) >= 5: break
            T.place(g, (q[0], -600.0, q[1]), math.degrees(math.atan2(post[1] - q[1], post[0] - q[0]))); before = struct.unpack("<I", g.p.read(sus + 16, 4))[0]; t0 = g.time(); top = 0; first = come = None; line = []
            while g.time() - t0 < 14:                        # he stays 14 s
                g.advance(0.1); v = w.snap()["g"]["bridge"]; m = struct.unpack("<I", g.p.read(sus + 16, 4))[0]
                if v[4] not in T.CALM: come = g.time() - t0; break
                if math.hypot(v[0] - post[0], v[2] - post[1]) > 20: break
                top = max(top, m); line.append((m, struct.unpack("<I", g.p.read(sus + 20, 4))[0] == w.gs["bridge"]))
                if m and first is None: first = g.time() - t0
            print("    the meter before %d; each second (* = another man): %s" % (before, " ".join("%d%s" % (a, "" if b or not a else "*") for a, b in line[::10])))
            rows.append((kind, n, top, first, come)); r.shot("edge_%s_%d" % (kind, n))
            print("  %-8s the leg on rock %2d at %s for %.1f s: meter up to %3d of 1000%s%s" % (kind, n, r.pos().round().tolist(), g.time() - t0, top, "" if first is None else ", starts at %.1f s" % first, "" if come is None else ", HE COMES at %.1f s" % come), flush=True)
            if come is not None: r.close(); r = None
    finally:
        if r: r.close()
    b = [x for x in rows if x[0] == "behind"]; h = [x for x in rows if x[0] == "open"]; seen_ = [x for x in h if x[2] or x[4] is not None]
    res["edge: still behind a leg the meter stays empty (%d of %d)" % (sum(x[2] == 0 and x[4] is None for x in b), len(b))] = len(b) >= 4 and all(x[2] == 0 and x[4] is None for x in b)
    print("  (a shoulder beside the leg: noticed %d times of %d)" % (sum(bool(x[2]) or x[4] is not None for x in rows if x[0] == "shoulder"), sum(x[0] == "shoulder" for x in rows)))
    res["edge: in the open beside it he is noticed (%d of %d)" % (len(seen_), len(h))] = len(seen_) >= 2 and len(seen_) == len(h)
    res["edge: and then the meter fills for a second or more before he comes"] = bool(seen_) and all(x[4] is None or (x[3] is not None and x[4] - x[3] >= 1.0) for x in seen_)
    return res

def yaw_of(w): return w.snap()["g"]["bridge"][3]

def main():
    if LIVE:                                                 # the film with the game's own sound: DSOAL in this install for the run
        import clip_garden_route as C; C.dsoal(True)
        try: return run()
        finally: C.dsoal(False)
    return run()

def run():
    ok = True
    for part in WANT:
        print("%s:" % part, flush=True); film = None
        if "--film" in sys.argv and part in STARTS:
            import clip_garden_route as C; film = C.film("sneak_" + part, live=LIVE)
        try: res = record() if part == "round" else pillars() if part == "pillars" else edge() if part == "edge" else door() if part == "door" else front() if part == "front" else cross("drain", blind=True) if part == "caught" else cross(part, film)
        except Exception as e:
            import traceback; traceback.print_exc(); res = {"%s ran (%s)" % (part, e): False}
        for k, v in res.items(): print("  %-90s %s" % (k, "ok" if v else "FAIL"))
        ok = ok and bool(res) and all(res.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
