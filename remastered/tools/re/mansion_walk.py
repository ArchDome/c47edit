"""C1_4: 47 sneaks through Lee Hong's mansion in his own suit, with real keys, on a plan (used by
tests/test_mansion_patrols.py and for video / pictures).

Lockstep games repeat exactly, so a first run records the men while 47 waits at the entrance, mansion_route finds the
way through that recording, and a second run walks it. Everything he does is key and mouse input except where he
starts: he is PLACED at the entrance. The men are only read. Anything but their peaceful routine = Seen.
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import mansion_route as MR, mansion_watch as MW, walklib

STRANGLE = 0x8000000                                      # hero +0x3034 while the strangle clip plays
CALM = {"Behave", "Guard", "RunRoute", "RRPatrol", "Idle", "StartingPoint", ""}


class Seen(Exception): pass


class Sneak:
    def __init__(self, g, zip_path, rec=None, sneak=True, log=print):
        self.g = g; self.w = walklib.Walk(g, lambda *a: 0, zip_path, log=lambda *a: None); self.log = log
        self.watch = MW.Watch(g); self.rec = rec; self.sneak = sneak; self.track = []; self.off = 0.0; self.late = 0.0; self.hp0 = self.w.hp(); self.gone = None
        self.T = None if rec is None else np.array([r["t"] for r in rec])

    def check(self):
        """Nobody (but self.gone, the victim) reacts, 47 unhurt, and the men are where the recording has them."""
        s = self.watch.snap(); p = self.w.pos(); self.track.append([s["t"], *map(float, p)])
        bad = {n: (v[4], *map(round, v[:4])) for n, v in s["g"].items() if v[4] not in CALM and (n != self.gone or "Attack" in v[4])}
        if bad: raise Seen("%.1f s: 47 at (%.0f, %.0f, %.0f): %s" % (s["t"], *p, bad))
        if self.w.hp() != self.hp0: raise Seen("%.1f s: 47 was hurt (%s -> %s)" % (s["t"], self.hp0, self.w.hp()))
        if self.rec:
            r = self.rec[int(np.argmin(np.abs(self.T - s["t"])))]["g"]
            self.off = max(self.off, max(math.dist(v[:3], r[n][:3]) for n, v in s["g"].items() if n in r and n != self.gone))
        return s

    def stance(self, sneak):
        """Sneak on / off. The key is a toggle (hero +0x3034 bit 0x40000 stays set after it is let go): press only when it differs."""
        for _ in range(3):
            if bool(self.g.p.u32(self.g.hero() + 0x3034) & 0x40000) == bool(sneak): return True
            self.w.cruise(False); self.g.press("sneak"); self.g.step(6)
        return False

    def wire(self):
        """The wire in hand from the item menu, upwards: 4 s with a full inventory (downwards 8), a player's few items 1 to 2. True = in his hand."""
        import test_quick_items as Q
        g, w = self.g, self.w; w.cruise(False); g.step(2); t0 = g.time(); bar = ""
        for _ in range(40):
            g.press("pageup"); g.step(1)
            try: bar = w.item_bar() or ""
            except (OSError, ValueError): continue
            if walklib.same_item(bar, "PianoWire"): break
        else: self.log("    no wire in the item menu"); return False
        Q.click(g)
        for _ in range(10):
            if self.armed(): self.log("    wire in hand after %.1f s" % (g.time() - t0)); return True
            g.advance(0.1); self.check()
        return False

    def armed(self):
        """Something in hand slot B (hero +0x250; its object is only called "Item"). walklib's held() reads hero +0x4c, which names the item in some
        rooms only: on the stairs and the top floor it said nothing while the HUD showed the wire (2026-12-26)."""
        try: return bool(self.g.obj(self.g.p.u32(self.g.hero() + 0x250)))
        except OSError: return False

    def garrote(self, who="TriadLeader", hold=0.6, tries=3, near=90.0):
        """47 stands behind `who`, wire in hand: small steps up to `near` cm (92 strangles, 106 misses), fire held `hold` s, and on letting GO the
        engine strangles (held on, nothing happens). Then the clip to its end, 5.8 s. Seconds it took, None = missed."""
        g, w = self.g, self.w; t0 = g.time(); w.cruise(False); g.step(9); self.turn_to(w.cpos(who), 8); self.gone = "LeeHong"      # hero_pos drops back when he stops
        gap = lambda: math.dist(w.pos()[[0, 2]], np.asarray(w.cpos(who))[[0, 2]])
        for k in range(tries):
            for _ in range(6):
                if gap() <= near - 12 * k: break
                w.cruise(True, False); g.step(6); w.cruise(False); g.step(9); self.check()
            self.log("    fire at %.0f cm, %.1f s" % (gap(), g.time())); t1 = g.time(); w.lclick(True)
            try:
                while g.time() - t1 < hold: g.step(3); self.check()
            finally: w.lclick(False)
            t1 = g.time()
            while g.time() - t1 < 0.5 and not w.dead(who): g.step(3); self.check()
            if w.dead(who): break
        else: return None
        while g.time() - t1 < 8 and self.busy(): g.step(3); self.check()
        took = g.time() - t0
        for _ in range(3): g.advance(0.2); self.check()          # the engine ends his death
        return took

    def turn_to(self, at, tol=15.0):
        """Turned to `at` with quick mouse strokes, as a player turns (walklib's face() takes 5 s for half a turn)."""
        g, w = self.g, self.w
        for _ in range(25):
            e = w.err(np.asarray(at, float))
            if abs(e) < tol: return True
            g.turn(getattr(w, "turn_sign", -1) * max(-90.0, min(90.0, e)) * w.kturn() * 0.8, 0, steps=1); g.step(8)
        return False

    def busy(self): return bool(self.g.p.u32(self.g.hero() + 0x3034) & STRANGLE)

    def hold(self, who):
        """B once, then wait: his hands close some frames later, and a second B (walklib's grab() after 5 frames) lets go again."""
        g, w = self.g, self.w
        for _ in range(3):
            g.press("laptop"); t = g.time()
            while g.time() - t < 1.5 and not w.dragging(): g.step(3); self.check()
            g.advance(0.6); self.check()
            if w.dragging(): return
        raise walklib.Fail("no hold of the body, %.0f cm away" % w.dist(w.cpos(who)))

    def haul(self, to, who="TriadLeader", secs=10.0):
        """Takes hold of the body (B), turns his back to `to` with one quick stroke, walks backwards there and lets go. Seconds it took.
        (walklib's _drag_walk turns in small slow strokes, and here the body slipped out of his hands every time.)"""
        g, w = self.g, self.w; t0 = g.time(); to = np.array(to, float); w.holster(); self.stance(False); self.hold(who); t1 = g.time()
        self.turn_to(2 * w.pos() - to, 12); start = w.pos(); u = (to - start) * [1, 0, 1]; far = float(np.linalg.norm(u)); u /= far
        self.log("    holds the body, %.1f s, 47 at %s" % (t1, start.round())); g.key_down("back")
        try:
            while float(np.dot(w.pos() - start, u)) < far - 20:
                g.step(3); self.check(); e = w.err(2 * w.pos() - to)
                if not w.dragging(): raise walklib.Fail("the body slipped out of his hands, %.1f s, 47 at %s" % (g.time(), w.pos().round()))
                if g.time() - t1 > secs: raise walklib.Fail("he does not get away with the body, 47 at %s" % w.pos().round())
                if 4 < abs(e) < 60 and np.linalg.norm((to - w.pos())[[0, 2]]) > 90: g.turn(getattr(w, "turn_sign", -1) * e * w.kturn() * 0.4, 0, steps=1)
        finally: g.key_up("back")
        g.step(9); g.press("laptop"); g.advance(0.5); self.check(); return g.time() - t0

    def follow(self, pts, idx, end=None, run=None):
        """Be at route point idx[time] at every time of the recording, until the plan's last point is reached. run: he runs
        (True) or sneaks (False) all the way; None = he runs across the living room only."""
        if idx[-1] < idx[0]: pts = pts[::-1]; idx = len(pts) - 1 - np.asarray(idx)              # always forwards
        u = pts[-1] - pts[-2]; pts = np.vstack([pts, [pts[-1] + u * i for i in range(1, 10)]])       # a little beyond the end, to steer by
        g, w = self.g, self.w; goal = idx[-1]; cur = int(idx[max(0, np.searchsorted(self.T, g.time()) - 1)]); last = self.T[-1] if end is None else end
        k = 0; lead = 0; mark = None; fast = MR.running(pts) if run is None else np.full(len(pts), run)
        try:
            while g.time() < last:
                i = min(len(idx) - 1, int(np.searchsorted(self.T, g.time()))); want = int(idx[i])
                p = w.pos(); lo, hi = max(0, cur - 12), min(len(pts), cur + 13)
                d = np.linalg.norm((pts[lo:hi] - p) * [1, 0.3, 1], axis=1); cur = lo + int(np.argmin(d))
                self.late = max(self.late, float(np.linalg.norm(pts[want] - p)))
                at = cur - lead                                           # hero_pos runs ~55 cm ahead of his body while he moves and drops back when he stops
                if at >= goal or (want == goal and at >= goal - 1): return True
                if want > at:                                             # ahead of the plan he waits
                    if mark is None or math.dist(mark[1], p) > 25: mark = (g.time(), list(p))
                    elif g.time() - mark[0] > 0.8:                      # a door: open it as a player does
                        w.cruise(False); g.press("action"); w.tick(12); mark = None; self.doors = getattr(self, "doors", 0) + 1; self.check()
                    aim = pts[min(cur + 4, len(pts) - 1)]
                    run = bool(fast[min(cur + 1, len(fast) - 1)])
                    if self.sneak: self.stance(not run)
                    e = w.err(aim)
                    if abs(e) > 100: w.cruise(False); lead = 0; w.face(aim, tol=15)
                    else:
                        if abs(e) > 3: g.turn(getattr(w, "turn_sign", -1) * e * w.kturn() * 0.7, 0, steps=1)
                        w.cruise(True, run); lead = 4
                else: w.cruise(False); lead = 0; mark = None
                w.tick(3); k += 1
                if k % 2 == 0: self.check()
            return False
        finally:
            w.cruise(False)                      # still sneaking: a man within 2 m does not notice a sneaking 47 behind him
