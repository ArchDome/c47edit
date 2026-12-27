"""Automated headless test: 47's steps behind a calm guard turn him round (c47menu footstep_turn.rs, feature
`footstep_turn`, [Noise] FootstepTurn; tasks/notes/footstep-turn.md).

Where the build has mansion_patrols the guard under test walks a round himself: every part waits until he is at his post for long enough
(Rig.at_post), nobody moves him there.
C1_4 loaded directly, sound on (guards hear only through Sound.dll), Lee Hong's house. 47 in his own suit, god 1. The
guard under test stands in the lobby; everybody else in earshot is put upstairs before each part, so that only he can react. 47 is
placed once at the start of a part; from there everything he does is keys and mouse: W, Space (sneak), steering round the guard.
Two games, because players' 47s sneak at two speeds and TurnSpeedDps=0 follows that (footstep_turn.rs auto_dps):
  owner's  C1_4 with the Contracts clips as the installer ports them for `crouch_walk` (they come with that switch, not with
           contracts_walk: playtests 042 and 043 have them) + c47turn with the shipped ini (SneakPace=81): ~133 cm/s
           (movement-pace.md). Needs the owner's Contracts; without it this half is left out and the test says so.
  stock    C1_4 as it is, no c47turn: C47's own sneak, ~70 cm/s
Owner's game: every part. Stock game: walk, circle, late.
  hooks    the plugin's three hooks are in (walk, sight, near radius)
  rooms    the men whose parent group is moved (CenterRoom): the plugin has them at their world position; one of them, if 47 can
           get behind him, turns to the step (else the test says NOT JUDGED)
  walk     47 walks up behind him, 1.5 m: he turns with his whole body to the spot of a step (within 15 deg), at
           the speed worked out for this sneak (+-10 %), looks LookMs, turns back to where he faced and goes on with his idle clips; 47 (gone at once) is not followed
  sneak    47 sneaks up behind him to 0.9 m: no turn
  circle   (six times, each in a game where nobody is alarmed) 47 walks past behind his back, 1.2 m off, and is heard at one side; he goes on round the other way with W held and the
           mouse, Space 0.2 s after the step: the engine never marks 47 as seen by him, and 47 is still at his back when the turn is over (prints how far
           round he got and how fast he was; the plugin's idea of his speed must be within 12 % of that)
  late     the same, but 47 stands still for LATE s after the step: seen (possible, but tight)
  wrong    the same step, but 47 goes round on the side he turns to: seen (so the circle test can see "seen")
  patrol   steps behind a guard on his round: he stops, turns, looks, and walks on along the same leg
           (same script state, never out of it), no jump
  rounds   the same for one man of each of the mod's own rounds (states RRPatrol, RRWay), where the build has them: then he walks on
  public   the hotel lobby's patrol, where 47 may be: no turn (counted as "nobody reacts here")
PASS: every check. MUTATE / `--off`: FootstepTurn=0 -> FAIL. `--stock-sneak` / `--owner`: only that game.
`--only circle,walk`: only these parts (public rooms walk sneak patrol rounds; the circles always run).
`--ini FILE`: with this whole c47menu.ini (e.g. build/playtest_inis/c47menu.ini, the owner's preset: noise_stance and the meter on).
About 6 minutes. Not covered: how it looks (pictures: tasks/notes/footstep-turn/), saves (test_footstep_turn_save.py).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import detection_rig as R
import rr_mansion_patrols as MP

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Noise", "FootstepTurn", "0")]
OFF = "--off" in sys.argv
ONLY = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
TRIES = [float(x) for x in sys.argv[sys.argv.index("--tries") + 1].split(",")] if "--tries" in sys.argv else [0.0, 10.0, 20.0, 0.0, 10.0, 20.0]
def part(n): return ONLY is None or n in ONLY
INI = sys.argv[sys.argv.index("--ini") + 1] if "--ini" in sys.argv else None
LOOK, PAUSE = 2.5, 0.3
RADIUS, LATE, REACT = 120.0, 1.2, 0.2                   # cm; s he stands still in `late`; s from the step to the Space key
PX = 30.0                                               # mouse px per degree of 47's turn, to begin with (walk.ini); then measured
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "footstep_turn_%d" % os.getpid())
STANDS, WALKS, PUBLIC = "RedDragonMemberTriadHQLobby2", "RedDragonMemberTriadHQPanicEntrancePtrl", "AsianBodyguardFLobbyPatrol"
OWNWAY = "RedDragonMemberTriadHQStairsDown"
ROAD = (-590.0, 20.0, -4990.0)

def wrap(a): return (a + 180) % 360 - 180
def to(a, b): return math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
def off(p, deg, d): a = math.radians(deg); return (p[0] + d * math.cos(a), p[1] + 5, p[2] + d * math.sin(a))

class Rig:
    ofs = 0.0                                                                   # scripts' clock - the engine's: 0 before a load, then what saves.rs adds (test_footstep_turn_save)
    def __init__(self, ini="", owner=False, **kw):
        """owner: the owner's sneak (the Contracts clips in the level, c47turn with the shipped ini)"""
        os.makedirs(PLUG, exist_ok=True); self.asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, self.asi)
        with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
            f.write("[Menu]\nDifficulty=1\nDifficultyFromProfile=0\n%s[Noise]\nEnabled=0\nFootstepTurn=%d\nTurnSpeedDps=0\nLookMs=%d\nPauseMs=%d\n"
                    % (ini, not OFF, LOOK * 1000, PAUSE * 1000))
        if INI: shutil.copy2(INI, os.path.join(PLUG, "c47menu.ini"))
        plugins = [self.asi]; self.kpx = PX
        if owner:
            import test_walk_feet; kw["level"] = test_walk_feet.ported_level()
            for n, d in (("c47turn.asi", os.path.dirname(ASI)), ("c47turn.ini", os.path.join(headless.GAME, "scripts"))): shutil.copy2(os.path.join(d, n), PLUG)
            plugins.insert(0, os.path.join(PLUG, "c47turn.asi"))
        self.g = headless.Game(kw.pop("level", R.C1_4), cmds=["god 1"], lock=True, timeout=240, plugins=plugins, sound=True, own_profile=True, **kw)
    def start(self):
        g = self.g; g.advance(4.0); g.press("esc"); g.advance(2.0)
        self.h = g.hero(); self.by = R.chars_by_name(g); self.dbgp = R.sym(g, self.asi, "c47menu_footturn"); self.seen_hook()
    def settle(self, secs=40):
        """Lee Hong's guards first walk to their posts (Behave, Guard), which turns them the way the post faces; RunRoute = there"""
        g = self.g
        for _ in range(int(secs * 2)):
            if not any(R.state(g, t).endswith((".Behave", "TriadLeaderGuard.Guard")) for t in self.by.values()): return True
            g.advance(0.5)
        return False
    def on_round(self, t): return R.state(self.g, t).endswith(".RRPatrol")
    def walks_round(self, t):
        """is he one of mansion_patrols' men, and has this build the rounds? (also while he is fighting or searching)"""
        name = next(n for n, c in self.by.items() if c == t)
        return any(name.endswith(k) for k in MP.rounds()) and any(self.on_round(c) for c in self.by.values())
    def left(self, t):
        """seconds until a man of mansion_patrols leaves his post again by the guards' clock (0 = he is away or not back yet)"""
        name = next(n for n, c in self.by.items() if c == t); leave, back, way = next(v for k, v in MP.rounds().items() if name.endswith(k))[:3]
        if R.hdist(self.world(t), way[-1]) < 150: return 0.0                    # (he sets off for home up to a few seconds late)
        now = (self.g.time() + self.ofs) % MP.PERIOD; stay = (leave - back) % MP.PERIOD; k = (leave - now) % MP.PERIOD
        return k if k < stay - 8 else 0.0                                       # (just home he is still turning in, by himself: a step heard then finds him 60 deg further)
    def at_post(self, t, secs):
        """wait until he stands at his post and stays there for `secs` more (47 is away on the road). False: not within 3 rounds"""
        g = self.g
        if not self.walks_round(t): return True
        for _ in range(int(3 * MP.PERIOD * 2)):
            a = self.world(t); f = self.face(t); g.advance(0.5)                 # (he turns to the post's facing after he has arrived)
            if self.on_round(t) and self.left(t) >= secs and not self.g.p.read(t + 0x941, 1)[0] and math.dist(a, self.world(t)) < 1 and abs(wrap(self.face(t) - f)) < 1 and self.phase(t) == 0: return True
        print("  never at his post for %.0f s: %s, %.0f s left" % (secs, R.state(g, t), self.left(t))); return False
    def lively(self, t, secs=4.0):
        """different poses in `secs` (20 looks): his idle clips run on (his script waits for each clip's end: a lost one = a statue)"""
        g = self.g; seen = set()
        for _ in range(20):
            g.advance(secs / 20); b = g.p.u32(g.p.u32(t + 0x1f6) + 0x1c); seen.add(g.p.read(b, 48 * 16))
        return len(seen)
    def dbg(self): return struct.unpack("<16i", self.g.p.read(self.dbgp, 64))
    def phase(self, t): return self.g.plugin_call(self.asi, "c47menu_footturn_phase", (t,))
    def face(self, t): x, z = R.view_dir(self.g, t); return math.degrees(math.atan2(z, x))
    def turn(self, t, deg, pos=None):
        """put character t at pos (None: where he is) facing deg"""
        g = self.g; m = g.remote.alloc(bytes(64)); q = g.remote.alloc(bytes(16)); vt = g.p.u32(t)
        g.remote.call(g.p.u32(vt + 0x190), (m, q), this=t)
        M = list(struct.unpack("<9f", g.p.read(m, 36))); d = math.radians(wrap(deg - self.face(t))); c, s = math.cos(d), math.sin(d)
        for r in range(3): x, z = M[3 * r], M[3 * r + 2]; M[3 * r] = x * c - z * s; M[3 * r + 2] = x * s + z * c
        g.p.write(m, struct.pack("<9f", *M))
        if pos: g.p.write(q, struct.pack("<3f", *pos))
        g.remote.call(g.p.u32(vt + 0x5a0), (m, q), this=t)
    def seen_hook(self):
        """0xfdfd58d: the engine marks somebody as seen now (each sight update while he sees him): count per watcher (ebp-8)"""
        g = self.g; site = 0x0fdfd58d - 0x0fcc0000 + g.p.modules()["hitmandlc.dlc"]; o = bytes.fromhex("8b45f8c6470501")
        self.ring = g.remote.alloc(bytes(16)); B = lambda i: struct.pack("<I", self.ring + i); was = g.p.read(site, 7)
        if was[0] == 0xe9:                                                      # the suspicion meter is on: it has its own jump here. Count, then on to it
            meter = (site + 5 + struct.unpack("<i", was[1:5])[0]) & 0xffffffff
            # pushfd ; push eax ; mov eax,[ebp-8] ; cmp eax,[ring] ; jne +6 ; inc dword [ring+4] ; pop eax ; popfd ; jmp meter
            code = b"\x9c\x50\x8b\x45\xf8\x3b\x05" + B(0) + b"\x75\x06\xff\x05" + B(4) + b"\x58\x9d"
            m = g.remote.alloc(code + bytes(5)); j = m + len(code)
            g.patch_memory(j, b"\xe9" + struct.pack("<I", (meter - (j + 5)) & 0xffffffff)); g.patch_memory(site, b"\xe9" + struct.pack("<I", (m - (site + 5)) & 0xffffffff))
            return
        if was != o: raise RuntimeError("sight site differs")
        # mov eax,[ebp-8] ; cmp eax,[ring] ; jne +6 ; inc dword [ring+4] ; mov byte [edi+5],1 ; jmp back
        code = b"\x8b\x45\xf8\x3b\x05" + B(0) + b"\x75\x06\xff\x05" + B(4) + b"\xc6\x47\x05\x01"
        s = g.remote.alloc(code + bytes(5)); j = s + len(code)
        g.patch_memory(j, b"\xe9" + struct.pack("<i", site + 7 - (j + 5))); g.patch_memory(site, b"\xe9" + struct.pack("<i", s - (site + 5)) + b"\x90\x90")
    def watch(self, t): self.g.p.write(self.ring, struct.pack("<2I", t, 0))
    def seen(self): return self.g.p.u32(self.ring + 4)
    def clear(self, keep, around, cm=2500):
        """everybody else near `around` into the living room upstairs (not out of the house: Lee Hong or Zun put on the road
        crashed the game in Sound.dll / gsc.dll a few seconds later, with this feature off too)"""
        k = 0
        for n, t in self.by.items():
            if t in keep or t == self.h: continue
            try: p = self.g.char_pos(t)
            except OSError: continue
            if math.dist(p, around) < cm and p[1] < 650: self.turn(t, self.face(t), (420.0 - 60 * (k % 5), 705.0, 11625.0 + 60 * (k // 5))); k += 1
        return k
    def why(self, tag):
        """47 did not make a step: what is the matter with him?"""
        g = self.g; q = g.hero_pos(); pic = os.path.join(TOOLS, "test-results", "footstep_turn_%s.png" % tag.replace(" ", "_").replace(":", ""))
        print("  47: health %d, at %s, flags %08x, log %s" % (struct.unpack("<i", g.p.read(self.h + 0x3024, 4))[0], [round(v) for v in q], g.p.u32(self.h + 0x3034), g.take_log()[-6:]))
        try: g.shot(pic); print("  picture:", pic)
        except Exception as e: print("  no picture: %r" % e)
    def go(self, keys, frames, each=None):
        g = self.g
        for k in keys: g.key_down(k)
        for i in range(frames):
            g.step(1)
            if i % 3 == 2: R.keep_keys(g, keys)
            if each and each(): break
        for k in keys: g.key_up(k)
    def world(self, t):
        """where he stands in the world ([+0x83c], what vfunc 0x190 gives); char_pos is his spot inside his parent group"""
        m = self.g.p.u32(t + 0x83c); return struct.unpack("<3f", self.g.p.read(m, 12)) if m else self.g.char_pos(t)
    def plugin_pos(self, t):
        b = self.g.remote.alloc(bytes(16)); self.g.plugin_call(self.asi, "c47menu_footturn_pos", (t, b)); return struct.unpack("<3f", self.g.p.read(b, 12))
    # ---- 47 round a guard with keys and mouse
    def body(self): return self.g.char_pos(self.h)                              # his drawn body (hero_pos runs ~60 cm ahead of it while he moves)
    def heading(self): return self.g.hero_yaw() + 180.0                         # where W takes him, degrees in x / z
    def mouse(self, px):
        """one mouse move for this frame (several in one frame are not all read)"""
        px = max(-190, min(190, int(round(px))))
        if px: self.g.turn(px, 0, steps=1)
    def learn(self):
        """mouse px per degree of his turn, measured standing (to the left and back)"""
        g = self.g; k = []
        for px in (60, -60):
            y = self.heading()
            for _ in range(8): self.mouse(px); g.step(1)
            g.step(25); d = wrap(self.heading() - y)
            if abs(d) > 3: k.append(8 * px / d)
        if len(k) == 2 and k[0] * k[1] > 0: self.kpx = sum(k) / 2                # signed: px for +1 degree
        else: self.kpx = -PX
        print("mouse: %.1f px a degree %s" % (self.kpx, [round(x, 1) for x in k]))
    def steer(self, p, way, dt, v):
        """this frame's mouse move on the circle round p: the turn the circle needs + what brings him back on it"""
        q = self.body(); a = to(p, q); d = R.hdist(p, q)
        want = a + way * (90 + max(-40.0, min(40.0, 0.8 * (d - RADIUS))))       # too far out: inwards
        e = wrap(want - self.heading())
        self.mouse(self.kpx * (way * v / RADIUS * 57.29578 * dt + 0.2 * e))
        return a, d
    def past(self, p, f, way, more=0.0):
        """47 at the start of a walk past his back: outside the 110 degrees where he is noticed within 2 m, heard at about 140"""
        q, to_ = (off(p, f + 125 + more, 165), off(p, f + 150 + more, RADIUS)) if way > 0 else (off(p, f + 170, 165), off(p, f + 135, RADIUS))
        R.place(self.g, q, to(q, to_)); self.g.advance(0.3)
    def sneaking(self): return bool(self.g.p.u32(self.h + 0x3034) & 0x40000)
    def sneak(self, on):
        """Space, again if it was missed"""
        for _ in range(3):
            if self.sneaking() == on: return
            self.g.press("sneak"); self.g.step(3)
    def circle(self, t, p, f, way, wait=0.0, more=0.0):
        """W past his back until he hears a step; on round him, W held and the mouse, Space after REACT s (way +1: round his back, -1: into
        his turn), after standing still for `wait` s. Ends when he has turned. -> dict, None = he did not turn"""
        g = self.g; self.sneak(False); self.past(p, f, way, more); s0 = R.state(g, t)
        g.key_down("forward"); i = 0; before = []
        def row():
            d = self.dbg()
            return (round(g.time(), 2), self.phase(t), round(wrap(self.face(t) - f), 1), g.p.read(t + 0x8fe, 1)[0], g.p.read(t + 0x941, 1)[0], g.p.u32(t + 0x75e) >> 28 & 1, d[3], d[12], self.seen(), R.state(g, t).split(".")[-1])
        while i < 40 and self.phase(t) == 0:
            before.append(row()); g.step(1); i += 1
            if i % 3 == 0: R.keep_keys(g, ["forward"])
        if self.phase(t) == 0:
            g.key_up("forward"); print("  no turn: guard %s (before: %s), 47 %.0f cm off, dbg %s" % (R.state(g, t), s0, R.hdist(p, self.body()), self.dbg())); self.why("circle"); return None
        self.watch(t); T0 = g.time(); at = to(p, self.body()); stepped = wrap(at - f)
        if wait:
            g.key_up("forward")
            while g.time() - T0 < wait: g.step(1)
            self.sneak(True); g.key_down("forward")
        rows = []; trace = [row()]; last = g.time(); prev = at; got = 0.0; v = float(self.dbg()[14] or 100); least = 180.0; space = -99; end = None; g.take_log()
        for k in range(330):
            # Space while W and the mouse go on (down 5 frames, as a tap; again if it was missed)
            if k == space + 5: g.key_up("sneak")
            if g.time() - T0 >= REACT and not self.sneaking() and k > space + 12: g.key_down("sneak"); space = k
            now = g.time(); a, d = self.steer(p, way, max(0.0, now - last), v); last = now
            got += wrap(a - prev); prev = a; rel = abs(wrap(a - self.face(t))); least = min(least, rel)
            rows.append((now, self.body(), d, rel, self.sneaking())); trace.append(row())
            if self.phase(t) in (0, 3) and end is None: end = k; T1 = g.time(); turned = wrap(self.face(t) - f); state = R.state(g, t); dbg = self.dbg(); atend = len(rows); round_ = got; seen0 = self.seen()
            if end is not None and k >= end + 30: break                         # he goes on for a second, as a player does: standing 1.2 m beside him he would be noticed
            g.step(1)
            if k % 3 == 2: R.keep_keys(g, ["forward"])
        if k < space + 5: g.key_up("sneak")
        g.key_up("forward")
        if end is None: T1 = g.time(); turned = wrap(self.face(t) - f); state = R.state(g, t); dbg = self.dbg(); atend = len(rows); round_ = got; seen0 = self.seen()
        then = rows[-1][3]; rows = rows[:atend]
        m = rows[len(rows) // 4:]                                    # (past his first steps)
        speed = sum(math.dist(x[1], y[1]) for x, y in zip(m, m[1:])) / max(0.03, m[-1][0] - m[0][0])
        out = dict(seen=seen0, stepped=stepped, got=round_ * way, rel=rows[-1][3], least=least, turned=turned, secs=T1 - T0, state=state,
                   speed=speed, r=(min(x[2] for x in rows), max(x[2] for x in rows)), sneaks=sum(x[4] for x in m) / len(m), v=dbg[14], dps=dbg[15])
        R.place(g, ROAD, None); s1 = self.seen(); fast = T1 - T0 < 0.2 + abs(turned) / max(1, dbg[15]); self.sneak(False); g.advance(1.0)
        names = {v: k for k, v in self.by.items()}; names.update({g.p.u32(c + 0x44): n for n, c in self.by.items() if c != self.h})
        print("  a second later: %.0f deg off his facing, seen %d more; fighting or alarmed: %s; log: %s" % (then, s1 - seen0, [(n, R.state(g, c)) for n, c in self.by.items() if c != self.h and ("Attack" in R.state(g, c) or "Alert" in R.state(g, c))][:6],
              [l.split(" : ")[-1][:110] for l in g.take_log() if any(w in l for w in ("OV ", "bad guy", "NT ", "Target", "larm"))][:8]))
        out["later"] = s1 - seen0; self.calm = not any("Attack" in R.state(g, c) or "Alert" in R.state(g, c) for c in self.by.values() if c != self.h)                               # (away at once: standing there he is noticed, and the next part starts in a fight)
        print("  heard %.0f deg off his facing; he turned %.0f deg, %.2f s from the step, at %d deg/s; 47 %.0f deg round, %.0f cm/s (the plugin: %d), %.0f-%.0f cm off, sneaking %.0f %% of it;"
              " %.0f deg off his facing at the end, never under %.0f; seen %d; %s" % (stepped, turned, T1 - T0, out["dps"], out["got"], speed, out["v"], *out["r"],
              100 * out["sneaks"], out["rel"], least, out["seen"], state))
        lead = max((abs(wrap(y[2] - x[2])) - out["dps"] * (y[0] - x[0]) for x, y in zip(trace[1:], trace[2:])), default=0)
        print("  most he turned in a frame beyond his speed: %.1f deg" % lead)
        if lead > 3 or s1 or fast or not self.calm: print("  before the step:", before, "\n  after it (clock, phase, deg turned, held, under way, SetFacing, new spots, way still to turn at the start, seen, state):", trace, "\n  old facing %.0f, 47 at %.0f" % (f, at))
        return out

def judge_circle(ok, tag, c, back=110):
    ok[tag + "circle: he turned"] = c is not None and abs(c["turned"]) > 100
    ok[tag + "circle: 47 sneaked"] = c is not None and c["sneaks"] > 0.85
    ok[tag + "circle: never seen"] = c is not None and c["seen"] == 0
    ok[tag + "circle: nor in the second after it"] = c is not None and c["later"] == 0
    ok[tag + "circle: 47 at his back at the end"] = c is not None and c["rel"] > back
    ok[tag + "circle: the plugin knows his speed"] = c is not None and abs(c["v"] - c["speed"]) < 0.12 * c["speed"]

def fresher(r, t, spot, home=190.0):
    """home None: the way his post faces him"""
    g = r.g
    def fresh(secs=8.0):                                                      # the lobby behind him, the wall before him
        """guard at his post facing home, 47 on the road, everything quiet"""
        R.place(g, ROAD, None); g.advance(0.2)
        for _ in range(60):
            if r.phase(t) == 0: break
            g.advance(0.25)
        rnd = r.walks_round(t)                                                  # mansion_patrols: his own post in his own time, he is only turned
        if rnd: r.at_post(t, secs)
        r.clear([t], r.world(t))
        if home is not None: r.turn(t, home, None if rnd else spot)
        g.advance(0.2); r.watch(t); return g.char_pos(t), r.face(t)
    return fresh

def room_part(r, ok):
    """men whose parent group is moved (C1_4's CenterRoom): the plugin has them where they stand, and one of them turns to the step"""
    g = r.g; men = [(n, t, r.world(t)) for n, t in r.by.items()]
    moved = [(n, t, w) for n, t, w in men if math.dist(w, g.char_pos(t)) > 500]
    worst = max(math.dist(r.plugin_pos(t), w) for n, t, w in men)
    print("rooms: %d men, %d of them over 5 m off in their group's numbers: %s; the plugin at most %.1f cm off" % (len(men), len(moved), [n for n, t, w in moved], worst))
    ok["rooms: such men are there"] = len(moved) > 0; ok["rooms: plugin has the world position"] = worst < 5
    for n, t, w in moved:
        f = r.face(t); R.place(g, off(w, f + 180, 210), f); g.advance(0.2); d0 = r.dbg()
        if abs(R.hdist(g.hero_pos(), w) - 210) > 40: print("  %s: no room behind him" % n); continue
        r.go(["forward"], 45, lambda: r.phase(t) != 0); at = g.hero_pos(); R.place(g, ROAD, None)
        if r.phase(t) == 0: print("  %s: no turn (%s; steps reported %d)" % (n, R.state(g, t), r.dbg()[1] - d0[1])); continue
        for _ in range(150):
            g.step(1)
            if r.phase(t) in (0, 3): break
        err = abs(wrap(r.face(t) - to(w, at))); print("  %s: turned to %.0f deg off the step" % (n, err)); ok["rooms: such a man turns to the step"] = err < 15
        break
    else: print("  NOT JUDGED: none of them could be walked up to")

ROUNDS = (".RRPatrol", ".RRWay")                         # the mod's own rounds: rr_mansion_patrols.py, rr_basement_shift.py
def round_part(r, ok):
    """a man on one of the mod's rounds: turns to the step, then goes on with his round (the clock says where he belongs)"""
    g = r.g; men = sorted(((r.world(t)[1] > 650, n, t) for n, t in r.by.items() if R.state(g, t).endswith(ROUNDS)))
    if not men: print("rounds: LEFT OUT, nobody here is in %s (this build has no such rounds)" % " / ".join(ROUNDS)); return
    print("rounds: %s" % [(n, R.state(g, t)) for u, n, t in men]); done = set(); R.place(g, ROAD, None)
    for u, n, t in men:
        kind = R.state(g, t).split(".")[-1]
        if kind in done: continue
        r.clear([t] + [m[2] for m in men], r.world(t))
        for _ in range(900):                                                    # until he walks (at most 90 s)
            a = r.world(t); g.step(3); q = r.world(t)
            if math.dist(a, q) > 8 and g.p.read(t + 0x941, 1)[0]: break
        else: print("  %s: did not walk in 90 s" % n); continue
        f = r.face(t); st = R.state(g, t); R.place(g, off(q, f + 180, 170), f); r.watch(t)
        r.go(["forward"], 60, lambda: r.phase(t) != 0); at = g.hero_pos()
        if r.phase(t) == 0: print("  %s: no turn (%s)" % (n, R.state(g, t))); R.place(g, ROAD, None); continue
        p = r.world(t); R.place(g, ROAD, None); states = set(); err = 999.0; T0 = g.time(); held = 0.0
        for _ in range(400):
            g.step(1); states.add(R.state(g, t)); ph = r.phase(t)
            if ph == 3: err = min(err, abs(wrap(r.face(t) - to(p, at))))
            if ph == 0: break
        held = g.time() - T0; went = 0.0; b = r.world(t); T1 = g.time()
        while g.time() - T1 < 90 and went < 300: g.step(3); c = r.world(t); went += math.dist(b, c); b = c; states.add(R.state(g, t))
        print("  %s (%s): turned to %.0f deg off the step, held %.1f s, then walked %.0f cm in %.0f s; states %s" % (n, kind, err, held, went, g.time() - T1, states))
        done.add(kind); ok["rounds: %s turns to the step" % kind] = err < 15; ok["rounds: %s goes on with it" % kind] = went >= 300 and states == {st}
    for k in sorted({R.state(g, t).split(".")[-1] for u, n, t in men} - done): ok["rounds: %s judged" % k] = False

def walk_part(r, t, fresh, ok, tag=""):
    g = r.g
    rnd = r.walks_round(t); p, f = fresh(); idle0 = r.lively(t)
    if rnd: p, f = fresh(11.0)
    R.place(g, off(p, f + 180, 180 if tag.startswith("own") else 210), f); g.advance(0.2); d0 = r.dbg()      # (2.1 m behind OWNWAY he does not get off the spot)
    T0 = g.time(); log = []
    def each():
        log.append((g.time() - T0, r.phase(t), r.face(t), g.p.read(t + 0x8fe, 1)[0], g.p.read(t + 0x941, 1)[0], g.p.u32(t + 0x75e) >> 28 & 1)); return log[-1][1] != 0
    r.go(["forward"], 45, each)
    at47 = g.hero_pos(); dist = R.hdist(p, at47)
    if r.phase(t) == 0: r.why(tag + "walk_there")
    R.place(g, ROAD, None)   # gone: he must not follow
    for _ in range(420):
        g.step(1); each()
        if log[-1][1] == 0 and len(log) > 60: break
    turn = [x for x in log if x[1] == 2]; look = [x for x in log if x[1] == 3]; back = [x for x in log if x[1] == 4]
    print("  phases:", [(round(x[0], 2), x[1], round(x[2])) for i, x in enumerate(log) if i == 0 or x[1] != log[i - 1][1]])
    print("walk: 47 stopped %.0f cm behind; states %s, guard's %s" % (dist, sorted({x[1] for x in log}), R.state(g, t)))
    if turn and look:
        swing = abs(wrap(look[0][2] - f)); secs = turn[-1][0] - turn[0][0] + 1 / 30.0
        err = abs(wrap(look[0][2] - to(p, at47)))
        k0 = next(i for i, x in enumerate(log) if x[1] == 4); fast = [(round(y[0], 2), y[1], round(wrap(y[2] - x[2]), 1)) for x, y in zip(log, log[1:]) if abs(wrap(y[2] - x[2])) > 3 * (y[0] - x[0]) / 0.0333 + 0.5]
        print("  frames he turned faster than his speed (s, phase, deg):", fast)
        print("  turning back (s, phase, facing, held, under way, SetFacing):", [(round(x[0], 2), x[1], round(x[2], 1)) + x[3:] for x in log[k0 - 2:k0 + 6] + log[k0 + 6:-10:8] + log[-10:]])
        after = [(0.0, r.face(t))]
        for k in range(1, 61):
            g.step(1)
            if k in (1, 2, 3, 6, 15, 30, 60): after.append((k / 30.0, r.face(t)))
        print("  after the turn back (s, deg off his old facing; under way):", [(round(a, 2), round(wrap(b - f))) for a, b in after], g.p.read(t + 0x941, 1)[0], "walked %.0f cm" % math.dist(p, r.world(t)))
        print("  turned %.0f deg in %.2f s (%.0f deg/s), %.0f deg off the step, looked %.2f s, then back to %.0f deg off his old facing"
              % (swing, secs, swing / secs, err, look[-1][0] - look[0][0], abs(wrap(r.face(t) - f))))
        ok[tag + "walk: turned round"] = swing > 120; ok[tag + "walk: to the step"] = err < 15
        sp, dps = r.dbg()[14:16]; want = 135 / (110 / (sp / RADIUS * 57.29578) + 0.25 - PAUSE)
        print("  47 sneaks at %d cm/s says the plugin: turn speed %d deg/s (worked out here: %.0f)" % (sp, dps, want))
        ok[tag + "walk: turn speed fits the sneak"] = abs(dps - want) < 2 and abs(swing / secs - want) < 0.1 * want
        ok[tag + "walk: looks LookMs"] = abs(look[-1][0] - look[0][0] - LOOK) < 0.2
        ok[tag + "walk: faces his old way again"] = bool(back) and abs(wrap(r.face(t) - f)) < 8
        if rnd: st = R.state(g, t); r.at_post(t, 6.0)                           # (his next stay at his post, a round later)
        else: g.advance(15.0)
        idle1 = r.lively(t); print("  poses in 4 s of standing: %d before, %d %s" % (idle0, idle1, "a round later, %s" % R.state(g, t) if rnd else "15 s after the turn"))
        if rnd: ok[tag + "walk: on his round again"] = r.on_round(t) and st.endswith(".RRPatrol")
        ok[tag + "walk: his idle goes on after it"] = idle1 >= min(idle0, 10)
    else: ok[tag + "walk: turned round"] = False; r.why(tag + "walk")

def stock_game(ok):
    """C47's own sneak: the guard turns slower"""
    print("==== C47's own sneak"); r = Rig(); g = r.g; tag = "stock: "
    try:
        r.start(); r.settle(); t = r.by[STANDS]; r.at_post(t, 1.0); spot = g.char_pos(t); fresh = fresher(r, t, spot); fresh(); r.learn()
        walk_part(r, t, fresh, ok, tag)
        p, f = fresh(); judge_circle(ok, tag, r.circle(t, p, f, +1))
        R.place(g, ROAD, None); p, f = fresh(); print("late by %.1f s:" % LATE); c = r.circle(t, p, f, +1, LATE)      # last: it starts a fight
        ok[tag + "late: seen"] = c is not None and c["seen"] > 0
    finally: g.close(); shutil.rmtree(PLUG, ignore_errors=True)

def owner_game(ok):
    print("==== the owner's sneak (Contracts clips)"); r = Rig(owner=True); g = r.g
    try:
        r.start(); g.capture_log(); print("everybody at his post:", r.settle()); d = r.dbg(); ok["hooks in"] = d[0] == 15 or OFF
        t = r.by[STANDS]; r.at_post(t, 1.0); spot = g.char_pos(t); print("he stands at %s, %s, %.0f s left" % ([round(v) for v in spot], R.state(g, t), r.left(t) if r.on_round(t) else 999)); r.clear([t], spot); fresh = fresher(r, t, spot); fresh(); r.learn()
        if part("public"):
            # ---- public place
            t3 = r.by[PUBLIC]; p = g.char_pos(t3); f = r.face(t3); d0 = r.dbg(); n = [0]
            R.place(g, off(p, f + 180, 200), f); r.go(["forward"], 45, lambda: n.__setitem__(0, max(n[0], r.phase(t3)))); d1 = r.dbg()
            print("public: steps reported %d, turned down because nobody minds 47: %d, phase %d, %s" % (d1[1] - d0[1], d1[8] - d0[8], n[0], R.state(g, t3)))
            ok["public: heard, no turn"] = n[0] == 0 and (d1[8] - d0[8] > 0 or OFF)
        if part("rooms"): room_part(r, ok)
        if part("walk"):
            walk_part(r, t, fresh, ok); t9 = r.by[OWNWAY]                       # and a man who faces the way his post does (behind STANDS' own back is the wall)
            if r.walks_round(t9): r.at_post(t9, 1.0); walk_part(r, t9, fresher(r, t9, r.world(t9), None), ok, "own way: ")
        if part("sneak"):
            # ---- sneak
            p, f = fresh(); R.place(g, off(p, f + 180, 260), f); g.press("sneak"); g.advance(0.3); d0 = r.dbg(); n = [0]
            way = []
            def each2(): n[0] = max(n[0], r.phase(t)); way.append((g.time(), R.hdist(p, g.hero_pos()), r.seen(), r.left(t) if r.on_round(t) else 99)); return way[-1][1] < 100
            r.go(["forward"], 330, each2); print("sneak: seen first at %s" % next(("%.1f s, %.0f cm, %.0f s before he leaves" % (x[0] - way[0][0], x[1], x[3]) for x in way if x[2]), "-")); near = min(x[1] for x in way); m = len(way) // 2; g.advance(0.5)
            print("sneak: %.0f cm/s over the second half" % ((way[m][1] - way[-1][1]) / max(0.03, way[-1][0] - way[m][0]))); seen = r.seen()
            print("sneak: up to %.0f cm behind him; phase %d, steps reported %d, seen %d" % (near, n[0], r.dbg()[1] - d0[1], r.seen()))
            ok["sneak: got to under 1 m"] = near < 100
            ok["sneak: no turn"] = n[0] == 0 and r.phase(t) == 0
            ok["sneak: not noticed behind him"] = seen == 0 or OFF
            g.press("sneak")
        if part("patrol"):
            # ---- patrol
            t2 = r.by[WALKS]; print("patrol put back:", R.state(g, t2))
            if not r.on_round(t2): r.turn(t2, 180, (823.0, 100.0, 10969.0))         # (on the mansion's clock: he walks twice in 80 s)
            for _ in range(1000):
                a = g.char_pos(t2); g.step(3); q = g.char_pos(t2)
                if (math.dist(a, q) > 10 and -250 < q[0] < 620 and g.p.read(t2 + 0x941, 1)[0]
                        and abs(wrap(to(a, q) - r.face(t2))) < 10): break       # (in his stride, not in the turn he sets off with)
            f = r.face(t2); st = R.state(g, t2); R.place(g, off(q, f + 180, 170), f); r.watch(t2)
            path = []; states = set()
            def each3(): path.append((g.time(), r.phase(t2), g.char_pos(t2), r.face(t2))); states.add(R.state(g, t2)); return path[-1][1] != 0
            r.go(["forward"], 60, each3); R.place(g, ROAD, None)
            for _ in range(330): g.step(1); each3()
            i0 = next((i for i, x in enumerate(path) if x[1]), None)
            if i0 is None: ok["patrol: he stops"] = False
            else:
                i1 = next((i for i in range(i0, len(path)) if path[i][1] == 0), len(path) - 1)
                stood = max(math.dist(x[2], path[i0][2]) for x in path[i0:i1]); after = path[i1:]
                step = max((math.dist(x[2], y[2]) for x, y in zip(after, after[1:])), default=0)
                went = math.dist(after[-1][2], after[0][2]); way = abs(wrap(to(after[0][2], after[min(30, len(after) - 1)][2]) - f)) if len(after) > 5 else 999
                swing = max(abs(wrap(x[3] - f)) for x in path[i0:i1])
                print("patrol: heading %.0f, held %.2f s, moved %.0f cm meanwhile, turned %.0f deg; then went %.0f cm, %.0f deg off his heading, longest step %.0f cm; states %s"
                      % (f, path[i1][0] - path[i0][0], stood, swing, went, way, step, states))
                ok["patrol: he stops"] = stood < 5; ok["patrol: turns round"] = swing > 120
                ok["patrol: goes on the same way"] = went > 100 and way < 25; ok["patrol: no jump"] = step < 45   # 4 cm a frame; with 47 far away the engine moves him every 8th frame
                ok["patrol: script untouched"] = states == {st}
        # ---- the mod's own rounds
        if part("rounds"): round_part(r, ok)
        # ---- the wrong way round, last: it starts a fight
        R.place(g, ROAD, None); p, f = fresh(); print("into his turn:"); w = r.circle(t, p, f, -1)
        ok["wrong way: seen"] = w is not None and w["seen"] > 0
        print("dbg", r.dbg())
    finally:
        g.close(); shutil.rmtree(PLUG, ignore_errors=True)

def circle_games(ok, tries=TRIES, games=6):
    """47 slips round his back, from starts nearer and nearer to straight behind him; a new game whenever somebody was alarmed"""
    todo = list(tries); k = 0
    while todo and games:
        games -= 1; print("==== circles, a fresh game"); r = Rig(owner=True); g = r.g
        try:
            r.start(); g.capture_log(); r.settle(); t = r.by[STANDS]; r.at_post(t, 1.0); spot = g.char_pos(t); r.clear([t], spot); fresh = fresher(r, t, spot); fresh(); r.learn(); r.calm = True
            while todo and r.calm:
                more = todo.pop(0); k += 1; p, f = fresh(); print("circle %d, his first step %.0f degrees nearer to straight behind:" % (k, more)); judge_circle(ok, "%d. (+%.0f) " % (k, more), r.circle(t, p, f, +1, more=more), 110 if more >= 10 else 100)   # (his speed is worked out for a step at 135; from 125 he ends at 105-108, unseen all the same)
        finally: g.close(); shutil.rmtree(PLUG, ignore_errors=True)

def main():
    ok = {}; left_out = False
    if "--stock-sneak" not in sys.argv:
        from anm_crouch_port import CONTRACTS
        if CONTRACTS and os.path.exists(CONTRACTS): 
            if ONLY != ["circle"]: owner_game(ok)
            circle_games(ok)
        else: left_out = True
    if "--owner" not in sys.argv: stock_game(ok)
    if left_out: print("LEFT OUT: the owner's sneak (no Hitman: Contracts here): sneak, patrol, public and wrong way not tested")
    for k, v in ok.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
    good = bool(ok) and all(ok.values()); print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)

if __name__ == "__main__":
    main()
