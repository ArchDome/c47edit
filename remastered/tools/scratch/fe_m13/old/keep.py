"""Driving 47 with real keys over the west roof's fire escape of C1_1 (tools/rr_fire_escape.py), for test_fire_escape.py
and test_fire_escape_saves.py: the level copy, the spots, and a walker that keeps to 5 cm (the landings leave 47's 40 cm
box a 55 cm corridor; walklib's 70 cm targets are for streets)."""
import math, os, struct, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, foot_probe

u32 = headless.u32
CH = "C1_HongKong"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", CH, "C1_1.zip")
# every plugin with its settings, as the player has them: without c47turn's sprint modifier Run+W only walks
PLUGINS = [os.path.join(headless.GAME, "scripts", n + ".asi") for n in ("c47menu", "c47turn", "c47hud", "c47gfx")]
ASI = PLUGINS[0]
WALL = -4393.0                       # the west building's west wall
IN, OUT = -4435.0, -4498.0           # middle of the corridor along the wall / of the flights
N, S = 3800.0, 3597.0                # the landing's north end (top of the flight down) / south end (its foot)
ROOF = (-4300.0, 1900.0, 3700.0)
FLOORS = (1900, 1600, 1300, 1000, 700, 400, 100)
STREET = (-4750.0, 3700.0)


def level(stock=False):
    """(path, game-relative path): the test install's C1_1; the patch is put on top if that build lacks it.
    C47_FE_BASE: another built C1_1 without the stairs, to try a changed rr_fire_escape.py before a build.
    stock: the clean install's."""
    import shutil
    path, rel = headless.private_level(CH)
    src = os.environ.get("C47_FE_BASE") or os.path.join(headless.GAME, CH, "C1_1.zip")
    if stock: shutil.copy2(FRESH, path)
    else:
        import c47lvl as L, rr_fire_escape as F, testcopy
        lv = L.open_level(src)
        if any(o.name == F.NEW for o in lv.objects): shutil.copy2(src, path)
        else:
            assert F.apply(lv, "C1_1"), "rr_fire_escape.apply changed nothing"
            lv.save(path + ".a.zip")
            z = zipfile.ZipFile(path + ".a.zip"); sw = F.patch(z.read)
            assert sw, "rr_fire_escape.patch changed nothing"
            z.close()
            testcopy.make(path + ".a.zip", path, drop=[n for n in ("C1_1_BlueLotusMember.sdl", "C1_1_BlueLotusMemberGate.sdl",
                "C1_1_BlueLotusMemberPark.sdl", "C1_1_BlueLotusMemberStairs.sdl", "C1_1_BlueLotusPatrolGuard.sdl", "C1_1_BlueLotusInHeli.sdl")], scripts=sw)
            os.remove(path + ".a.zip")
    return path, rel.replace("\\", "/")


class Drive:
    def __init__(self, g, log=print):
        self.g = g; self.log = log; self.k = 30.0; self.sign = -1; self.held = False; self.rep = True; self.fast = False; self.locks = []; self.n = 0
        self.lost = 0.0                                         # seconds in which the game held 47: no part of a walk's time limit
        self.min_hp = None; self.seen_hp = None; self.on_hit = None; self.track = []; self.last = []      # last: (time, place, health), every 6 frames

    def pos(self):
        """His body's place, y at the soles ([hero+0x44]+8, 1 m up). hero_pos (+0x8e8) leads by a stride while he walks
        (up to 70 cm, measured 2026-12-25): no good on a landing."""
        x, y, z = struct.unpack("<3f", self.g.p.read(self.g.p.u32(self.g.hero() + 0x44) + 8, 12))
        return np.array((x, y - 100.0, z))
    def hp(self): return struct.unpack("<i", self.g.p.read(self.g.hero() + 0x3024, 4))[0]
    def state(self): return struct.unpack("<I", self.g.p.read(self.g.hero() + 0x3034, 4))[0]

    def locked(self):
        """The game's own control lock ([hero+0x3034] & 0x200, tasks/notes/fp-re.md): a cutscene holds 47, no key moves him."""
        return bool(self.state() & 0x200)

    def clock(self):
        """Game time in which 47 could move. A limousine scene holds him for 15.8 s, longer than go()'s 12: counted in, the
        limit ran out behind the scene and an open way read as "stuck" (12-27, landing 1600)."""
        return self.g.time() - self.lost

    def tick(self, n=1):
        """n frames of play. Frames in which the game holds 47 come on top and are noted in self.locks (from, to, place)."""
        while n > 0:
            t0 = self.g.time(); self.g.step(1); self.n += 1
            if self.locked() and self.pos()[1] > -5000.0:
                self.lost += self.g.time() - t0
                if not self.locks or self.locks[-1][1] is not None: self.locks.append([self.g.time(), None, self.pos().round().tolist()])
                elif self.g.time() - self.locks[-1][0] > 60: raise TimeoutError("the game has held 47 for 60 s at %s" % self.locks[-1][2])
            else:
                n -= 1
                if self.locks and self.locks[-1][1] is None:
                    self.locks[-1][1] = self.g.time(); self.log("   the game held 47 from %.1f to %.1f at %s" % tuple(self.locks[-1]))
            if self.held and self.rep and self.n % 3 == 0:
                for key in ("forward", "run") if self.fast else ("forward",):
                    vk, sc = self.g.KEYS[key]; u32.PostMessageW(self.g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
            h = self.hp()
            if self.pos()[1] < -5000.0: raise RuntimeError("he died")       # headless.hero prefers a living 47: with ours dead it
                                                                           # gives the level's parked one (4, -1e6, 28), health 150
            if self.seen_hp is not None and h < self.seen_hp:
                self.log("   HIT at %.1f: health %d -> %d at %s %s" % (self.g.time(), self.seen_hp, h, self.pos().round().tolist(),
                                                                        self.on_hit() if self.on_hit else ""))
            if h <= 0: raise RuntimeError("he died")
            self.seen_hp = h; self.min_hp = h if self.min_hp is None else min(self.min_hp, h)
            if self.n % 6 == 0: self.last = (self.last + [(round(self.g.time(), 1), self.pos().round().tolist(), h)])[-25:]
            self.track.append(tuple(self.pos()))

    def w(self, on):
        if on != self.held:
            (self.g.key_down if on else self.g.key_up)("forward"); self.held = on; self.rep = True

    def run(self, on):
        if on != self.fast: (self.g.key_down if on else self.g.key_up)("run"); self.fast = on

    def err_to(self, x, z):
        p = self.pos()
        return (math.degrees(math.atan2(z - p[2], x - p[0])) - (self.g.hero_yaw() + 180) + 180) % 360 - 180

    def mouse(self, px):
        n = max(1, int(math.ceil(abs(px) / 300.0)))        # (40 px a frame made every corner take 3-4 s)
        for _ in range(n): self.g.turn(px / n, 0, steps=1); self.tick(1)

    def face(self, x, z, tol=3.0):
        """Standing turn with the mouse."""
        for _ in range(25):
            e = self.err_to(x, z)
            if abs(e) < tol: return True
            y0 = self.g.hero_yaw(); px = self.sign * e * self.k
            self.mouse(px); last = None
            for _ in range(45):
                self.tick(1); y = self.g.hero_yaw()
                if last is not None and abs((y - last + 180) % 360 - 180) < 0.05: break
                last = y
            d = (self.g.hero_yaw() - y0 + 180) % 360 - 180; e2 = self.err_to(x, z)
            if abs(e2) > abs(e) + 1 and (e2 > 0) == (e > 0): self.sign = -self.sign
            elif abs(px) > 40 and abs(d) > 2: self.k = 0.6 * self.k + 0.4 * max(10.0, min(90.0, abs(px / d)))
        return abs(self.err_to(x, z)) < 4 * tol

    def go(self, x, z, tol=8.0, secs=12.0, run=False):
        """W to (x, z), small mouse corrections on the way. False: did not get there (the log says where he is).
        run: with the run key held."""
        if run:
            self.g.key_down("run")
            try: return self.go(x, z, tol, secs)
            finally: self.g.key_up("run")
        self.face(x, z); end = self.clock() + secs; best = 1e9; still = 0
        while self.clock() < end:
            p = self.pos(); d = math.hypot(x - p[0], z - p[2])
            if d < tol or (best < 25 and d > best + 3): self.w(False); self.tick(6); return True
            e = self.err_to(x, z)
            if abs(e) > 30 and d > 20: self.w(False); self.tick(4); self.face(x, z)
            self.w(True)
            if abs(e) > 2 and d > 25: self.g.turn(max(-30, min(30, self.sign * e * self.k * 0.12)), 0, steps=1)
            self.tick(1)
            still = still + 1 if d > best - 0.3 else 0; best = min(best, d)
            if still > 45: break
        self.w(False); self.tick(6)
        if best < 16: return True                                   # against a rail beside the mark
        p = self.pos(); self.log("   stuck: wanted (%.0f, %.0f), is at (%.0f, %.0f, %.0f)" % ((x, z) + tuple(p)))
        return False

    def flow(self, points, run=False, near=24.0, secs=20.0, turn=14.0):
        """W held all the way through the points [(x, z)...], the mouse turns him while he walks (as a player does): the next
        point when he is within `near` cm of one. Stands still to turn for more than 40 degrees. False: not there."""
        self.run(run)
        end = self.clock() + secs; i = 0
        try:
            while i < len(points):
                x, z = points[i]; p = self.pos(); d = math.hypot(x - p[0], z - p[2])
                if d < near: i += 1; continue
                if self.clock() > end:
                    self.log("   flow stuck: wanted (%.0f, %.0f), is at %s" % (x, z, p.round().tolist())); return False
                e = self.err_to(x, z)
                if abs(e) > 40: self.w(False); self.tick(2); self.face(x, z, tol=5.0); e = self.err_to(x, z)
                self.w(True)
                if abs(e) > 2: self.g.turn(self.sign * max(-turn, min(turn, e * 0.2)) * self.k, 0, steps=1)
                self.tick(1)
            return True
        finally:
            self.w(False)
            self.run(False)
            self.tick(4)

    def alt(self, down):
        """Left Alt. W's key repeat ends with it, as on a real keyboard (a repeat of W stops the jump's charge)."""
        self.rep = False
        lp = 1 | (0x38 << 16) | (1 << 29) | (0 if down else (3 << 30))
        u32.PostMessageW(self.g.hwnd, 0x0104 if down else 0x0105, 0x12, lp)

    def hop(self, x, z, hold=30, secs=3.0):
        """The full jump towards (x, z): Left Alt held `hold` frames, W with the release until he has landed."""
        self.face(x, z); y0 = self.pos()[1]
        self.alt(True); self.tick(hold); self.alt(False); self.tick(2); self.w(True); top = y0; ys = []
        for _ in range(int(secs * 30)):
            self.tick(1); y = self.pos()[1]; top = max(top, y); ys.append(y)
            if len(ys) > 12 and max(ys[-4:]) - min(ys[-4:]) < 0.5 and top > y0 + 20: break
        self.w(False); self.tick(10)
        return top - y0, self.pos()

    def flight_flow(self, y):
        """flight() in one go: round the opening's railing, down, back under the house wall."""
        ok = self.flow([(IN, N - 12), (OUT, N), (OUT, S + 25), (IN, S)])
        return bool(ok and abs(self.pos()[1] - (y - 300)) < 25)

    def out(self, flow=False):
        """The last flight, from the landing at y 400: W straight down the steps and on over the pavement, no hop."""
        ok = self.flow([(IN, N - 12), (OUT, N)]) if flow else self.go(IN, N) and self.go(OUT, N)
        self.face(OUT, S - 400); self.w(True); end = self.clock() + 8
        while ok and self.clock() < end and self.pos()[2] > 3420: self.tick(1)
        self.w(False); self.tick(10); p = self.pos()
        return bool(ok and p[1] < 40 and p[2] < 3500)

    def flight(self, y):
        """From the landing at y (anywhere in the corridor) down to the one 300 lower. True when he stands there."""
        # (the hop from the roof often ends on the first steps already: on down from there, not back up to the landing)
        ok = self.pos()[1] < y - 20 or (self.go(IN, N) and self.go(OUT, N))
        ok = ok and self.go(OUT, S, secs=15) and self.go(IN, S)
        p = self.pos()
        return bool(ok and abs(p[1] - (y - 300)) < 25)


def started(g):
    """The mission runs: the engine keeps 47's place. Under the briefing laptop it is still 0, 0, 0."""
    return float(np.abs(np.array(g.hero_pos())).sum()) > 1.0


def start_mission(g, state, wait, tries=8):
    """From the briefing laptop into the mission. state(): c47menu_sv_state; wait(secs). Its menu bit alone does not tell: C1_1's
    laptop plays the arrival behind it, shows no pointer then, and the Space pressed in it is lost (12-27: 4 of 4 games stood
    still; that the arrival ate the key is the likely reason, not seen). Raises when it does not start: with the laptop up, item messages sent to 47 crash the game (test_scope_zoom.give
    takes the message's number from the laptop's own table; hitmandlc+0xe5261)."""
    for _ in range(tries):
        if started(g) and not (state() >> 1) & 1: return
        print("the mission has not started yet"); g.briefing_power(); wait(4.0); g._hero = 0
    raise RuntimeError("the mission did not start: 47's place is %s, menu %d" % (tuple(g.hero_pos()), (state() >> 1) & 1))


def after_limousines(d, free=100.0):
    """Waits until both limousine scenes are over (each holds 47 for 15 s and refuses a save): two seen, or `free` seconds
    without one (the first can be over already; from a level's own start they came at 81 and 116 s)."""
    n0 = n = len(d.locks); t = d.clock()
    while len(d.locks) - n0 < 2 and d.clock() - t < free:
        d.tick(30)
        if len(d.locks) > n: n = len(d.locks); t = d.clock()


def place(g, pos, yaw=0.0):
    foot_probe.place(g, g.hero(), pos, yaw)
