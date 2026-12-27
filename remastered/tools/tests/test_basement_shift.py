"""Automated headless test: C1_4, the change of guard at Agent Smith's door (switch basement_shift, tools/rr_basement_shift.py;
tasks/notes/basement-shift.md). Needs a build with basement_shift and guard_escort on and the coin of branch coin-shop.

47 is in his suit, god on (a shot does not end the run), VISIBLE. He is PUT into the niche by the door (the way there is not part
of this test); from there on only real keys: sneak, mouse, coin key, use key. One game per case:
  watch    47 far away: three changes in a row; the two men swap every time, at least 45 s apart, nobody off his feet
  mouth    47 stands where he throws from, from the moment the new man sets off until the answer is said: nobody sees him
  coin     coin past the talking men: both turn, 47 sneaks to the door, in, and shuts it; nobody has seen him, both men go on;
           prints how long the door took and how much time was left
  nocoin   the same walk without a coin: seen
  early    the coin while they still walk up, then the same walk: seen
  dead     the man on his round dies: the other stays at the door for 90 s, and no change starts
  smith    RR_SmithRef set in the middle of a change: it stops, the door guard is back at the door; cleared: changes go on
  wayin    (basement_way) from the hall by the stairs' door, real keys all the way: through the door behind the upstairs guard, waits on
           the stairs for the answer of the code phrase, past the stairs guard, into the niche's corner. Nobody has seen him
  waylate  the same, but he sets off 5 s later in the hall and 3 s later on the stairs: unseen too
  waystay  the same way at the wrong moment (the stairs guard is at his post): seen
  wayout   after the real escape (as in run) Smith has left the door open and nobody stands at it; after the next answer 47 leaves the cell
           by himself and goes back up into the hall. Nobody has seen him
  run      the real escape: 47 talks to Smith, who is freed and runs; who shoots, for how long, and whether 47 in the cell's corner is seen
  save     (level list, own profile) F5 in the middle of the talk, F9: both in the routine again and one more change completes
python tests/test_basement_shift.py [case ...] [--sound]     exit 0 = pass
  --sound  with Sound.dll: guards hear 47's steps (footstep_turn) only then. Without it as before
"""
import math, os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import numpy as np
import headless, walklib, rr_basement_shift as R, basement_shift as P

RUN_ALONE = True
SOUND = "--sound" in sys.argv
STOCK = "--stock-sneak" in sys.argv                # 47 as a player without Contracts has him: he sneaks at about 75 cm/s
MUTATE = [("feature_off", "basement_shift"), ("feature_off", "basement_way")]
CASES = ("watch", "mouth", "coin", "nocoin", "early", "dead", "smith", "wayin", "waylate", "waystay", "wayout", "run", "save")
PLUG = os.path.join(TOOLS, "test-results", "basement_shift_plugins" + ("_2" if os.environ.get("C47_GAME") else "")); ASI = os.path.join(PLUG, "c47menu.asi")
SNEAK = 133.0                                     # cm/s
AHEAD, GAIN = 7, 0.2                              # how he steers on foot: 10 cm steps ahead on the line, part of the error a tick
AIM, HOLD, LEAVE = 291.0, 0.45, 3.0              # degrees, s (basement_shift.py), s from the coin's landing until 47 sets off
THROW = (2118.0, -487.0, 2305.0)                 # the niche's mouth, where the coin clears the corner
INSIDE = (1945.0, -600.0, 2075.0)                # beside Smith, who kneels right behind the door, and clear of its swing
KEYWAY = [(2060.0, -500.0, 2328.0), (1920.0, -590.0, 2328.0), (1858.0, -600.0, 2328.0)]     # on foot before the cell's door (it lies 50 cm deep in the wall, 1 m wide)
LEAF = (1815.0, 2215.0)                          # the open door's leaf: looking at it he can shut it
FAR = (1850.0, -600.0, 2050.0)                   # (watch) inside Smith's cell, door shut: out of everybody's sight


def plugin():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(walklib.ASI, ASI)
    ini = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = re.sub(r"(?ms)^\[Coin\].*?(?=^\[|\Z)", "", ini) + "\n[Coin]\nEnabled=1\nShop=0\nVisible=1\nThrowCm=1200\nNearCm=500\nHoldMs=800\n"
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(ini)
    if os.path.exists(walklib.TURN_ASI): shutil.copy2(walklib.TURN_ASI, os.path.join(PLUG, "c47turn.asi")); shutil.copy2(os.path.join(headless.GAME, "scripts", "c47turn.ini"), PLUG)


def level():
    """C1_4 as the owner has it: with Contracts' sneak clips, which the installer adds (SNEAK; without them 47 sneaks at about 75)."""
    from anm_crouch_port import CONTRACTS
    if STOCK or not os.path.exists(CONTRACTS): print("47 has the game's own slow sneak"); return "C1_HongKong/C1_4.zip"
    import test_walk_feet; return test_walk_feet.ported_level()


def has_way():
    """basement_way is in the installed level."""
    import zipfile
    with zipfile.ZipFile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")) as z: return b"state RRWay()" in z.read(R.RED)


class Basement:
    def __init__(self, g):
        self.g = g; g.KEYS["y"] = (0x59, 0x15); g.capture_log(); self.log = []
        self.w = walklib.Walk(g, lambda n, *a: g.plugin_call(ASI, n, a), os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")); self.find()
    def find(self):
        self.men = {}
        for t in self.g.characters():
            n = self.g.p.cstr(self.g.p.u32(self.g.p.u32(t + 0x44) + 0x34), 64) or ""
            for k, v in R.MEN.items():
                if n.endswith(v): self.men[k] = t
        assert len(self.men) == 2, "the two guards are not in the level"
    def state(self, k):
        vm = self.g.p.u32(self.men[k] + 0xa43); return (self.g.p.cstr(self.g.p.u32(vm + 0xb9), 96) or "").split(".")[-1] if vm else ""
    def on_round(self, name):
        """The man with this name walks his small round: nothing has taken him out of it (47 told to leave: DenyAccess, RRDoorWatch)."""
        import test_checkpoint as tc, test_saves_alert as ta
        return any(n.endswith(name) and (ta.state(self.g, t) or "").endswith("RRWay") for n, t in tc.chars(self.g).items())
    def yaw(self, k):
        m = struct.unpack("<3f", self.g.p.read(self.g.p.u32(self.g.p.u32(self.men[k] + 0x44) + 4), 12)); return math.degrees(math.atan2(-m[0], -m[2])) % 360
    def off(self, k, spot):
        """How far spot is from where man k faces (degrees)."""
        p = self.g.char_pos(self.men[k]); return abs((math.degrees(math.atan2(spot[0] - p[0], spot[2] - p[2])) - self.yaw(k) + 180) % 360 - 180)
    def scene(self, n): return self.w.scene_int(n)
    def set_scene(self, n, v):
        g = self.g; mgr = g.p.u32(g.sysinterface() + 0x59); st = g.remote.call(self.w._vf(mgr, 0x30), (), this=mgr)
        g.remote.call(self.w._vf(st, 0x68), (g.remote.alloc(n.encode() + b"\0"), v, 2), this=st)
    def lines(self): self.log += self.g.take_log(); return self.log
    def seen(self): return bool(self.scene("RR_TrespassWarnings") or self.scene("RR_Escorter") or any("Escort" in self.state(k) or "Attack" in self.state(k) for k in (1, 2)))
    def phase(self, want, secs):
        end = self.g.time() + secs
        while self.g.time() < end:
            if self.scene("RR_ShPhase") == want: return True
            self.g.advance(0.1)
        return False
    def at_door(self): return next((k for k in (1, 2) if math.hypot(self.g.char_pos(self.men[k])[0] - R.POST[0], self.g.char_pos(self.men[k])[2] - R.POST[2]) < 70), 0)
    def landings(self):
        k = self.g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        a = self.g.remote.call(k, (self.g.plugin_handles[ASI], self.g.remote.alloc(b"c47menu_coin\0"))); return struct.unpack("<8I", self.g.p.read(a, 32))
    def go(self, points, tol=25.0):
        for p in points: self.w.walk_to(p, tol=tol, secs=12.0)
    def camera(self):
        """The way the camera looks, 0 = +z, 90 = +x: the coin flies that way."""
        k = self.g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        v = struct.unpack("<3f", self.g.p.read(self.g.remote.call(k, (self.g.plugin_handles[ASI], self.g.remote.alloc(b"c47menu_fpview\0"))), 12)); return math.degrees(math.atan2(v[0], v[2])) % 360
    def look_to(self, way, tol, wait=0.5):
        """Turn by the mouse until the camera looks that way; returns the degrees left."""
        sign = 1; e = (way - self.camera() + 180) % 360 - 180
        for _ in range(8):
            if abs(e) < tol: break
            for _ in range(12): self.g.turn(sign * e * self.w.kturn() / 12, 0.0, steps=1); self.g.step(1)      # as quick as a hand
            self.g.advance(wait); was, e = e, (way - self.camera() + 180) % 360 - 180
            if abs(e) > abs(was) + 1: sign = -sign
        return e
    def throw(self):
        # put on the spot; aimed by the mouse until the CAMERA looks the way he throws (it lags 40 degrees behind 47 after he is put somewhere)
        from test_suspicion import place
        a = math.radians(AIM); place(self.g, THROW, math.degrees(math.atan2(math.cos(a), math.sin(a)))); self.g.advance(0.9); e = self.look_to(AIM, 2.0)
        print("   47 throws from %s, %.0f degrees off" % (self.w.pos().round(), e))
        n = self.landings()[1]; self.g.hold("y", HOLD); end = self.g.time() + 3
        while self.landings()[1] == n and self.g.time() < end: self.g.step(2)
        w = self.landings(); spot = [struct.unpack("<f", struct.pack("<I", v))[0] for v in w[4:7]]; print("   coin heard at %s, worked out %s" % (np.round(spot), "(1408, 2546)")); return w[1] > n and math.dist((spot[0], spot[2]), (1408, 2546)) < 300
    def stroll(self, way, near=30.0, secs=12.0, leaf=None, pull=False):
        """W held down all the way and the mouse steering, as a player walks: along the points of way, looking a little ahead of himself on the
        line. (Aiming at each point in turn made him circle it at 133 cm/s, he cannot turn that sharp.) leaf (x, z): a shut door on the way.
        "Open door" only comes up right before it (measured: at 30 cm, not at 70), so he walks up to it and presses the use key there. pull: it
        opens towards him, so he takes a step back out of its swing. Held up by something for a second: a short step back."""
        g, w = self.g, self.w; end = g.time() + secs; door = self.door_at((leaf[0], w.pos()[1], leaf[1])) if leaf else 0; press = 0.0; self.used_at = None; self.caught = 0
        line = [w.pos()]
        for p in way:
            a = np.array(line[-1], float); d = np.array(p, float) - a; n = max(1, int(math.hypot(d[0], d[2]) / 10)); line += [a + d * k / n for k in range(1, n + 1)]
        line = np.array(line); cur = 0; mark = (g.time(), w.pos())
        try:
            while True:
                q = w.pos(); part = line[cur:cur + 25]; cur += int(np.argmin(np.hypot(part[:, 0] - q[0], part[:, 2] - q[2])))
                if math.hypot(line[-1][0] - q[0], line[-1][2] - q[2]) < near: break
                if g.time() > end: raise walklib.Fail("stuck on the way to %s at %s" % (np.round(line[-1]), q.round()))
                e = w.err(line[min(len(line) - 1, cur + AHEAD)])
                if leaf and self.used_at is None and g.time() >= press and math.hypot(leaf[0] - q[0], leaf[1] - q[2]) < 65:
                    g.key_down("action"); w.tick(3); g.key_up("action"); w.tick(6); press = g.time() + 0.3
                    if g.p.u32(door + 0x7d) < 2: self.used_at = g.time()         # this door, not one a patrol opens meanwhile
                    if pull and self.used_at: w.cruise(False); g.hold("back", 0.6); g.advance(0.6); mark = (g.time(), w.pos()); continue
                if abs(e) > 60:                             # a sharp bend: he stops and looks there first
                    w.cruise(False); t = line[min(len(line) - 1, cur + AHEAD)]; self.look_to(math.degrees(math.atan2(t[0] - q[0], t[2] - q[2])), 12.0, 0.2); mark = (g.time(), q)
                elif math.dist(mark[1], q) > 8: mark = (g.time(), q)
                elif g.time() - mark[0] > 1.0: self.caught += 1; w.cruise(False); g.hold("back", 0.3); mark = (g.time(), w.pos())
                w.cruise(True)
                if 3 < abs(e) <= 60: g.turn(getattr(w, "turn_sign", -1) * e * w.kturn() * GAIN, 0.0, steps=1)
                w.tick(3)
        finally: w.cruise(False)
    def doors(self):
        """{door object: state}, all doors of the level: 0 / 1 opening / open, 2 / 3 closing / closed (test_doors_stay_open)."""
        if not hasattr(self, "all_doors"):
            import test_doors_stay_open as D
            self.all_doors = [d for d, _ in D.doors(self.g)]
        return {d: self.g.p.u32(d + 0x7d) for d in self.all_doors}
    def door_at(self, spot):
        """The door nearest to spot (others, on the patrols' ways, open and shut meanwhile)."""
        from test_saves_special_bodies import door_world
        return min(self.doors(), key=lambda d: math.dist(door_world(self.g, d)[0], spot))
    def cell_door(self): return self.door_at((1857.0, -600.0, 2245.0))
    def door_in(self):
        """From the niche to the cell with the door shut behind him, all by keys. Seconds: (at the door, inside, shut)."""
        g = self.g; t0 = g.time(); was = self.doors(); front = 1850.0
        self.stroll(KEYWAY[:-1] + [(front - 50.0, -600.0, 2332.0)], near=20.0)       # the door lies 50 cm deep in a gap 1 m wide: he stands before it, then goes in straight
        for n in range(6):                                  # measured once he has settled: letting go of W takes his place back by up to 50 cm
            g.advance(0.3); p = self.w.pos(); off = p[0] - front; print("   before the cell's door: 47 at %s" % p.round())
            if abs(off) < 20: break
            self.look_to(270.0 if off > 0 else 90.0, 12.0, 0.2); g.hold("forward", 0.25 + 0.1 * n)
        self.look_to(180.0, 8.0, 0.2)
        self.stroll([(1850.0, -600.0, 2200.0), INSIDE], near=28.0, leaf=(1850.0, 2247.0)); t1, t2 = self.used_at or t0, g.time(); now = self.doors()
        c = self.cell_door(); mine = [c] if was[c] > 1 and now[c] < 2 else []; self.shut = False
        for n in range(4):                                  # the key takes the door only when he looks at it: look again, a little further each time
            p = self.w.pos(); self.look_to(math.degrees(math.atan2(LEAF[0] - p[0], LEAF[1] - p[2])) + (0, 12, -12, 20)[n], 6.0, 0.2); g.press("action"); end = g.time() + 1.5
            while mine and not self.shut and g.time() < end: g.advance(0.1); now = self.doors(); self.shut = all(now[d] == 3 for d in mine)
            if self.shut or not mine: break
        print("   the cell's door: opened %d, shut %s after %d tries, 47 at %s" % (len(mine), self.shut, n + 1, self.w.pos().round())); return t1 - t0, t2 - t0, g.time() - t0


def case_door(b, kind):
    g, w = b.g, b.w; res = {}
    b.doors(); w.place(P.WAIT); g.key_down("sneak"); g.advance(1.0); res["unseen in the niche"] = not b.seen()
    res["a change starts"] = b.phase(1, 80)
    if kind != "early": res["they talk"] = b.phase(2, 15)
    b.go([P.HIDE]); res["unseen in its mouth"] = not b.seen(); t0 = g.time()
    if kind != "nocoin":
        res["the coin lands"] = b.throw(); land = g.time(); g.advance(max(0.0, LEAVE))
        turned = [round(b.off(k, P.WAY[-1])) for k in (1, 2)]; print("   the door is %s degrees off their faces" % turned)
        if kind == "coin": res["both backs turned"] = min(turned) > 70
    if kind == "early": b.phase(2, 10); g.advance(1.5)
    try: at, inside, shut = b.door_in()
    except walklib.Fail as e:
        if kind == "coin": raise
        print("   he did not get in: %s" % e); return dict(res, seen=b.seen())
    print("   47: at the door %.1f s, inside %.1f s, shut %.1f s" % (at, inside, shut))
    p = w.pos(); was = b.seen(); g.key_up("sneak")
    if kind == "coin":
        left = land + R.LOOK - g.time(); print("   time to spare: %.1f s (3 wanted)" % left)
        res["3 s to spare"] = left >= 3.0; res["47 is in the cell, clear of the door's swing"] = p[2] < 2140 and p[1] < -550; res["the door is shut"] = b.shut; res["nobody saw him"] = not was
        res["the men go on"] = b.phase(4, 35) or b.phase(0, 1); g.advance(10.0); res["still nobody"] = not b.seen(); res["the other man has the door"] = b.at_door() == 2
    else: res["seen"] = was
    return res


def thin(way, step=120.0):
    """A route of the simulation as a few points to walk to: every 1.2 m, corners kept."""
    out = [way[0]]
    for a, p, q in zip(way, way[1:], way[2:]):
        bend = abs((p[0] - a[0]) * (q[2] - p[2]) - (p[2] - a[2]) * (q[0] - p[0])) > 1.0
        if bend or math.dist(out[-1], p) >= step: out.append(p)
    return out[1:] + [way[-1]]


def answered(b, secs=150):
    """Until the next answer of the code phrase is over (RRWay's and the player's cue)."""
    old = b.w.scene_int("RR_ShDuty") or 1; end = b.g.time() + secs
    while b.g.time() < end:
        if (b.scene("RR_ShDuty") or 1) != old: return True
        b.g.advance(0.1)
    return False


def through(b, way, door, tol=30.0):
    """Along `way`, through the door at `door`."""
    way = [(3672.0, p[1], 2535.0) if tuple(p[::2]) == (3660.0, 2500.0) else p for p in thin(way)]      # past the open leaf of the stairs' door, then down
    b.stroll(way, tol, 60.0, leaf=(3512.0, 2550.0) if door[0] > 3000 else (1850.0, 2247.0))
    if b.used_at is None: raise walklib.Fail("no door opened at %s" % (np.round(door),))


def case_way(b, kind):
    import basement_route as Q
    g, w = b.g, b.w; rt = Q.Route(); res = {}; t0 = g.time()
    first, then = rt.way(Q.HALL, Q.DOOR, Q.STAIRS, clear=4.0), thin(rt.way(Q.STAIRS, P.WAIT, clear=4.0))      # before the clock counts: the game runs on meanwhile
    if kind != "waystay":
        w.place(Q.HALL); g.key_down("sneak"); res["an answer"] = all([answered(b) for _ in range(3)])
        g.advance(R.WAY_HALL[4] + (7.0 if kind == "waylate" else 2.0))                       # the third: the hall guard's first round after a start goes by his own clock (OWN)
        through(b, first, Q.DOOR); res["unseen on the stairs"] = not b.seen(); res["the hall guard did not speak to him"] = b.on_round("HallRBsmtStrs2")
    else: w.place(Q.STAIRS); g.key_down("sneak")
    res["the next answer"] = answered(b); g.advance({"wayin": 1.0, "waylate": 4.0, "waystay": 32.0}[kind]); t0 = g.time()
    b.stroll(then, 30.0, 60.0); print("   stairs to the corner %.1f s" % (g.time() - t0)); was = b.seen(); g.key_up("sneak"); print("   he sneaked at %.0f cm/s" % (sum(math.dist(x, y) for x, y in zip(then, then[1:])) / (g.time() - t0)))
    if kind == "waystay": return dict(res, seen=was)
    res["nobody saw him"] = not was; res["he is in the corner"] = math.dist(w.pos(), P.WAIT) < 60; return res


def case_wayout(b):
    import basement_route as Q
    g, w = b.g, b.w; rt = Q.Route(); cell = (1850.0, -600.0, 2130.0); down, up = rt.way((1900.0, -600.0, 2380.0), Q.STAIRS, clear=4.0), thin(rt.way(Q.STAIRS, Q.DOOR, Q.HALL, clear=4.0)); res = case_run(b); door = g.p.u32(b.cell_door() + 0x7d) == 1
    w.place(cell); g.key_down("sneak"); res.update({"Smith left the door open": door, "an answer": answered(b)}); g.advance(1.0); t0 = g.time()
    b.stroll([(1862.0, -600.0, 2200.0), (1862.0, -600.0, 2335.0)] + thin(down), 30.0, 60.0); print("   cell to the stairs %.1f s" % (g.time() - t0)); res["unseen to the stairs"] = not b.seen()
    end = g.time() + 90; old = len(b.lines())
    while g.time() < end and not any("RRWAY goes 2" in l for l in b.lines()[old:]): g.advance(0.25)
    res["the hall guard goes for his walk"] = g.time() < end; g.advance(1.5)
    b.stroll([p for p in up if p[0] > 3600 and p[2] < 2450] + [(3664.0, 0.0, 2580.0), (3560.0, 0.0, 2556.0), (3490.0, 0.0, 2556.0), (3385.0, 0.0, 2550.0), (3385.0, 0.0, 2300.0)], 30.0, 60.0,
             leaf=(3512.0, 2550.0), pull=True)               # wide round the wall's end by the door, and clear of the hall's east wall; g.key_up("sneak"); g.advance(2.0)
    res["nobody saw him"] = not b.seen(); res["he is in the hall"] = w.pos()[1] > -30; return res


def case_run(b):
    """What happens in the real escape (nobody has seen this in a game): prints it; fails only on what must hold."""
    g, w = b.g, b.w; w.place((1850.0, -600.0, 2100.0)); g.advance(1.0); cia = min(g.characters(), key=lambda c: math.dist(g.char_pos(c), (1791, -602, 1993)) + (1e6 if c == g.hero() else 0))
    w.face(g.char_pos(cia), tol=10.0); g.press("action"); end = g.time() + 90
    while g.time() < end and not b.scene("RR_SmithRef"): g.press("esc"); g.advance(1.0)
    res = {"Smith runs": bool(b.scene("RR_SmithRef"))}; w.place((1680.0, -600.0, 2140.0)); g.key_down("sneak"); t0 = g.time()      # (put there: the rack stops the walker); end = t0 + 200
    while g.time() < end and not b.scene("RR_SmithOut"): g.advance(0.5)
    print("   Smith out of the front door after %.0f s; 47 seen so far: %s" % (g.time() - t0, b.seen())); res["he gets out"] = bool(b.scene("RR_SmithOut")); res["47 in the cell's corner unseen"] = not b.seen()
    for l in b.lines():
        if "RRSMITH" in l or "RRSHIFT" in l: print("     ", l.strip()[-70:])
    res["the change goes on"] = b.phase(1, 100); way = has_way(); res["nobody at the empty cell" if way else "the change goes on at the empty cell"] = b.at_door() == 0 if way else b.phase(0, 40); g.key_up("sneak"); return res


def case_watch(b):
    g = b.g; b.w.place(FAR); res = {}; duty = [1]; at = []; end = g.time() + 260
    while g.time() < end and len(duty) < 4:
        g.advance(0.25); d = b.scene("RR_ShDuty") or 1
        if d != duty[-1]: duty.append(d); at.append(g.time())
    g.advance(10.0); print("   duty %s at %s s" % (duty, np.round(at, 1)))      # he is at the door 6 to 8 s after the change of duty
    res["three changes, taking turns"] = duty == [1, 2, 1, 2]; res["a minute apart"] = len(at) == 3 and all(45 < q - p < 80 for p, q in zip(at, at[1:]))
    res["the new man is at the door"] = b.at_door() == 2; res["both in the routine"] = all(b.state(k) == "RRShift" for k in (1, 2)); return res


def case_mouth(b):
    from test_suspicion import place
    g = b.g; b.w.place(P.WAIT); g.key_down("sneak"); res = {"a change starts": b.phase(1, 80)}; place(g, THROW, -90.0); end = g.time() + 40; seen = None
    while b.scene("RR_ShPhase") in (1, 2, 3) and g.time() < end:
        if seen is None and b.seen(): seen = b.scene("RR_ShPhase"), [round(b.yaw(k)) for k in (1, 2)]; print("   seen in phase %s, they look %s" % seen)
        g.advance(0.1)
    res["it goes on to the swap"] = b.scene("RR_ShDuty") == 2 or b.phase(4, 1); res["nobody saw him"] = seen is None; return res


def case_dead(b):
    g = b.g; b.w.place(FAR); g.advance(5.0); t = b.men[2]
    import test_checkpoint as tc
    die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
    code = bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1); g.advance(4.0); res = {"he is dead": bool(g.p.read(t + 0x76e, 1)[0])}; away = 0
    for _ in range(90): g.advance(1.0); away += b.at_door() != 1 or b.scene("RR_ShPhase") != 0
    res["the other keeps the door"] = away == 0; return res


def case_smith(b):
    g = b.g; b.w.place(FAR); res = {"they talk": b.phase(2, 100)}
    way = has_way(); b.set_scene("RR_ShFreed", int(way)); b.set_scene("RR_SmithRef", 1); g.advance(8.0)
    res["the change stops"] = b.scene("RR_ShPhase") == 0; res["he leaves the empty cell alone" if way else "he is back at the door"] = b.at_door() == (0 if way else 1)
    g.advance(70.0); res["none while Smith runs"] = (b.scene("RR_ShDuty") or 1) == 1
    b.set_scene("RR_SmithRef", 0); res["and they go on after"] = b.phase(4, 90) or b.scene("RR_ShDuty") == 2; return res


def case_save():
    import test_saves as ts, test_saves_c1_4 as sc, test_checkpoint as tc
    shutil.rmtree(ts.SAVES, ignore_errors=True); asi = sc.plugin_copy(); sc.ta.ASI = asi; g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[asi]); res = {}
    try:
        call = lambda n, *a: g.plugin_call(asi, n, a)
        sc.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 5.0); g.cmd("god 1"); g.cmd("invisible 1"); b = Basement(g); res["they talk"] = b.phase(2, 100)
        g.press("f5"); tc.run(g, 1.5); n = (call("c47menu_sv_dbg") >> 8) & 0xff; g.press("f9"); res["loaded"] = sc.wait_load(g, call, n, "talk"); tc.run(g, 3.0); g._hero = 0; b.find()
        res["both in the routine"] = all(b.state(k) == "RRShift" for k in (1, 2)); d = b.scene("RR_ShDuty") or 1; end = g.time() + 110
        while g.time() < end and (b.scene("RR_ShDuty") or 1) == d: g.advance(0.5)
        g.advance(10.0); now = b.scene("RR_ShDuty") or 1; print("   duty %d -> %d, at the door %d, phase %d, they stand at %s" % (d, now, b.at_door(), b.scene("RR_ShPhase"), [[round(v) for v in g.char_pos(b.men[k])] for k in (1, 2)]))
        for l in [l for l in b.lines() if "RRSHIFT" in l][-12:]: print("     ", l.strip()[-70:])
        res["one more change completes"] = now != d and b.at_door() == now
    finally: g.close()
    return res


def main():
    todo = [a for a in sys.argv[1:] if a in CASES] or CASES; ok = True; plugin(); lv = level()
    for c in todo:
        if c == "save": res = case_save()
        else:
            g = headless.Game(lv, lock=True, timeout=240, sound=SOUND, cmds=["god 1"], plugins=[ASI] + ([os.path.join(PLUG, "c47turn.asi")] if os.path.exists(os.path.join(PLUG, "c47turn.asi")) else []))
            try:
                g.advance(3.0); b = Basement(g)
                res = case_watch(b) if c == "watch" else case_mouth(b) if c == "mouth" else case_dead(b) if c == "dead" else case_smith(b) if c == "smith" else case_way(b, c) if c in ("wayin", "waylate", "waystay") else case_wayout(b) if c == "wayout" else case_run(b) if c == "run" else case_door(b, c)
                for l in [l for l in b.lines() if "RRSHIFT" in l][-12:]: print("     ", l.strip()[-70:])
            except (walklib.Fail, AssertionError) as e: res = {"ran to the end (%s)" % e: False}
            finally: g.close()
        good = bool(res) and all(res.values()); ok &= good
        print("%s %s: %s" % ("ok  " if good else "FAIL", c, "; ".join("%s %s" % (k, "yes" if v else "NO") for k, v in res.items())), flush=True)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
