"""Cheat-free headless play-throughs, shared by every level: REAL input only (W + mouse turn, the action key, the item
menu, the fire button, T = take clothes, F5 / F9). The driver only READS game state (positions, script states, scene
ints, objectives, inventory, outfit) to steer and to check; it never writes it (no god / giveall / teleport /
set_state).

A level's walk is DATA: tools/re/walks/<LEVEL>.ini (the steps, what each does, the state it leaves = the checks a
save / load must restore). The steering constants are in tools/re/walks/walk.ini [Steer]. walk.py runs one level;
tests/test_saves_walkthrough.py does play N -> F5 -> play N+1 -> F9 -> N's checks again, for every step.
C1_4 has its own Python driver (walk_c1_4.py, on this Walk class) because its safe is random and its soup is special.

Level ini format (configparser; multi-line values are indented continuation lines):
  [level]   name = C5_1      (a headless.Game.LEVEL_ROWS name)   zip = C5_Sanitarium/C5_1.zip (under the clean install)
            needs = PianoWire ...   (items the start loadout must hold; checked at "start")
  [step NAME]  (in play order; the first is played by the level start itself)
     do    = one op per line (below)
     check = one condition per line, optionally "... until STEP": the condition holds once this step is done and
             until (not including) STEP is done. Conditions of earlier steps carry over.
  Ops:  go OBJ|x,y,z [TOL] [run]    route there (gridnav / levelnav) and walk (run: with the run key)
        face OBJ|CHAR                turn to it
        look PX                      pitch the view (+ = down) by PX mouse px
        approach CHAR [DIST]         walk up to a (moving) character
        follow CHAR COND...          stay near CHAR until COND holds
        talk CHAR [SECS]             action key at CHAR, wait for his "Dialog" states to end
        action [N]                   press the action key N times (1 s apart)
        select ITEM                  item menu (PageDown) to ITEM, click = in hand
        use ITEM [OBJ]               select ITEM, face OBJ, action key
        pick_up ITEM [OBJ]           (walk to OBJ,) action key until ITEM is in the inventory
        strangle CHAR [ITEM] [close] close-combat item (default the fibre wire; the syringe too) from behind until dead
                                     (close: the wire comes out only at strangle_cm, the last step - C1_3's chief gets
                                     up and attacks a Red Dragon 47 who carries a weapon in the restaurant)
        take_clothes CHAR            T at his body until 47's outfit changes
        drag CHAR OBJ|CHAR [over]    B at his body (c47turn loaded), walk backwards to OBJ, B lets go (over: OBJ is a
                                     hole - stop short, face it, let go so the body drops in)
        drop ITEM                    ITEM in hand, the drop key (G)
        shoot CHAR [WEAPON [DIST]]   weapon in hand, up to DIST, face, fire until he is dead
        wait COND... [SECS]          until COND holds (a trailing number = seconds of game time)
        run SECS                     let the game run
        mark VAR CHAR|OBJ            $VAR = where it is now (x,y,z), for later steps
        bind VAR SCENEINT V=VALUE ...  $VAR = the VALUE for the scene int's current value (random spots)
        nearest VAR CHAR|CHAR|...    $VAR = the nearest living one of them, over EVERY character with those names
                                     (bound as @address: one instance even when 40 soldiers share the name)
        holster                      put the item in hand away (Q)
        frisk GUARD OBJ [SECS]       walk towards OBJ (a door's trigger box) until GUARD starts his strip search, then
                                     hands off until he is back at his post (C1_3's front door)
  Conditions (prefix ! = not): scene NAME OP N (OP == != >= <= > <) | obj NAME (accomplished) | has ITEM |
        dead CHAR | gone CHAR (no such character any more) | state CHAR SUBSTR | dress NAME (Hero = own suit) |
        near CHAR|OBJ CM | hand ITEM
  $VAR anywhere is replaced by a bound value. A character name with spaces is written with "_" ("Frantz_Fuchs").
  A target in a room without doorways in the level data is walked to in a straight line.
"""
import configparser, glob, math, os, re, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, levelnav
u32 = headless.u32
headless.Game.KEYS.update({"f5": (0x74, 0x3F), "f9": (0x78, 0x43), "t": (0x54, 0x14), "1": (0x31, 0x02)})

WALKS = os.path.join(HERE, "walks")
OUTS = os.path.join(HERE, "headless_runs")


def _first(*paths):
    for p in paths:
        if os.path.exists(p): return p
    return paths[-1]


GAME_CLEAN = _first(os.path.join(C47, "Hitman Codename 47 GOG FRESH"), r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH")
ASI = os.environ.get("C47_WALK_ASI") or _first(os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi"),
                                                r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi")   # env: another build
TURN_ASI = _first(os.path.join(os.path.dirname(ASI), "c47turn.asi"), r"J:\GameDev\C47\mod\assets\plugins\c47turn.asi")
if os.environ.get("C47_WALK_NO_TURN") == "1": TURN_ASI = ""    # env: c47turn not loaded (is a bug the mod's movement code?)
# (c47turn: B = drag a body, c47menu DragKey + c47turn Drag)


def steer():
    cp = configparser.ConfigParser(); cp.read(os.path.join(WALKS, "walk.ini"))
    s = cp["Steer"]
    def val(v):
        try: return float(v)
        except ValueError: return v
    return {k: val(s[k]) for k in s}


S = steer()


def same_item(a, b):
    """Inventory, item-menu and hand names of one item differ: PianoWire / CloseCombatPianoWire,
    Beretta92Silenced / GunBeretta92_Silenced. Same item = one contains the other, case and underscores ignored."""
    a = (a or "").lower().replace("_", ""); b = (b or "").lower().replace("_", "")
    return bool(a) and bool(b) and a != "-" and (a in b or b in a)


class Fail(Exception):
    pass


class Replan(Exception):
    """walk_to: the map learned a blocked spot; the caller plans the route again."""


class Walk:
    """Observation + real-input movement / actions for one level (zip = the level zip, for the room graph)."""
    def __init__(self, g, call, zip_path, log=print):
        self.g = g; self.call = call; self.log = log
        self.zip = zip_path; self.grid = None
        self.nav = levelnav.load(zip_path); self.off = None; self.room = None; self.vars = {}
        self.cap = {"step": "", "op": "", "note": "", "target": None}   # what the bot does now (playrec caption strip)

    def note(self, text):
        """The caption's 'why' line (a video recorder shows it; the log gets it too)."""
        if text != self.cap.get("note"): self.log("   - " + text)
        self.cap["note"] = text

    # ------------------------------------------------------------------ observation (reads only)
    def t(self): return self.g.time()
    def pos(self):
        try: p = np.array(self.g.hero_pos())
        except RuntimeError: raise Fail("47 is gone (killed? the death screen reloads the level)")
        if not np.all(np.isfinite(p)):
            lh = getattr(self, "_hp_seen", None)
            raise Fail("47's position is not a number (killed? a level reload?)%s" % (
                "" if lh is None else "; health last read %d at %.1f s game time" % lh))
        return p
    def _frames_log(self, what, secs):
        """C47_WALK_TRACE: frame by frame for `secs` of game time - 47's raw position (no NaN check), yaw, health,
        pointer - to see on which frame a NaN position starts (C1_3 12-22: sneak + use key at (2084, 5362))."""
        t0 = self.t(); n = 0; bad = None
        while self.t() - t0 < secs and n < 400:
            self.g.step(1); n += 1
            try:
                h = self.g.hero(); q = self.g.obj_pos(h); y = self.g.obj_yaw(h)
                v = struct.unpack("<i", self.g.p.read(h + 0x3024, 4))[0]
            except Exception as e:
                self.log("      frame %d (%s, %.2f s): read failed %s" % (n, what, self.t() - t0, e)); continue
            nan = not np.all(np.isfinite(q))
            if n <= 2 or n % 10 == 0 or (nan and bad is None):
                self.log("      frame %d (%s, %.2f s): 47 %s yaw %.1f hp %d ptr %x%s" % (
                    n, what, self.t() - t0, np.round(q, 1), y, v, h, "  <- NaN starts" if nan and bad is None else ""))
            if nan and bad is None: bad = n

    def hp(self):
        """47's health (hero +0x3024, as tests/test_playthrough_messy.py reads it); None if unreadable. Kept for the
        NaN-position message: a death (blank picture, then NaN) reads differently from a reload with him alive."""
        try:
            v = struct.unpack("<i", self.g.p.read(self.g.hero() + 0x3024, 4))[0]
            self._hp_seen = (v, self.t()); return v
        except Exception: return None
    def chars(self):
        out = {}
        for t in self.g.characters():
            try: out.setdefault(self.g.p.cstr(self.g.p.u32(self.g.p.u32(t + 0x44) + 0x34), 60), t)
            except OSError: pass
        return out
    def all_chars(self, names):
        """Every character object carrying one of `names` (several soldiers share one name: C4_1 ColumbianSoldier_01)."""
        want = set(names) | {n.replace("_", " ") for n in names}; out = []
        for t in self.g.characters():
            try:
                if self.g.p.cstr(self.g.p.u32(self.g.p.u32(t + 0x44) + 0x34), 60) in want: out.append(t)
            except OSError: pass
        return out
    def char(self, name):
        if name.startswith("@"): return int(name[1:], 16)            # one instance, bound by `nearest`
        cs = self.chars(); t = cs.get(name) or cs.get(name.replace("_", " "))   # ini ops split on spaces: "_" = " "
        if not t: raise Fail("no character %s" % name)
        return t
    def cpos(self, name): return np.array(self.g.char_pos(self.char(name)))
    def where(self, name):
        """A character's position, else a level object's."""
        cs = self.chars()
        if name.startswith("@") or name in cs or name.replace("_", " ") in cs: return self.cpos(name)
        if name in self.nav.objects: return self.nav.objects[name]
        if re.fullmatch(r"-?[\d.]+,-?[\d.]+,-?[\d.]+", name): return np.array([float(v) for v in name.split(",")])
        raise Fail("no character or object %s" % name)
    def state(self, name):
        try:
            vm = self.g.p.u32(self.char(name) + 0xa43)
            return self.g.p.cstr(self.g.p.u32(vm + 0xb9), 96) if vm else ""
        except (OSError, Fail): return ""
    def dead(self, name):
        try: return bool(self.g.p.read(self.char(name) + 0x76e, 1)[0] == 1)
        except Fail: return False
    def member(self, name, off):
        vm = self.g.p.u32(self.char(name) + 0xa43); return self.g.p.u32(self.g.p.u32(vm + 0xe0) + off)
    def _vf(self, o, off): return self.g.p.u32(self.g.p.u32(o) + off)
    def scene_int(self, name):
        """Com.GetSceneInt: store = [sysi+0x59] vfunc 0x30, store vfunc 0x9c(name, &out)."""
        g = self.g; mgr = g.p.u32(g.sysinterface() + 0x59)
        st = g.remote.call(self._vf(mgr, 0x30), (), this=mgr)
        out = g.remote.alloc(bytes(4))
        g.remote.call(self._vf(st, 0x9c), (g.remote.alloc(name.encode() + b"\0"), out), this=st)
        return struct.unpack("<i", g.p.read(out, 4))[0]
    def objectives(self):
        """{id: done} from the engine's objective table (objectives_probe.read_tables)."""
        import objectives_probe
        objs, _, _ = objectives_probe.read_tables(self.g)
        return {n: s.lower().replace(" ", "") == "accomplished" for n, s in (objs or [])}
    def inventory(self):
        import test_checkpoint as tc
        return [n for _, n, _ in tc.inventory(self.g)]
    def has(self, item): return any(item.lower() == n.lower() for n in self.inventory())
    def dress(self):
        h = self.g.hero(); r = self.g.remote.call(self._vf(h, 0x508), (), this=h)
        d = self.g.p.cstr(r, 80) if r else "Hero"
        return "Hero" if d in ("Hero", "Hitman", "") else d
    def item_bar(self):
        """The item-menu row under the highlight bar. The bar's y comes from the list's Inventory_Select child (+0xc):
        InventoryList +0xd4 reads 0 / NaN after a load in 2 of 3 runs (found by the saves session, branch saves
        tools/tests/test_quick_items.py bar_y, 2026-12-03); +0xd4 is only the fallback."""
        import test_quick_items as Q
        g = self.g; lst, rows = Q.menu(g); y = None
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.u32(int(p) + 0x44) == lst and g.p.cstr(g.p.u32(int(p) + 0x34), 20) == "Inventory_Select":
                    v = struct.unpack("<f", g.p.read(int(p) + 0xc, 4))[0]
                    if np.isfinite(v): y = v; break
            except OSError: pass
        if y is None: y = struct.unpack("<f", g.p.read(lst + 0xd4, 4))[0]
        return min(rows, key=lambda r: abs(r[0] - (y - 4)))[1]
    def dist(self, p): return float(np.linalg.norm((np.asarray(p) - self.pos())[[0, 2]]))

    # ------------------------------------------------------------------ input helpers
    def run(self, secs): self.g.advance(secs)
    def wait(self, pred, secs, what):
        end = self.t() + secs
        while self.t() < end:
            if pred(): return True
            self.g.advance(0.25)
        raise Fail("timed out (%.0f s game time) waiting for %s" % (secs, what))

    def look(self, dx, dy=0.0, stop=None):
        """Mouse look in lockstep: one posted move of at most look_step_px per frame (several moves posted in one
        frame are not all read in that frame: the rest leak into the next walk), then settle_frames frames."""
        n = max(1, int(math.ceil(max(abs(dx), abs(dy)) / S["look_step_px"])))
        for _ in range(n): self.g.turn(dx / n, dy / n, steps=1); self.g.step(1)
        self.settle(stop=stop)

    def settle(self, mx=None, first=None, stop=None):
        """After a mouse move: settle_frames frames, then on until 47's yaw stops changing (less than settle_deg in a
        frame) or settle_max_frames in all - the turn lands over a number of FRAMES that depends on the frame length
        (video runs: long frames; --no-video: short ones), and reading the heading before it lands made the steering
        overshoot and the learned turn gain climb (C1_3 no-video, 12-22). Held keys are re-posted as in tick()."""
        k = int(S["settle_frames"]) if first is None else int(first)
        if k: self.tick(k, stop=stop)
        if stop is not None and stop(): return
        mx = int(S.get("settle_max_frames", 0)) if mx is None else int(mx)
        if mx <= k: return
        try: y = self.g.hero_yaw()
        except Exception: return
        still = 0; need = int(S.get("settle_still_frames", 2))   # still for this many frames in a row = landed
        while k < mx:
            self.tick(1); k += 1
            if stop is not None and stop(): return
            y2 = self.g.hero_yaw()
            still = still + 1 if abs((y2 - y + 180) % 360 - 180) < S.get("settle_deg", 0.15) else 0
            if still >= need: break
            y = y2

    def heading(self):
        """The direction 47 walks in, degrees in the x-z plane (yaw + the offset measured at the first step)."""
        if self.off is None and not getattr(self, "measure_off", False):
            self.off = S["walk_heading_offset"]          # the engine's convention: 47 walks along yaw + 180
        if self.off is None:
            p0 = self.pos(); self.g.hold("forward", 0.4); self.g.advance(0.2); d = self.pos() - p0
            if np.linalg.norm(d[[0, 2]]) < 10: raise Fail("47 does not walk (a dialog or cut sequence up?)")
            self.off = math.degrees(math.atan2(d[2], d[0])) - self.g.hero_yaw()
        return self.g.hero_yaw() + self.off

    def err(self, target):
        p = self.pos()
        return (math.degrees(math.atan2(target[2] - p[2], target[0] - p[0])) - self.heading() + 180) % 360 - 180

    def face(self, target, tol=None):
        tol = S["face_tol"] if tol is None else tol
        sign = getattr(self, "turn_sign", -1)
        for _ in range(int(S["face_tries"])):
            e = self.err(target)
            if abs(e) < tol: return True
            px = sign * e * self.kturn(); y0 = self.g.hero_yaw()
            self.look(px); self.settle(S.get("face_settle_max_frames", 0), first=0)   # a standing turn lands slowly
            e2 = self.err(target)
            # turned the wrong way: the error grew ON THE SAME SIDE. Grown on the other side is an overshoot, not the
            # wrong way (C1_3 --no-video 12-22: once the heading was read after the turn landed, an overshoot at the
            # 84 deg corner flipped the sign and the face spent 34 s turning 47 away from his target)
            if abs(e2) > abs(e) + 1 and (e2 > 0) == (e > 0): sign = -sign; self.turn_sign = sign
            else: self.learn_turn(px, (self.g.hero_yaw() - y0 + 180) % 360 - 180)
        return False

    def kturn(self):
        """Mouse px per degree of 47's turn: walk.ini turn_px_per_deg at first, then LEARNED from every turn made."""
        return getattr(self, "_kturn", S["turn_px_per_deg"])

    def learn_turn(self, px, dyaw):
        if abs(px) > 20 and abs(dyaw) > 2:
            k = max(15.0, min(80.0, abs(px / dyaw))); old = self.kturn()   # outside 15-80: 47 blocked (a wall), not a turn
            self._kturn = 0.6 * old + 0.4 * k
            if abs(self._kturn - old) > 0.2 * old: self.log("   learned: %.1f mouse px per degree of turn (was %.1f)" % (self._kturn, old))

    def walk_to(self, target, tol=70.0, run=False, secs=60.0):
        """Real walking to a floor point: face, W in short holds, re-face; stuck -> back off and side-step."""
        target = np.asarray(target, float); self.cap["target"] = target; end = self.t() + secs; last = (self.t(), self.pos(), self.dist(target)); side = 1; opened = False
        presses = self.__dict__.setdefault("_presses", {})   # per door, kept across re-routes (as is _steps)
        for k in [k for k in presses if "@" in k and k.split("@")[1].count(",") == 1 and not k.startswith("@")
                  and self.dist(np.array([float(k.split("@")[1].split(",")[0]), 0.0, float(k.split("@")[1].split(",")[1])])) > S["door_forget_cm"]]:
            presses.pop(k)
        try:
            return self._walk_to(target, tol, run, end, last, side, opened, presses)
        finally:
            self.cruise(False)

    def cruise(self, on, run=False):
        """W held down (and the run key) across steering ticks, as a player holds it; off = both released."""
        held = getattr(self, "_cruise", None)
        if on and held != run:
            if held is None: self.g.key_down("forward")
            if run: self.g.key_down("run")
            elif held: self.g.key_up("run")
            self._cruise = run
        elif not on and held is not None:
            self.g.key_up("forward")
            if held: self.g.key_up("run")
            self._cruise = None

    def backing(self, on):
        """S held down across steering ticks (fast drag: a player holds S and steers with the mouse; short holds
        halve the speed - C1_3 12-23: 84 cm/s held, 40-50 cm/s in 0.15-0.35 s holds)."""
        if on and not getattr(self, "_back", False): self.g.key_down("back"); self._back = True
        elif not on and getattr(self, "_back", False): self.g.key_up("back"); self._back = False

    def tick(self, frames, stop=None):
        """Let `frames` frames run; while cruising, re-post the held keys every 3 frames (keyboard repeat, as hold())."""
        held = getattr(self, "_cruise", None)
        for k in range(frames):
            if stop is not None and k and stop(): return      # e.g. the walk target reached (checked every frame)
            self.g.step(1)
            self._tk = getattr(self, "_tk", 0) + 1           # one count across calls: a repeat every 3 frames even
            if self._tk % 3 == 0:                            # when settle() ticks one frame at a time
                names = (("forward", "run") if held else ("forward",)) if held is not None else ()
                for name in names + (("back",) if getattr(self, "_back", False) else ()):
                    vk, sc = self.g.KEYS[name]; u32.PostMessageW(self.g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))

    def _walk_to(self, target, tol, run, end, last, side, opened, presses):
        tr = float(os.environ.get("C47_WALK_TRACE", "0") or 0); t_tr = -1e9   # env: log 47 every tr s of game time
        while self.t() < end:
            d = self.dist(target)
            if tr > 0 and self.t() - t_tr >= tr:
                t_tr = self.t(); q = self.pos()
                self.log("      trace %.1f s: 47 (%.0f, %.0f) yaw %.1f err %.1f to go %.0f cm cruise %s hp %s" % (
                    t_tr, q[0], q[2], self.g.hero_yaw(), self.err(target), d, getattr(self, "_cruise", None), self.hp()))
            if d < tol: return True
            e = self.err(target)
            w = getattr(self, "watch", None)
            if S.get("steer_live", 0) and abs(e) < S["steer_max_deg"] and not w:
                # walking already: steer with the mouse while W stays down (a turn of the error each tick)
                self.cruise(True, run)
                sign = getattr(self, "turn_sign", -1)
                # every frame: there yet? (running ~6 m/s, a steer tick + a landing turn is up to ~16 frames = 3 m,
                # more than the 1 m tolerance: --no-video ran 47 past C1_3's ambush point, 12-22)
                there = lambda: self.dist(target) < tol
                if abs(e) > 2: self.look(sign * e * self.kturn() * S["steer_gain"], stop=there)
                self.tick(int(S["steer_frames"]), stop=there)
            else:
                self.cruise(False)
                self.face(target)
                if w and w(target): continue                # the watcher made 47 wait this pulse
                if run: self.g.key_down("run")
                self.g.hold("forward", S["hold_far"] if d > S["near_cm"] else S["hold_near"])
                if run: self.g.key_up("run")
            if self.t() - last[0] > S["stuck_secs"]:
                if last[2] - self.dist(target) < S["stuck_cm"] and self.dist(target) < S["near_enough_cm"]:
                    return True                             # stuck right next to it (a kerb, a grate): close enough
                # stuck = no PROGRESS towards the target (sliding along a person in a doorway still moves 47)
                nd = self.near_door() if S["stuck_open_door"] else None
                dr, dpos = nd if nd else (None, None)
                if any(re.search(S["no_use_near"], k) and self.dist(v) < S["no_use_cm"] for k, v in self.nav.objects.items()):
                    dr = None; nd = None; S_skip = True   # the use key at the escape car opens the mission status (try8)
                elif dr is None and self.body_near(S["no_use_cm"] / 2):
                    S_skip = True                           # the use key at a body takes his clothes / opens its menu (try30)
                else: S_skip = False
                if dr is None and S["stuck_open_door"] and not S_skip:   # no door object near: still try the use key once per spot
                    q = self.pos(); dr = "@%d,%d" % (q[0] // 200, q[2] // 200)
                # the use key TOGGLES a door: once per door per leg, a 2nd time only after 3 side-steps (it may have
                # been open already and the first press shut it) - pressing every time opened and shut it 28 times
                steps = self.__dict__.get("_steps", 0)
                # a stuck walk by a door: press again after each failed interval, door_max_presses in all (the key
                # toggles: open / shut / open covers a door that was shut and one that was open), then side-step
                may = dr is not None and presses.get(dr, 0) < S["door_max_presses"]
                if last[2] - self.dist(target) >= S["stuck_cm"]: opened = False; self._steps = 0
                elif may:
                    self.cruise(False); self.note("stuck: trying the door (use key)")
                    self.log("   stuck: opening %s (47 at %s, hp %s)" % (dr, np.round(self.pos()), self.hp()))
                    if dpos is not None: self.face(dpos, tol=8)
                    # sneaking first: a guard within the engine's 2 m radius "sees" 47 even through the door, and
                    # C1_4's brothel doorman only opens his locked door for an unseen 47 (HallRoomFlyerGuard back door);
                    # his "not visible" comes ~1 s after the sneak starts
                    tr_on = float(os.environ.get("C47_WALK_TRACE", "0") or 0) > 0
                    # sneak only at a real door (the doorman case above). With no door near, Space right after a
                    # standing turn made 47's position NaN (Q42, c47turn suspected); C47_WALK_DOOR_SNEAK=1 = sneak
                    # always, as before (the Q42 repro)
                    sneak = dpos is not None or os.environ.get("C47_WALK_DOOR_SNEAK") == "1"
                    if sneak: self.g.key_down("sneak"); self._frames_log("sneak held", S["door_sneak_secs"]) if tr_on else self.g.advance(S["door_sneak_secs"])
                    self.g.press("action"); self._frames_log("after the use key", S["door_open_secs"]) if tr_on else self.g.advance(S["door_open_secs"])
                    if sneak: self.g.key_up("sneak")
                    opened = True
                    if tr_on and sneak: self._frames_log("sneak let go", 1.0)
                    presses[dr] = presses.get(dr, 0) + 1; self._steps = 0
                else:
                    self.cruise(False)
                    if self.grid is not None and steps + 1 >= S["learn_block_after"] and getattr(self, "_replan_ok", False):
                        # learned: something the map does not show is in the way here - mark it and plan round it
                        q = self.pos(); u = target - q; u[1] = 0; n = np.linalg.norm(u)
                        ahead = q + (u / n * min(n, S["learn_block_cm"]) if n > 1 else 0)
                        self.grid.learn_blocked(q, ahead); self._steps = 0
                        self.note("learned: 47 cannot get past (%d, %d) - re-planning round it" % (ahead[0], ahead[2]))
                        raise Replan()
                    self.note("stuck: backing off and side-stepping")
                    opened = False; self._steps = steps + 1
                    self.g.hold("back", 0.4); self.g.advance(S["stuck_wait"])   # someone in the way: let them pass
                    self.look(side * S["sidestep_deg"] * S["turn_px_per_deg"])
                    self.g.hold("forward", 0.7); side = -side
                last = (self.t(), self.pos(), self.dist(target))
        raise Fail("could not reach %s (at %s)" % (np.round(target), np.round(self.pos())))

    def near_door(self):
        """The nearest door object on 47's floor (name matches door_word) within door_reach_cm: (label, position) or None.
        Every door object counts (levelnav door_objs: names repeat, one Dooor_01 per floor)."""
        p = self.pos(); best = None
        for n, q, _ in self.nav.door_objs:
            if not re.search(S["door_word"], n, re.I) or abs(q[1] - p[1]) > S["floor_cm"]: continue
            d = self.dist(q)
            if d < S["door_reach_cm"] and (best is None or d < best[0]): best = (d, "%s@%d,%d" % (n, q[0], q[2]), q)
        return (best[1], best[2]) if best else None

    def place(self, pos):
        """DEVIATION (teleport_legs): put 47 at pos keeping his facing (hero vfunc 0x5a0, as test_suspicion)."""
        g = self.g
        # a placement right against geometry can trap 47 (no walking, no turning: saves session, 2026-12-04; 20-30 cm
        # off the spot he walks), so test-walk after each placement and try the next offset if he did not move
        for dx, dz in [(0, 0), (30, 0), (0, 30), (-30, 0), (0, -30), (60, 0), (0, 60), (-60, 0), (0, -60)]:
            h = g.hero(); p = np.asarray(pos, float) + np.array([dx, 0.0, dz])
            m = g.remote.alloc(g.p.read(h + 0x8c4, 36) + bytes(16)); q = g.remote.alloc(struct.pack("<3f", *p) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (m, q), this=h); g.step(4); self.room = None
            a = self.pos(); g.hold("forward", 0.3); g.hold("back", 0.3)
            if np.linalg.norm((self.pos() - a)[[0, 2]]) > 5.0 or abs(g.hero_yaw() - g.hero_yaw()) > 99: return True
            self.log("   place: 47 stuck at %s, trying the next offset" % np.round(p))
        raise Fail("every placement near %s traps 47" % np.round(pos))

    def leg_jump(self, target):
        """teleport_legs = 1: a walk to another room becomes a placement at the route's last doorway point (inside the
        target's room, step cm past its doorway), the rest is walked. Documented deviation for the save test: the
        long legs through doors / stairs are the walker's weak spot, not what a save must restore."""
        if not S["teleport_legs"]: return
        self.room = self.nav.room_of(self.pos(), prefer=self.room)
        route = self.nav.route(self.pos(), target, self.room)
        if not route or len(route) < 2: return
        p = np.asarray(route[-2], float).copy(); p[1] = target[1] + 5.0   # the doorway point at the target's floor
        self.log("   leg: placed at %s (doorway before %s; teleport_legs)" % (np.round(p), np.round(target)))
        self.place(p); self.room = self.nav.route_rooms[-2] if len(self.nav.route_rooms) >= 2 else None

    def route(self, goal):
        """(floor points, room after each) from 47 to goal: walk.ini [Steer] nav = grid -> re/gridnav.py (A* over the
        level's rasterised walkable floor + the engine's pathfinder cells), else / if that finds nothing -> levelnav
        (rooms and doorways)."""
        goal = np.asarray(goal, float)
        if S.get("nav") == "grid":
            if self.grid is None:
                import gridnav
                self.grid = gridnav.load(os.path.splitext(os.path.basename(self.zip))[0], self.zip, self.nav)
            r = self.grid.route(self.pos(), goal)
            if r: return r, [None] * len(r)
            self.log("   grid: no walkable route to %s, rooms instead" % np.round(goal))
        self.room = self.nav.room_of(self.pos(), prefer=self.room)
        r = self.nav.route(self.pos(), goal, self.room)
        return r, list(self.nav.route_rooms) if r else [None]

    def go(self, target, tol=70.0, run=False):
        """Along the room/doorway route (levelnav) to target."""
        self.leg_jump(np.asarray(target, float))
        route, where = self.route(target)
        if route: self.note("%s to %s: %d straight legs on the walkable map, %.0f m" % (
            "running" if run else "walking", self.cap.get("op", "").split()[1] if len(self.cap.get("op", "").split()) > 1 else "the target",
            len(route), (sum(np.linalg.norm((b - a)[[0, 2]]) for a, b in zip([self.pos()] + route[:-1], route))) / 100))
        if route is None:                               # a room without doorways in the level data (C3_1 room 201)
            self.log("   no room path to %s: walking straight" % np.round(target)); route = [np.asarray(target, float)]; where = [None]
        for _ in range(int(S["replans"])):
            try:
                self._replan_ok = True
                for i, p in enumerate(route):
                    self.walk_to(p, tol=tol if i == len(route) - 1 else S["door_tol"], run=run); self.room = where[i]
                return
            except Replan:
                route, where = self.route(target)
                if route is None: route = [np.asarray(target, float)]; where = [None]
            finally:
                self._replan_ok = False
        raise Fail("could not reach %s after %d re-plans" % (np.round(target), int(S["replans"])))

    def go_obj(self, name, tol=70.0):
        if name not in self.nav.objects: raise Fail("no object %s in the level data" % name)
        self.go(self.nav.objects[name], tol=tol)

    def approach(self, who, dist=None, secs=None, near_ok=True, run=False):
        """Walk up to a (possibly moving) character: re-route every few seconds."""
        dist = S["talk_cm"] if dist is None else dist
        self.leg_jump(self.cpos(who))
        end = self.t() + (S["approach_secs"] if secs is None else secs); n = 0; best = (1e9, 0)
        while self.t() < end:
            p = self.cpos(who); d = self.dist(p)
            if d < dist and abs(p[1] - self.pos()[1]) < S["floor_cm"]: self.face(p); return True   # same floor
            # no closer for 2 re-routes but nearly there: something stands between (the bartender behind his bar:
            # 134 cm is as close as 47 gets, C1_3 2026-12-21) - close enough
            if d < best[0] - 20: best = (d, n)
            elif near_ok and n - best[1] >= 2 and d < dist * S["approach_near_x"]: self.face(p); self.log("   approach %s: %.0f cm is as close as it gets" % (who, d)); return True
            route, where = self.route(p); route = route or [p]
            if n % 5 == 0: self.log("   approach %s: at %s, %d route points, %.0f cm straight" % (who, np.round(self.pos()), len(route), self.dist(p)))
            self.note("walking up to %s: %.1f m away (re-routing every %.0f s as he moves)" % (who, self.dist(p) / 100, S["reroute_secs"]))
            n += 1
            leg = self.t() + S["reroute_secs"]               # walk on along the route (through doorways), then re-route
            try:
                for i, q in enumerate(route):
                    last = i == len(route) - 1
                    self._replan_ok = True
                    try: self.walk_to(p if last else q, tol=dist if last else S["door_tol"], secs=max(1.0, leg - self.t()), run=run)
                    except Replan: break
                    finally: self._replan_ok = False
                    self.room = where[i] if i < len(where) else self.room
                    if self.t() > leg: break
            except Fail: pass
        raise Fail("could not reach %s" % who)

    def follow(self, who, done, gap=None, secs=180.0, what=""):
        """Stay within `gap` of a walking character until done() is true."""
        gap = S["follow_cm"] if gap is None else gap
        end = self.t() + secs
        while self.t() < end:
            if done(): return True
            if self.dist(self.cpos(who)) > gap:
                try: self.approach(who, dist=gap * 0.7, secs=5.0)
                except Fail: pass
            else:
                self.g.advance(0.3)
        raise Fail("following %s: %s never came" % (who, what or "the end"))

    def talk(self, who, secs=60.0):
        """Up to `who`, action key, then wait for the dialog states to end (lines advance on their own timers)."""
        self.approach(who)
        s0 = self.state(who); self.g.press("action"); self.g.advance(0.5)
        if "Dialog" not in self.state(who) and self.state(who) == s0:
            self.face(self.cpos(who), tol=5); self.g.press("action"); self.g.advance(0.5)
        self.wait(lambda: "Dialog" not in self.state(who), secs, "%s's dialog to end" % who)
        self.g.advance(1.0)

    def select(self, item, presses=40):
        """The item menu (PageDown) stepped to `item`, then a click takes it in hand."""
        import test_quick_items as Q
        seen = []
        for _ in range(presses):
            self.g.press("pagedown"); self.g.step(3)
            try:
                bar = (self.item_bar() or "").lower()
                if bar not in seen: seen.append(bar)
                if bar and same_item(bar, item):
                    Q.click(self.g); self.g.advance(0.5); return True
            except Exception: pass
        Q.click(self.g); raise Fail("%s not in the item menu (it showed %s)" % (item, seen))

    def holster(self):
        """Nothing in hand (Q), so guards see an unarmed 47 again."""
        self.g.press("holster"); self.g.advance(0.8)

    def held(self):
        import test_quick_items as Q
        try: return Q.in_hand(self.g, self.g.hero())
        except OSError: return "-"

    def draw(self, item, key=None):
        """Item in hand fast: its quick key (number keys pick items by kind) when given and it lands the item, else the
        item menu (select). Matched loosely: the hand / menu name is CloseCombatPianoWire for inventory PianoWire."""
        def in_hand():
            h = self.held()
            return h != "-" and same_item(h, item)
        if key:
            self.g.press(key)
            try: self.wait(in_hand, S["draw_secs"], "%s in hand (key %s)" % (item, key)); return True
            except Fail: self.log("   draw %s: key %s gave %r" % (item, key, self.held()))
        self.select(item)
        self.wait(in_hand, S["draw_secs"], "%s in hand (item menu; hand holds %r)" % (item, self.held()))
        return True

    def lclick(self, down):
        r = headless.wintypes.RECT(); u32.GetClientRect(self.g.hwnd, headless.ctypes.byref(r))
        c = ((r.bottom // 2) << 16) | (r.right // 2)
        u32.PostMessageW(self.g.hwnd, 0x0201 if down else 0x0202, 1 if down else 0, c)

    def strangle(self, who, wire="PianoWire", draw_at=None, close=False):
        """Fibre wire: in hand, up behind the victim (close), fire held then released, until he is dead.
        draw_at = a floor point out of the victim's line of sight where the wire comes out first (a change of what 47
        holds re-sends 47's visibility event to every guard that has him in range, and an armed 47 gets attacked:
        C1_4 toilet lobby); then 47 sneaks round to his back with it."""
        if not self.has(wire): raise Fail("47 has no %s" % wire)
        drawn = False
        if draw_at is not None:
            self.go(np.asarray(draw_at, float), tol=40.0)
            self.g.key_down("sneak"); self.g.step(int(S["sneak_frames"])); self.draw(wire); drawn = True
            self.log("   strangle %s: wire out at %s, his state %s" % (who, np.round(self.pos()), self.state(who)))
        def watch(target):
            """Wire out: log the victim's view vs 47; hold 47 while the next step would be within avoid_cone_deg."""
            v = self.view_dir(who); p = self.cpos(who); q = self.pos(); d = q - p
            bear = math.degrees(math.atan2(d[2], d[0])); off = abs((bear - v + 180) % 360 - 180) if v is not None else 999
            u = np.asarray(target, float) - q; n = np.linalg.norm(u[[0, 2]])
            nq = q + (u / n * 40.0 if n > 1 else 0); nd = nq - p
            noff = abs((math.degrees(math.atan2(nd[2], nd[0])) - v + 180) % 360 - 180) if v is not None else 999
            self.log("      watch %s: view %s, 47 bearing %.0f (off %.0f, next %.0f), %.0f cm, %s" % (
                who, None if v is None else round(v), bear, off, noff, np.linalg.norm(d[[0, 2]]), self.state(who)))
            if noff < S["avoid_cone_deg"] and off >= noff:
                self.g.advance(0.3); return True
            return False
        if drawn: self.watch = watch
        try: return self._strangle(who, wire, drawn, close)
        finally: self.watch = None

    def _strangle(self, who, wire, drawn, close=False):
        for attempt in range(int(S["strangle_tries"])):
            if not drawn: self.approach(who, dist=S["behind_cm"] + S["circle_cm"])   # empty-handed: a drawn wire alerts guards
            self.round_to_back(who, attempt)
            if "attack" in self.state(who).lower(): raise Fail("%s attacks 47 (state %s)" % (who, self.state(who)))
            if "rrbark" in self.state(who).lower():       # small talk (rr_small_talk): he turned to 47; it ends
                try: self.wait(lambda: "rrbark" not in self.state(who).lower(), S["bark_wait"], "%s's remark to end" % who)
                except Fail: pass                         # (then 45-90 s before his next remark)
                self.g.advance(S["bark_settle"]); self.round_to_back(who, attempt)
            p = self.cpos(who); d = self.pos() - p
            self.log("   strangle %s: behind? 47 at %s (%.0f cm, bearing %.0f), facing %s, state %s" % (who, np.round(self.pos()),
                     np.linalg.norm(d[[0, 2]]), math.degrees(math.atan2(d[2], d[0])), self.facing(who), self.state(who)))
            if os.environ.get("C47_WALK_SHOTS"):
                os.makedirs(os.environ["C47_WALK_SHOTS"], exist_ok=True)
                self.g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "back_%d.png" % (attempt + 1)))
            # the wire out HERE: behind_cm (outside the engine's 2 m near radius, where a guard sees 47 whatever way he
            # faces) and behind his cone; then straight in and pull at once
            # sneak walk from here (hero +0x3034 bit 0x40000): the engine's 2 m "sees 47 whatever way he faces" radius
            # skips a sneaking 47 (tasks/FIXES.md, suspicion meter engine findings) - how a wire kill works at all
            self.g.key_down("sneak"); self.g.step(int(S["sneak_frames"]))
            self.log("   strangle %s: sneaking %s" % (who, bool(self.g.p.u32(self.g.hero() + 0x3034) & 0x40000)))
            if not drawn and not close: self.draw(wire)
            if "attack" in self.state(who).lower(): self.g.key_up("sneak"); raise Fail("%s saw the wire (state %s)" % (who, self.state(who)))
            self.approach(who, dist=S["strangle_cm"])
            if not drawn and close:
                self.draw(wire); self.log("   strangle %s: wire out at %.0f cm, his state %s" % (who, self.dist(self.cpos(who)), self.state(who)))
            self.log("   strangle %s: try %d at %.0f cm, his state %s, facing %s" % (who, attempt + 1, self.dist(self.cpos(who)), self.state(who), self.facing(who)))
            if os.environ.get("C47_WALK_SHOTS"):
                os.makedirs(os.environ["C47_WALK_SHOTS"], exist_ok=True)
                self.g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "strangle_%d.png" % (attempt + 1)))
            self.lclick(True)                                   # the wire tightens only while fire is held
            try: self.wait(lambda: self.dead(who), S["strangle_hold"], "%s strangled" % who)
            except Fail: self.lclick(False); self.g.key_up("sneak"); self.log("   strangle %s: try %d missed" % (who, attempt + 1)); continue
            self.lclick(False); self.g.key_up("sneak"); self.g.advance(1.5); return True
        raise Fail("could not strangle %s" % who)

    def view_dir(self, who):
        """The direction a character LOOKS (x-z atan2 degrees), as the engine's own view-cone test gets it
        (suspicion.rs rate, HitmanDlc 0fdfcf00): the local forward at [track-link +4] (3 floats) turned into world
        space by track-link vfunc 0x1a0(&dir). None if unreadable."""
        try:
            t = self.char(who); g = self.g; vd = g.p.u32(t + 4)
            if not vd: return None
            buf = g.remote.alloc(g.p.read(vd, 12))
            g.remote.call(self._vf(t, 0x1a0), (buf,), this=t)
            x, y, z = struct.unpack("<3f", g.p.read(buf, 12))
            if abs(x) + abs(z) < 1e-4: return None
            return math.degrees(math.atan2(z, x))
        except (OSError, Fail, struct.error): return None

    def facing(self, who):
        """A standing character's facing (x-z atan2 degrees), from the level data: the yaw of the plain spot
        (levelnav SPOT_CLASSES: his guard point, C1_4 ToiletLobby) he stands on within spot_cm, else his own placed
        yaw while he is within facing_near_cm of where he was placed; + the walk offset (47's convention).
        None when neither applies."""
        live = self.view_dir(who)
        if live is not None: return live
        p = self.cpos(who); best = None
        for k, q in self.nav.spots:
            d = float(np.linalg.norm((q - p)[[0, 2]]))
            if d < S["spot_cm"] and abs(q[1] - p[1]) < 200 and (best is None or d < best[0]): best = (d, k)
        if best: return self.nav.yaws[best[1]]          # a spot's yaw IS the look direction (live view_dir agreed: C1_4 ToiletLobby -130)
        n = who.replace("_", " ") if who not in self.nav.yaws else who
        if who.startswith("@") or n not in self.nav.yaws: return None
        if np.linalg.norm((self.nav.objects[n] - p)[[0, 2]]) > S["facing_near_cm"]: return None
        return self.nav.yaws[n] + S["walk_heading_offset"]

    def behind(self, who, attempt=0):
        """The floor point behind_cm behind a character. His facing is not readable yet (characters other than 47 are
        not ZT1Objs: no matrix at +0x8c4; their track-link geometry has position at +8 only, 2026-12-03), so attempt
        0 = the far side of him from 47, 1 / 2 = 90 degrees either way, 3 = 47's side."""
        p = self.cpos(who); fc = self.facing(who)
        if fc is not None:                              # known facing: the first spot behind him (straight behind, then
            room = self.nav.room_of(p)                  # up to 90 degrees either side: all outside his cone) inside his
            lo, hi = self.nav.rooms[room] if room else (None, None)   # room's box (a small room: C1_4 toilet lobby)
            m = S["behind_wall_cm"]; offs = (0, 30, -30, 60, -60, 90, -90)
            for k in range(len(offs)):
                f = math.radians(fc + 180 + offs[(k + attempt) % len(offs)])
                q = p + S["behind_cm"] * np.array([math.cos(f), 0.0, math.sin(f)])
                if lo is None or (lo[0] + m <= q[0] <= hi[0] - m and lo[2] + m <= q[2] <= hi[2] - m): return q
            f = math.radians(fc + 180)
            return p + S["behind_cm"] * np.array([math.cos(f), 0.0, math.sin(f)])
        d = p - self.pos(); d[1] = 0; n = np.linalg.norm(d)
        f = math.atan2(d[2], d[0]) if n > 1 else 0.0
        f += math.radians((0, 90, -90, 180)[attempt % 4])
        return p + S["behind_cm"] * np.array([math.cos(f), 0.0, math.sin(f)])

    def round_to_back(self, who, attempt):
        """Out of his sight round to his back: via the side point nearer 47 (90 degrees off his facing, circle_cm
        out), then the spot behind him. Without a known facing: straight to the guessed spot."""
        fc = self.facing(who); p = self.cpos(who)
        if fc is not None:
            d = self.pos() - p; side = 90 if math.sin(math.atan2(d[2], d[0]) - math.radians(fc)) > 0 else -90
            f = math.radians(fc + side + (side // 2))       # 135 degrees round on the near side
            try: self.walk_to(p + (S["behind_cm"] + S["circle_cm"]) * np.array([math.cos(f), 0.0, math.sin(f)]), tol=S["behind_tol"], secs=10.0)
            except Fail: pass
        q = self.behind(who, attempt)
        try: self.walk_to(q, tol=S["behind_tol"], secs=10.0)
        except Fail: self.log("   behind %s: could not reach %s (at %s)" % (who, np.round(q), np.round(self.pos())))

    # ------------------------------------------------------------------ guns: closed-loop aim through the mouse
    def fp_view(self):
        """The camera as c47menu last set it (export c47menu_fpview: rows forward / up / right, position, frame
        counter; written every camera set in first person). (forward, position, counter) or None."""
        try:
            if getattr(self, "_fpva", None) is None:
                from pe_util import Bin
                b = Bin(ASI); self._fpva = self.g.p.modules()[os.path.basename(ASI).lower()] + b.exports["c47menu_fpview"] - b.base
            v = struct.unpack("<16f", self.g.p.read(self._fpva, 64))
            return np.array(v[0:3]), np.array(v[9:12]), v[12]
        except Exception as e:
            self.log("   fp_view: %s" % e); return None

    def first_person(self, on=True):
        """F1 (c47menu FirstPersonKey): the eye on 47, shots follow the view up / down (test_first_person_aim)."""
        def is_on():
            v = self.fp_view()
            if v is None: return False
            c0 = v[2]; self.g.step(2); v2 = self.fp_view()
            return v2 is not None and v2[2] != c0 and float(np.linalg.norm((v2[1] - self.pos())[[0, 2]])) < 60
        if is_on() == on: return True
        self.g.press("f1"); self.g.advance(0.6)
        if is_on() != on: self.g.press("f1"); self.g.advance(0.6)
        return is_on() == on

    def aim_point(self, who, part="head"):
        p = self.cpos(who).copy(); p[1] += S["aim_head_cm"] if part == "head" else S["aim_chest_cm"]
        return p

    def aim_err(self, target):
        """(yaw error, pitch error) in degrees from the camera's forward to `target`, + the view distance."""
        v = self.fp_view()
        if v is None: return None
        f, eye, _ = v; d = np.asarray(target, float) - eye
        yv = math.degrees(math.atan2(f[2], f[0])); yt = math.degrees(math.atan2(d[2], d[0]))
        pv = math.degrees(math.asin(max(-1, min(1, f[1] / max(1e-6, np.linalg.norm(f))))))
        pt = math.degrees(math.atan2(d[1], np.linalg.norm(d[[0, 2]])))
        return (yt - yv + 180) % 360 - 180, pt - pv, float(np.linalg.norm(d))

    def aim(self, who, part="head", tol=None, tries=None):
        """Closed loop: move the mouse by the angle error times the LEARNED mouse gain (px per degree, sign included,
        re-estimated from what each move really turned), until the crosshair (view centre) is within tol degrees of
        the target point. The point leads a walking target by its velocity x aim_lead_secs. Returns the last error."""
        tol = S["aim_tol_deg"] if tol is None else tol
        kx = getattr(self, "_kx", -S["turn_px_per_deg"]); ky = getattr(self, "_ky", S["turn_px_per_deg"])
        e = None
        for _ in range(int(S["aim_tries"] if tries is None else tries)):
            p0 = self.cpos(who); self.g.step(2); p1 = self.cpos(who)
            vel = (p1 - p0) / (2 * self.g_dt())
            tgt = self.aim_point(who, part) + vel * S["aim_lead_secs"]
            e = self.aim_err(tgt)
            if e is None: return None
            self.cap["note"] = "aiming at %s's %s: error %.1f deg sideways, %.1f deg up/down, %.1f m" % (who, part, e[0], e[1], e[2] / 100)
            if abs(e[0]) < tol and abs(e[1]) < tol: return e
            dx = max(-S["aim_max_px"], min(S["aim_max_px"], e[0] * kx)); dy = max(-S["aim_max_px"], min(S["aim_max_px"], -e[1] * ky))
            self.look(dx, dy)
            e2 = self.aim_err(tgt)
            if e2 is None: return e
            # learn the gain: px moved / degrees turned (only from moves big enough to measure)
            if abs(dx) > 4 and abs(e[0] - e2[0]) > 0.3: kx = 0.3 * kx + 0.7 * max(-300, min(300, dx / (e[0] - e2[0])))
            if abs(dy) > 4 and abs(e[1] - e2[1]) > 0.3: ky = 0.3 * ky + 0.7 * max(-300, min(300, -dy / (e[1] - e2[1])))
            self._kx, self._ky = kx, ky
        return e

    def g_dt(self):
        try: return struct.unpack("<d", self.g.p.read(self.g._vdt, 8))[0] or 1 / 30
        except Exception: return 1 / 30

    def ammo(self):
        """{item: rounds} as the engine counts them (test_checkpoint.inventory reserve), for guns / ammo."""
        try:
            import test_checkpoint as tc
            return {n: r for _, n, r in tc.inventory(self.g) if "Ammo" in n or "Beretta" in n or "Hardballer" in n}
        except Exception as e: return str(e)[:40]

    def speed(self):
        p0 = self.pos(); self.g.step(2); return float(np.linalg.norm((self.pos() - p0)[[0, 2]])) / (2 * self.g_dt())

    def watched_by(self, who):
        """Degrees between where `who` looks and the direction to 47 (0 = straight at 47; > 100 = 47 is behind him)."""
        # a walking man faces where he walks: his "view" (track-link forward) points back at 47 for most of a walk
        # (try11: the Red Dragon negotiator walking south, 47 10 m behind him to the north, view 5-20 deg off 47 -
        # a head turn or the engine's look target, not his body); so a walker's direction counts, a stander's view
        p0 = self.cpos(who); self.g.step(4); p1 = self.cpos(who)
        sp = float(np.linalg.norm((p1 - p0)[[0, 2]])) / (4 * self.g_dt())
        if sp > S["walker_cms"]: v = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0]))
        else: v = self.view_dir(who)
        if v is None: return None
        d = self.pos() - p1
        return abs((math.degrees(math.atan2(d[2], d[0])) - v + 180) % 360 - 180)

    def witnesses(self, skip=()):
        """Living characters that would see 47 now: within witness_cm, 47 inside their view cone (witness_cone_deg
        either side of where they look, read live: view_dir), no wall between (gridnav sight). [(name, metres)]"""
        out = []; p = self.pos(); self._coming = set()
        grid = self.grid if S.get("nav") == "grid" else None
        names = [n for n in self.chars() if n not in skip and n != "Hero" and not self.dead(n)]
        q0 = {}
        for n in names:
            try: q0[n] = self.cpos(n)
            except Fail: pass
        self.g.step(4); dt = 4 * self.g_dt()
        for n in q0:
            try: q = self.cpos(n)
            except Fail: continue
            d = float(np.linalg.norm((p - q)[[0, 2]]))
            if d > S["witness_cm"] or abs(p[1] - q[1]) > 300: continue
            mv = q - q0[n]
            # a walker looks where he walks (as in watched_by: try22 waited on a street guard walking AWAY whose
            # head-look pointed back at 47)
            walker = float(np.linalg.norm(mv[[0, 2]])) / dt > S["walker_cms"]
            if walker: v = math.degrees(math.atan2(mv[2], mv[0]))
            else: v = self.view_dir(n)
            if v is None: continue
            off = abs((math.degrees(math.atan2(p[2] - q[2], p[0] - q[0])) - v + 180) % 360 - 180)
            if off > S["witness_cone_deg"] and d > S["witness_near_cm"]: continue
            if grid is not None and not grid.sight(q, p): continue
            out.append((n, round(d / 100.0, 1)))
            if walker and off < 60: self._coming.add(n)          # walking at 47: he will not look away by himself
        return out

    def shoot(self, who, weapon=None, dist=None):
        """A gun aimed through the mouse: up to `dist` (with a clear line on the walkable map), wait until he looks
        away, gun out, first person, closed-loop aim at his head (aim), one shot, re-aim, until he is dead. Head first;
        after aim_head_misses misses the chest."""
        dist = S["shoot_cm"] if dist is None else dist
        if self.dist(self.cpos(who)) > S["shoot_keep_cm"]:       # within range already: don't walk at him (try31: the
            self.note("closing in on %s (to %.0f m)" % (who, dist / 100))   # walk-up turned round as he passed, 18 s lost)
            self.approach(who, dist=dist, run=self.dist(self.cpos(who)) > S["shoot_run_cm"])
        for _ in range(int(S["shoot_wait_secs"] / 0.25)):          # draw only when he does not look at 47
            w = self.watched_by(who); wit = self.witnesses(skip=(who,))
            near = self.dist(self.cpos(who)) < S["shoot_min_cm"]        # close by, his head turns to 47 and he sees the
            if (w is None or w > S["shoot_behind_deg"]) and not wit and not near: break   # gun (try23 / try24: drew at 3.5 m, he ran)
            if near and not wit: self.note("waiting for %s to walk on (%.1f m, too close to draw unseen)" % (who, self.dist(self.cpos(who)) / 100)); self.g.advance(0.25); continue
            if wit: self.note("waiting: %s would see it" % ", ".join("%s (%.0f m)" % x for x in wit))
            else: self.note("waiting for %s to look away (he looks %.0f deg off 47)" % (who, w))
            if self.dist(self.cpos(who)) > max(dist, S["shoot_keep_cm"]):   # keep up only when he gets far: walking
                try: self.approach(who, dist=dist, secs=3.0, run=True)    # up to him cost the shot in try20 (47 stuck on a wall)
                except Fail: pass
            else: self.g.advance(0.25)
        if weapon and not same_item(self.held(), weapon):
            self.note("drawing the %s" % weapon); self.draw(weapon)
        fp = self.first_person(True)
        self.log("   shoot %s: first person %s, %.0f cm, he looks %s deg off 47, state %s" % (
            who, fp, self.dist(self.cpos(who)), self.watched_by(who), self.state(who)))
        misses = 0; shots = 0; k0 = getattr(self, "_kturn", None)   # turns learned in first person are not walking ones
        try:
            while shots < S["shoot_max_shots"] and not self.dead(who):
                if self.dist(self.cpos(who)) > max(dist * 1.3, S["shoot_max_cm"]):   # in range: shoot, don't chase
                    self.first_person(False); self.approach(who, dist=max(dist, 0.9 * S["shoot_keep_cm"]), run=True); self.first_person(True)   # he walks as fast as 47: run (try20)
                self.cruise(False)
                part = "head" if misses < S["aim_head_misses"] else "chest"
                d = self.dist(self.cpos(who))
                tol = min(S["aim_tol_deg"], S["aim_tol_frac"] * math.degrees(math.atan2(S["aim_radius_cm"][part] if isinstance(S.get("aim_radius_cm"), dict) else (12.0 if part == "head" else 20.0), d)))
                e = self.aim(who, part, tol=max(0.15, tol))
                a0 = self.ammo()
                self.lclick(True); self.g.step(3); self.lclick(False); shots += 1; self.g.step(3)
                self.log("   shoot %s: shot %d at the %s, aim error %s, ammo %s -> %s, 47 moving %.0f cm/s" % (
                    who, shots, part, None if e is None else "%.2f / %.2f deg at %.0f cm" % e, a0, self.ammo(), self.speed()))
                self.g.advance(S["shoot_gap_secs"])
                if not self.dead(who):
                    misses += 1; self.note("shot %d: %s still standing - re-aim" % (shots, who))
                else:
                    self.note("shot %d: %s is down (%s)" % (shots, who, part))
        finally:
            self.first_person(False)
            if k0 is not None: self._kturn = k0
        self.wait(lambda: self.dead(who), 5.0, "%s shot dead" % who); self.g.advance(1.0)

    def take_count(self):
        """c47menu_take() (ctx_hold.rs): takes chosen | T tries << 8 | cancels << 16. The export is `mov eax, [HC_TAKES];
        ret`, so the counter is read straight from memory. None if it can't be read."""
        try:
            if getattr(self, "_takea", None) is None:
                from pe_util import Bin
                b = Bin(ASI); f = self.g.p.modules()[os.path.basename(ASI).lower()] + b.exports["c47menu_take"] - b.base
                code = self.g.p.read(f, 8)
                if code[:3] in (b"\x55\x89\xe5", b"\x55\x8b\xec"): code = code[3:]   # 12-23 build: push ebp; mov ebp,esp first
                if code[0] != 0xA1: self.log("   take_count: export starts %02x, not mov eax,[x]" % code[0]); self._takea = 0
                else: self._takea = struct.unpack("<I", code[1:5])[0]
            return struct.unpack("<I", self.g.p.read(self._takea, 4))[0] if self._takea else None
        except Exception as e:
            self.log("   take_count: %s" % e); self._takea = 0; return None

    def step_back_from(self, b, cm=110.0):
        """Standing on top of b: a step back so it is in front, under the crosshair when looking down."""
        if self.dist(b) < 70:
            p = self.pos(); d = p - b; d[1] = 0.0
            if float(np.linalg.norm(d)) < 10: d = np.array([math.cos(math.radians(self.heading())), 0.0, math.sin(math.radians(self.heading()))])
            d /= (float(np.linalg.norm(d)) or 1.0)
            try: self.walk_to(b + cm * d, tol=30.0, secs=6.0)
            except Fail as e: self.log("   step back from %s: %s" % (np.round(b), e))
            if self.dist(b) < 50:                                # full2 (12-23): still on the body - plain S back
                self.g.hold("back", 0.6); self.g.advance(0.3)
            self.log("   step back from %s: 47 %.0f cm from it" % (np.round(b), self.dist(b)))

    def sweep(self, b, press, ok, what):
        """Face floor point b and move the crosshair down over it in steps (clothes_pitch_px) and a little to each
        side, press() at each spot until ok(). The look is put back level after. True = ok."""
        self.face(b, tol=6); down = 0.0; k = self.kturn()
        try:
            for dy in [float(v) for v in str(S["clothes_pitch_px"]).split()]:
                self.look(0, dy - down); down = dy
                for yaw in (0.0, -10.0, 20.0, -10.0):
                    if yaw: self.look(yaw * k, 0)
                    self.note("%s: crosshair %d px down, %+.0f deg" % (what, dy, yaw))
                    r = press(dy, yaw)
                    if ok(): self.log("   %s: done (crosshair %d px down, %+.0f deg)" % (what, dy, yaw)); return True
                    self.log("   %s: %d px down %+.0f deg: %s (47 %.0f cm from it)" % (what, dy, yaw, r or "nothing", self.dist(b)))
            return False
        finally:
            self.look(0, -down)

    def take_clothes(self, who):
        """T (c47menu TakeClothesKey) works only with the body under the CROSSHAIR: c47menu then opens the game's
        context menu and picks "Take clothes". Elsewhere T is the game's own key (in this build the debug wireframe
        toggle). So: stand a step from the body, face it, and sweep the crosshair down / sideways over it, T at each
        spot. c47menu's counter tells what happened: no T try = nothing under the crosshair (T again at once to undo
        the wireframe); a try that ended in Cancel = something else there (the amulet)."""
        d0 = self.dress()
        if d0 == who: self.log("   take_clothes %s: 47 already wears them (the use key at the body took them)" % who); return True
        if self.cpos(who)[1] < -S["drag_fell_cm"]: raise Fail("%s's body is down the sewer" % who)
        self.note("walking up to %s's body for his clothes" % who)
        if self.dist(self.cpos(who)) > S["clothes_near_cm"]:     # near enough to sweep the crosshair over him: no more
            # stop at ~1.4 m (0350 trace, 12-23): stopping at clothes_cm the run carried 47 to 25 cm and face() spent
            # 20 s turning to a point under his feet while a street guard found the body
            # gtrace5/7/8 (12-23): even stopping at 1.4 m the RUN carried 47 onto the body (12 cm, at 402, 4697), where
            # no crosshair turn finds a menu and S does not move him. Run to 3 m, then walk the rest
            try:
                if self.dist(self.cpos(who)) > 300 + S["shoot_run_cm"]:
                    self.approach(who, dist=300.0, near_ok=True, secs=12.0, run=True)
                self.cruise(False)
                self.approach(who, dist=90.0, near_ok=True, secs=10.0, run=False)   # 107-110 cm took them, 112-163 not (gtrace9-12)
            except Fail as e: self.log("   take_clothes: %s - trying from here" % e)
            self.log("   take_clothes: 47 stopped %.0f cm from him" % self.dist(self.cpos(who)))
        self.cruise(False)
        b = self.cpos(who)
        # gtrace6 (12-23 12:10): the context menu's entry count (CrossHairSelection +0x15) stayed 0 all the way down
        # to 900 px, so a tilt-until-menu scan wasted 13 s; what got 47 to a good distance (71 cm, clothes on the
        # sweep's 2nd spot) was half a second of S from on top of him - the facing stays, no face() (21 s in
        # probe_clothes). Every second counts: the street guards turn at ~t184.
        if self.dist(b) < 60: self.g.hold("back", 0.5); self.g.advance(0.3)
        # (12-23: a find-the-menu scan - turn by the over-the-shoulder camera's 35 cm offset, tilt until the game's
        # CrossHairSelection count > 0, then T - never saw a menu in gtrace8/9 and cost 10-12 s; out again.)
        self.step_back_from(b)
        def press(dy, yaw):
            # the use key first: at a body its first menu entry is "Take clothes" (try21, try25-27: it took them at
            # once); on the amulet lying beside him it picks that up, which is wanted too
            # gtrace3/4 (12-23): the use key walks 47 onto the body (71 -> 16 cm) to strip it; T 1 s later most likely
            # cut that short (pick_up's sweep never presses T, and in try25 its use key took the clothes). Wait up to
            # 4 s for the dress while 47 still moves, before T
            p0 = self.pos(); self.g.press("action"); walked = False
            for k_ in range(8):                                   # (stripping is standing still: once he walked,
                self.g.advance(0.5)                               # wait the whole 4 s)
                if self.dress() != d0: return "taken"
                walked = walked or float(np.linalg.norm((self.pos() - p0)[[0, 2]])) > 10.0
                if not walked and k_ >= 3: break                 # gtrace14 (12-23): the strip took over 1 s
            n0 = self.take_count(); self.g.press("t"); self.g.advance(1.2); n1 = self.take_count()
            missed = n0 is not None and n1 is not None and ((n1 >> 8) & 0xff) == ((n0 >> 8) & 0xff)
            if missed: self.g.press("t"); self.g.advance(0.2)          # T went to the game (wireframe): undo it -
            if self.dress() != d0: return "taken"                      # also when the use key's strip landed meanwhile
            if missed: return "nothing under the crosshair"
            if n0 is not None and n1 is not None and (n1 >> 16) != (n0 >> 16): return "a menu without Take clothes"
            return "?"
        for k in range(2):
            if self.sweep(b, press, lambda: self.dress() != d0, "taking %s's clothes" % who): return True
            # full3 (12-23): the first use-key press picked up the amulet beside him and walked 47 onto the body
            # (71 -> 16 cm); the rest of the sweep looked down from on top of it. Step back and sweep again.
            if k == 0 and self.dist(b) < 60: self.step_back_from(b)
            else: break
        if os.environ.get("C47_WALK_SHOTS"): self.g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "clothes_failed.png"))
        raise Fail("could not take %s's clothes" % who)

    def frisk(self, guard, box, secs=45.0):
        """Let a door guard search 47: walk towards `box` until the guard leaves his post state (he takes over 47's
        controls: msg_DisableControls, comes over, talks, frisks), then no input at all until he is back at it."""
        inv0 = self.inventory(); st0 = self.state(guard); end = self.t() + secs
        self.note("walking in: %s will stop 47 and search him" % guard)
        def busy():
            s_ = self.state(guard).lower()
            return any(k in s_ for k in ("strip", "dialog", "search"))
        try: self.walk_to(box, tol=40.0, secs=12.0)
        except Fail as e: self.log("   frisk: walking in stopped (%s)" % e)
        self.cruise(False)
        if not busy():
            try: self.wait(busy, 6.0, "%s searching 47" % guard)
            except Fail: self.log("   frisk: %s did not come (state %s)" % (guard, self.state(guard))); return False
        self.log("   frisk: %s %s" % (guard, self.state(guard)))
        self.note("hands off: %s searches 47" % guard)
        while busy() and self.t() < end: self.g.advance(0.5)
        self.g.advance(1.0)
        inv1 = self.inventory()
        self.log("   frisk: done (%s), taken: %s, kept: %s" % (self.state(guard), sorted(set(inv0) - set(inv1)), sorted(inv1)))
        return True

    def body_near(self, cm):
        """A dead character within cm of 47."""
        p = self.pos()
        for n in self.chars():
            try:
                if self.dead(n) and float(np.linalg.norm((self.cpos(n) - p)[[0, 2]])) < cm: return True
            except Fail: pass
        return False

    def dragging(self):
        """47's state bit 0x200000 (test_action_keys): he holds a body."""
        try: return bool(self.g.p.u32(self.g.hero() + 0x3034) & 0x200000)
        except Exception: return False

    def grab(self, who):
        """Walk up to `who`'s body and take hold of it (B, c47turn: the nearest dead body within 1.6 m)."""
        self.cruise(False)                                       # no run key down: run held while dragging drops the body
        self.note("walking up to %s's body" % who)
        # c47turn reaches 1.6 m: within drag_cm (+25: gtrace10, 12-23 - from 150 cm the approach got stuck 24 s by the
        # body and the fence while the street guards came round), grab from here
        if self.dist(self.cpos(who)) > S["drag_cm"] + 25.0:
            try: self.approach(who, dist=S["drag_cm"], near_ok=True, secs=12.0, run=self.dist(self.cpos(who)) > S["shoot_run_cm"])
            except Fail as e: self.log("   drag: %s - trying from here" % e)
        self.cruise(False)       # c47turn takes the nearest body within 1.6 m: no
        self.wait_unseen(who, "grabbing %s's body" % who)          # need to stand on him (try27: 20 s spent on that)
        self.look(0, S["look_down_px"])
        for k in range(4):
            self.g.press("laptop"); self.g.step(5)
            if self.dragging(): break
            if k == 1:                                           # not from here: closer
                self.log("   drag: B did not grab at %.0f cm - closer" % self.dist(self.cpos(who)))
                try: self.approach(who, dist=60.0, near_ok=False, secs=6.0)
                except Fail: pass
            else: self.look(0, S["look_down_px"] if k == 0 else -S["look_down_px"])
        if not self.dragging(): raise Fail("B at %s: 47 is not dragging" % who)
        self.log("   drag %s: holding the body at %s (body %s)" % (who, np.round(self.pos()), np.round(self.cpos(who))))

    def hide(self, who, box, gun, route, nudge=None, secs=90.0, shots=5, strip=False, item=None):
        """Drag a body into a hole too big to step across (C1_3's open sewer; probes 12-23 in
        tasks/notes/playthrough-c1_3.md): the body trails 47, pulled straight at his hand, so it only gets over the
        hole by cutting a corner of his path round it. route = 47's path (backing); all but the last two points
        fast (S held down), the last two - the legs round the hole - in the short holds the probes used, and he
        lets go the moment the body's root is inside `box` (x0,x1,z0,z1). A body that hangs on the edge (legs on
        the floor) gets a nudge: from `nudge`, shots with `gun` at the body part still on the floor nearest the
        hole (loop2: one shot sent it down)."""
        import test_saves_ragdoll as rg
        x0, x1, z0, z1 = box; c = np.array([(x0 + x1) / 2.0, 0.0, (z0 + z1) / 2.0])
        self.grab(who); t = self.char(who); end = self.t() + secs
        self.log("   hide %s: holding the body at %s, t%.1f" % (who, np.round(self.pos()), self.t()))
        def over():
            # the root inside the box, or (0339 trace, 12-23) half the body's parts over the hole: there the root
            # trailed past the hole's east end onto the lid while half the body crossed it - let go then (the "real"
            # probe let go at 9 of 16 and it fell)
            b = self.cpos(who)
            if x0 <= b[0] <= x1 and z0 <= b[2] <= z1: return True
            try: P = rg.particles(self.g, t)
            except Exception: return False
            n = int(((P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 2] > z0) & (P[:, 2] < z1)).sum())
            if self.t() - seen[0] >= 1.0 and self.dist(c) < 600:      # full4 (12-23): where does the body trail?
                if seen[1] is not None and float(np.linalg.norm((b - seen[1])[[0, 2]])) < 5 and not seen[2]:
                    seen[2] = True; self.hide_shot("snag")           # gtrace11: the root sat at (320, 5993) 5 s
                seen[1] = b
                seen[0] = self.t(); self.log("   hide %s: t%.1f 47 %s root %s, %d parts over, parts x %.0f..%.0f z %.0f..%.0f, drag %s" % (
                    who, self.t(), np.round(self.pos()), np.round(b), n, P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max(), self.dragging()))
            # strip3 (12-23 20:45): the use key stripped him the moment the root passed the west kerb (x 368), but the
            # stripped body then lay on the rim (0 parts over), the nudge took 12 s and StreetGuard1 saw it at t184.9.
            # strip1: 0 -> 8 parts over in the last 1.5 s of the route. For a strip: go at 4, half of him over the hole
            return n >= (4 if strip else 8)
        seen = [-9.0, None, False]
        route = [np.asarray(v, float) for v in route]
        hit = False
        k0 = 0
        if item and not self.has(item) and len(route) > 4:
            # strip7/8 (12-23 21:10-21:20): the amulet is not on the street where he fell - the game's action list
            # offers "Pick up Red Dragon Amulet" mid-drag (strip1/8 pictures, t154-160): it goes with the body. The use
            # key right after the grab (t145) did nothing; so drag the first two route points, then the use key, and
            # hold him again if that ended the drag
            self._drag_walk(who, route[1], route[1], False, end, via=route[:2], fast=True); k0 = 2
            d0 = self.dress(); self.g.press("action")
            for _ in range(8):
                self.g.advance(0.25)
                if self.has(item) or self.dress() != d0: break
            self.log("   hide %s: use key for %s: %s, dress %s, drag %s, t%.1f" % (who, item, "got it" if self.has(item) else "no",
                     self.dress(), self.dragging(), self.t()))
            if not self.dragging():
                # strip9 (12-23 21:25): got it at t148, but the drag ended and the grab again from 75 cm held him low
                # (y 31, at the hole y 11 - flat), the use key there stripped nothing. The first grab, from 37 cm, lifts
                # him (y 79): walk up close first
                # strip10: already 44 cm off, approach(40) fumbled 20 s (grab t169.6, the street guards saw the drag at
                # t184) - but that grab lifted him (y 60). Only close in from further than 55 cm, 3 s at most
                if self.dist(self.cpos(who)) > 55.0:
                    try: self.approach(who, dist=50.0, near_ok=True, secs=3.0, run=False)
                    except Fail as e: self.log("   hide %s: close up: %s" % (who, e))
                self.grab(who)
                self.log("   hide %s: holding him again, body y %.0f, t%.1f" % (who, self.cpos(who)[1], self.t()))
        if len(route) > 2:
            hit = self._drag_walk(who, route[-3], route[-3], False, end, via=route[k0:-2], fast=True, stop=over)   # via ends at the goal: no map detour
            self.log("   hide %s: at the hole t%.1f, 47 %s, body %s" % (who, self.t(), np.round(self.pos()), np.round(self.cpos(who))))
        if not hit:
            hit = self._drag_walk(who, route[-1], route[-1], False, end, via=route[-2:], stop=over)   # straight legs (the map blocks x 340-680 here)
        self.hide_shot("release")
        if strip:
            # strip1 (12-23 20:35): let go, the clothed body dropped in at once (root y -41) and there was nothing left to
            # strip; but the release picture showed the game's own action list offering "Take clothes (T)" while 47
            # still held him. strip2: T there took nothing (c47menu's count 0 - no crosshair selection), so the use key,
            # which picks the list's first entry. A strip that ends the drag lets the stripped body fall in by itself.
            d0 = self.dress(); self.g.press("action")
            for _ in range(12):
                self.g.advance(0.25)
                if self.dress() != d0: break
            self.log("   hide %s: use key while holding him: %s t%.1f, drag %s, root %s" % (who,
                     "stripped" if self.dress() != d0 else "no strip", self.t(), self.dragging(), np.round(self.cpos(who))))
        if not strip or self.dragging(): self.g.press("laptop")   # a strip may end the drag itself: B again would re-grab
        self.tick(30)
        def parts(): return rg.particles(self.g, t)
        P = parts(); n = int(((P[:, 0] > x0) & (P[:, 0] < x1) & (P[:, 2] > z0) & (P[:, 2] < z1)).sum())
        self.log("   hide %s: let go %s t%.1f, root %s, %d of %d parts over the hole, y %.0f..%.0f" % (who,
                 "over the hole" if hit else "at the end of the route", self.t(), np.round(self.cpos(who)), n, len(P), P[:, 1].min(), P[:, 1].max()))
        down = lambda: parts()[:, 1].max() < -100
        if strip and self.dress() == "Hero" and not down():
            # strip: take his clothes now, while he hangs over the hole (clothed1, 12-23 19:50: a clothed body is lifted
            # by the drag and crosses the opening's 10 cm kerb; a stripped one drags flat and parks at the kerb, gtrace11-16)
            try:
                self.take_clothes(who)
                self.log("   hide %s: stripped at the hole t%.1f, body y %.0f..%.0f" % (who, self.t(), parts()[:, 1].min(), parts()[:, 1].max()))
            except Fail as e: self.log("   hide %s: strip: %s" % (who, e))
            self.g.advance(1.0)
        if strip and not down() and self.dress() != "Hero":
            # strip6 (12-23 21:05): stripped at 8/16 over, the body stayed hanging on the rim (y -69..25); the gun nudge
            # took 11 s to start, five shots did not move it and StreetGuard1 shot 47 for the drawn gun. He is still
            # beside it: take hold again and back on east along the north side - a flat body pulled over the opening
            far = route[-1] + np.array([80.0, 0.0, 0.0])
            try:
                self.grab(who)
                self._drag_walk(who, far, far, False, self.t() + 6.0, via=[far], stop=down)
            except Fail as e: self.log("   hide %s: pull: %s" % (who, e))
            if self.dragging(): self.g.press("laptop"); self.tick(30)
            self.log("   hide %s: pulled again t%.1f, root %s, body y %.0f..%.0f" % (who, self.t(), np.round(self.cpos(who)),
                     parts()[:, 1].min(), parts()[:, 1].max()))
            self.g.advance(1.0)
        if down() or nudge is None: return
        try: self.walk_to(np.asarray(nudge, float), tol=50.0, secs=15.0)
        except Fail as e: self.log("   hide %s: nudge spot: %s" % (who, e))
        self.draw(gun); self.first_person(True)
        try:
            for k in range(shots):
                P = parts(); up = P[P[:, 1] > -5]
                if not len(up) or down(): break
                tgt = up[np.argmin(np.linalg.norm((up - c)[:, [0, 2]], axis=1))] + np.array([0.0, 5.0, 0.0])
                self.aim_point = lambda w_, part="head", q=tgt: q.copy()
                try: e = self.aim(who, tol=0.6)
                finally: del self.aim_point
                self.lclick(True); self.g.step(3); self.lclick(False); self.tick(20); P = parts()
                self.log("   hide %s: nudge shot %d at %s (aim error %s): body y %.0f..%.0f, t%.1f" % (who, k + 1, np.round(tgt),
                         None if e is None else "%.1f/%.1f deg" % e[:2], P[:, 1].min(), P[:, 1].max(), self.t()))
        finally: self.first_person(False)
        self.holster()

    def drag(self, who, to, secs=150.0, over=False, via=(), spot=None):
        """B at the body (c47menu DragKey, c47turn: the nearest dead body within 1.6 m), walk BACKWARDS to `to`, B to
        let go. over = `to` is a hole (C1_3's open sewer): the body trails in front of 47 along his own path, so 47
        stops drag_over_cm short of it on his side, then backs on towards its centre until the body is over it
        (_drag_creep) and lets go.
        via = points to pass on the first try (C1_3: wide of the bollards at z 5330, where the body caught twice);
        spot = the side of the hole to back across from (C1_3: from the west, along the open north half - the south
        half is a see-through grate, Sewer_Metal_002, that bodies lie on).
        Walking backwards: S held in short holds while the mouse steers (no face() loop: try25 spent 50 s on 6.5 m,
        turning in place). Before grabbing and on the way: anyone who could see (witnesses, as before a shot) ->
        stand still with the body until they look away (drag_wait_secs at most, then carry on). Stuck -> side-step,
        then mark the spot blocked and re-plan."""
        self.grab(who)
        to = np.asarray(to, float); end = self.t() + secs; goal = to
        if over:
            # the side of the hole to stand on: walkable spots drag_over_cm from its centre (all round, 15 deg apart),
            # the nearest one to 47 that the map can route to
            cands = [to + S["drag_over_cm"] * np.array([math.cos(math.radians(a)), 0.0, math.sin(math.radians(a))]) for a in range(0, 360, 15)]
            if self.grid is not None:
                cands = [c for c in cands if self.grid.free(*self.grid.rc(c))] or cands
            cands.sort(key=lambda c: self.dist(c))
            goal = cands[0] if spot is None else np.asarray(spot, float)    # spot: the side to come from (C1_3: west)
            # a second side to try if the body does not go down from the first: the nearest spot at least 90 deg round
            other = [c for c in cands[1:] if np.dot((c - to)[[0, 2]], (goal - to)[[0, 2]]) <= 0.0]
        tries = [goal] + (other[:1] if over and other else [])
        k0 = getattr(self, "_kturn", None)                       # turning while dragging is its own gain: don't let it
        try:                                                     # spoil the walking one
            for n, goal in enumerate(tries):
                if n > 0:
                    self.note("the body did not go down - grabbing it again, letting go from the other side")
                    self.approach(who, dist=S["drag_cm"], near_ok=True)
                    self.wait_unseen(who, "grabbing %s's body again" % who); self.look(0, S["look_down_px"])
                    self.g.press("laptop"); self.g.step(5)
                    if not self.dragging(): raise Fail("B at %s again: 47 is not dragging" % who)
                self._drag_walk(who, to, goal, over, end, via=via if n == 0 else ())
                if over:
                    self._drag_creep(who, to)   # try35/36: turning does not swing the body round;
                                                         # it trails 47's own path, so 47 backs on towards the hole
                self.g.press("laptop"); self.g.advance(1.5)
                b = self.cpos(who)
                self.log("   drag %s: let go at %s (body at %s, %.0f cm from %s), %.0f s" % (who, np.round(self.pos()), np.round(b),
                         float(np.linalg.norm((b - to)[[0, 2]])), np.round(to), secs - (end - self.t())))
                if not over: break
                self.g.advance(2.0); b = self.cpos(who)
                if b[1] < to[1] - S["drag_fell_cm"]: self.log("   drag %s: the body fell in (y %.0f)" % (who, b[1])); break
                self.log("   drag %s: the body is still up (y %.0f)" % (who, b[1]))
        finally:
            if k0 is None: self.__dict__.pop("_kturn", None)
            else: self._kturn = k0

    def drag_witnesses(self, skip):
        """Witnesses worth standing still for while dragging: within drag_witness_cm, and not walking straight at 47
        (try26 / try27: StreetGuard2 walked east along the top street towards the sewer alley; standing still only
        let him come closer - against one coming, the only answer is to be done before he gets there). Those coming
        are logged once."""
        wit = [w for w in self.witnesses(skip=(skip,)) if w[1] * 100 <= S["drag_witness_cm"]]
        coming = [w for w in wit if w[0] in self._coming]
        for w in coming:
            if w[0] not in self.__dict__.setdefault("_coming_logged", set()):
                self._coming_logged.add(w[0]); self.log("   drag: %s (%.0f m) is walking this way - not waiting for him" % w)
        return [w for w in wit if w[0] not in self._coming]

    def wait_unseen(self, skip, what, secs=None):
        """Stand still while anyone could see 47 (witnesses, skip = the body); secs at most (drag_wait_secs). True =
        unseen, False = gave up waiting."""
        secs = S["drag_wait_secs"] if secs is None else secs; t0 = self.t(); said = None
        while True:
            wit = self.drag_witnesses(skip)
            if not wit: return True
            names = ", ".join("%s (%.0f m)" % x for x in wit)
            if names.split(" (")[0] != said: self.log("   %s: waiting, %s could see" % (what, names)); said = names.split(" (")[0]
            self.note("%s: standing still, %s could see" % (what, names))
            if self.t() - t0 > secs:
                self.log("   %s: still seen after %.0f s (%s) - carrying on" % (what, secs, names)); return False
            self.g.advance(0.3)

    def _drag_creep(self, who, to, secs=14.0):
        """Over a hole: from the spot beside it, back on straight ACROSS it, in short holds, so the body (which trails
        47's path about 0.8-1.5 m behind - try36: turning 47 round left it behind him) comes over the opening. 47 can
        cross C1_3's sewer opening (try37/40: he stood on it at y 36-43 - the pathfinder floor spans it); the body
        is let go once its root is within drag_in_cm of `to` (or when it drops / 47 drops / 47 is through / stuck)."""
        self.note("backing on across the hole so the body follows onto it")
        p0 = self.pos(); d = (to - p0)[[0, 2]]; n = float(np.linalg.norm(d)) or 1.0; u = np.array([d[0] / n, 0.0, d[1] / n])
        far0 = to + u * S["drag_across_cm"]; far0[1] = to[1]; far = far0
        t_end = self.t() + secs; y47 = self.pos()[1]; mark = (self.t(), self.dist(far)); why = "time up"
        while self.t() < t_end:
            b = self.cpos(who); bd = float(np.linalg.norm((b - to)[[0, 2]]))
            # the body hangs to one side of 47's line (try37/40: 0.55 m east of him backing north): shift 47's line
            # by that sideways offset, so the BODY's line runs over `to` (C1_3: only the north half of the opening
            # is open - the south half is a see-through grate)
            off = (b - self.pos()); off[1] = 0.0; side = off - u * float(np.dot(off, u))
            sn = float(np.linalg.norm(side)); side = side * min(1.0, S["drag_side_cm"] / sn) if sn > 0 else side   # at the start
                                                     # the body can lie well off the line: don't chase that far
            far = far0 - side
            if b[1] < to[1] - S["drag_fell_cm"]: why = "the body dropped"; break
            if bd < S["drag_in_cm"]: why = "the body is over the hole (%.0f cm from its centre)" % bd; break
            if self.pos()[1] < y47 - 60: why = "47 is dropping (y %.0f)" % self.pos()[1]; break
            if not self.dragging(): why = "the body slipped out of his hands"; break
            if self.dist(far) < 30: why = "47 is across"; break
            p = self.pos(); e = self.err(2 * p - far)
            if abs(e) > S["drag_steer_deg"]:
                sign = getattr(self, "turn_sign", -1); px = sign * e * self.kturn() * (1.0 if abs(e) > 40 else S["steer_gain"])
                self.look(max(-S["aim_max_px"], min(S["aim_max_px"], px)))
                if abs(e) > 40: mark = (self.t(), self.dist(far)); continue    # turning is not being stuck
            self.g.hold("back", S["hold_near"])
            if self.t() - mark[0] >= 1.5:
                if mark[1] - self.dist(far) < 10: why = "stuck (no way on)"; break
                mark = (self.t(), self.dist(far))
        b = self.cpos(who)
        self.log("   drag %s: backed on to %s (y %.0f), %.0f cm from the hole centre, body %s %.0f cm from it - %s" % (
            who, np.round(self.pos()), self.pos()[1], self.dist(to), np.round(b), float(np.linalg.norm((b - to)[[0, 2]])), why))

    def _drag_turn(self, target, tol, secs):
        """While dragging: turn to face `target` with the mouse (own learned gain), up to secs."""
        t_end = self.t() + secs; sign = getattr(self, "turn_sign", -1)
        while self.t() < t_end:
            e = self.err(target)
            if abs(e) < tol: return True
            px = sign * e * self.kturn(); y0 = self.g.hero_yaw()
            self.look(max(-S["aim_max_px"], min(S["aim_max_px"], px)))
            self.learn_turn(px, (self.g.hero_yaw() - y0 + 180) % 360 - 180)
        return False

    def hide_shot(self, name):
        """C47_HIDE_SHOTS (a folder): a picture of the hide (hide_<name>.png; one lockstep step ~87 ms longer - not for
        motion). Not C47_WALK_SHOTS: that one also shoots the loadout screen, and the hitch there moved the whole run
        (gtrace12/13, 12-23: the kill 2 m sooner in his walk, then a miss)."""
        d = os.environ.get("C47_HIDE_SHOTS")
        if not d: return
        try:
            os.makedirs(d, exist_ok=True); self.g.shot(os.path.join(d, "hide_%s.png" % name))
        except Exception as e: self.log("   hide shot %s: %s" % (name, e))

    def _drag_walk(self, who, to, goal, over, end, via=(), fast=False, stop=None):
        """fast: S held down while steering (backing); stop: checked every step, True ends the walk early (True)."""
        try: return self._drag_walk1(who, to, goal, over, end, via, fast, stop)
        finally: self.backing(False)

    def _drag_walk1(self, who, to, goal, over, end, via, fast, stop):
        if via and np.allclose(np.asarray(via[-1], float)[[0, 2]], np.asarray(goal, float)[[0, 2]]):
            route = [np.asarray(v, float) for v in via]           # the whole path given (hide): no map leg after it
        else:
            route = [np.asarray(v, float) for v in via] + ((self.route(goal)[0] or []) if not via else
                (list(self.grid.route(np.asarray(via[-1], float), goal) or []) if self.grid is not None else [])) or [goal]
        if via and not np.allclose(np.asarray(route[-1])[[0, 2]], goal[[0, 2]]): route.append(goal)
        self.note("dragging %s's body %s (walking backwards)" % (who, "to the hole" if over else "away"))
        stucks = 0; i = 0
        while i < len(route):
            q = route[i]; last = i == len(route) - 1
            tol = (S["drag_over_tol"] if over else S["drag_tol"]) if last else S["door_tol"]
            if last and over: q = goal
            self.cap["target"] = q
            mark = (self.t(), self.dist(q)); seen_at = None
            while self.dist(q) > tol:
                if stop is not None and stop(): return True
                if self.t() > end: raise Fail("dragging %s: could not reach %s in time" % (who, np.round(to)))
                if not self.dragging(): raise Fail("dragging %s: the body slipped out of 47's hands" % who)
                wit = self.drag_witnesses(who)
                if wit:
                    if seen_at is None: seen_at = self.t(); self.log("   drag: %s could see - standing still" % ", ".join("%s (%.0f m)" % x for x in wit))
                    if self.t() - seen_at < S["drag_wait_secs"]:
                        self.note("standing still with the body: %s could see" % ", ".join("%s (%.0f m)" % x for x in wit))
                        self.backing(False); self.g.advance(0.3); mark = (self.t(), self.dist(q)); continue
                    if self.t() - seen_at < S["drag_wait_secs"] + 0.4: self.log("   drag: still seen after %.0f s - carrying on" % S["drag_wait_secs"])
                else: seen_at = None
                p = self.pos(); away = 2 * p - q                      # 47 faces away from where he backs to
                e = self.err(away)
                if abs(e) > S["drag_steer_deg"]:
                    sign = getattr(self, "turn_sign", -1); px = sign * e * self.kturn() * (1.0 if abs(e) > 40 else S["steer_gain"])
                    y0 = self.g.hero_yaw(); self.look(max(-S["aim_max_px"], min(S["aim_max_px"], px)))
                    self.learn_turn(px, (self.g.hero_yaw() - y0 + 180) % 360 - 180)
                    if abs(e) > 40:                                  # a big turn: turn first, then back up; the
                        mark = (self.t(), self.dist(q)); self.backing(False); continue    # turn's time is not a stuck drag
                if fast:
                    self.backing(True); self.tick(max(1, int(round(S["hold_near"] / self.g_dt()))))
                else: self.g.hold("back", S["hold_far"] if self.dist(q) > 150 else S["hold_near"])
                if self.t() - mark[0] >= S["drag_stuck_secs"]:
                    gain = mark[1] - self.dist(q)
                    if gain < S["drag_stuck_cm"]:
                        stucks += 1
                        self.log("   drag: stuck at %s (%.0f cm in %.1f s, %.0f cm to go, heading err %.0f deg) - %s" % (
                            np.round(self.pos()), gain, self.t() - mark[0], self.dist(q), e, "side-step" if stucks % 2 else "re-plan"))
                        if stucks > S["drag_stucks"]: raise Fail("dragging %s: stuck %d times" % (who, stucks))
                        if stucks % 2:
                            self.backing(False); self.g.hold("left" if stucks % 4 == 1 else "right", 0.5); self.g.hold("back", 0.3)
                        elif self.grid is not None:
                            bk = self.pos() + (self.pos() - away) / max(1.0, float(np.linalg.norm((self.pos() - away)[[0, 2]]))) * 60.0
                            self.grid.learn_blocked(self.pos(), bk)
                            route = self.route(goal)[0] or [goal]; i = 0
                            self.log("   drag: re-planned, %d points" % len(route)); break
                    mark = (self.t(), self.dist(q))
            else:
                i += 1
        return False

    def drop(self, item):
        """The item in hand, then the drop key (G)."""
        self.select(item); self.g.press("drop"); self.g.advance(1.0)
        if self.has(item): raise Fail("%s still in the inventory after the drop key" % item)

    def pick_up(self, item, at=None):
        """The action key with the item under the crosshair (the game's pick-up hint): at a floor point, step back
        so it lies in front, sweep the crosshair down over it (sweep)."""
        if self.has(item): return True
        if at is None:
            for k in range(4):
                self.g.press("action"); self.g.advance(1.0)
                if self.has(item): return True
                self.look(0, 60 if k % 2 == 0 else -60)
            raise Fail("could not pick up %s" % item)
        at = np.asarray(at, float); self.go(at, tol=90.0); self.step_back_from(at)
        def press(dy, yaw):
            self.g.press("action"); self.g.advance(1.0); return None
        if self.sweep(at, press, lambda: self.has(item), "picking up %s" % item): return True
        raise Fail("could not pick up %s" % item)

    # ------------------------------------------------------------------ the ini language
    def sub(self, s): return re.sub(r"\$(\w+)", lambda m: self.vars.get(m.group(1), m.group(0)), s)

    def cond(self, text):
        """Evaluate one condition (module docstring)."""
        t = self.sub(text).split(); neg = t[0].startswith("!"); k = t[0].lstrip("!"); a = t[1:]
        if k == "scene":
            v = self.scene_int(a[0]); n = int(a[2])
            r = {"==": v == n, "!=": v != n, ">=": v >= n, "<=": v <= n, ">": v > n, "<": v < n}[a[1]]
        elif k == "obj": o = self.objectives(); r = bool(o.get(a[0]) or o.get(a[0].replace("_", " ")))
        elif k == "has": r = self.has(a[0])
        elif k == "dead": r = self.dead(a[0])
        elif k == "gone": cs = self.chars(); r = a[0] not in cs and a[0].replace("_", " ") not in cs
        elif k == "state": r = a[1] in self.state(a[0])
        elif k == "dress": r = self.dress() == a[0]
        elif k == "near": r = self.dist(self.where(a[0])) < float(a[1])
        elif k == "hand":
            try: r = self.item_bar() == a[0]
            except Exception: r = False
        else: raise Fail("unknown condition %r" % text)
        return r != neg

    def op(self, line):
        t = self.sub(line).split(); k, a = t[0], t[1:]
        num = lambda i, d: float(a[i]) if len(a) > i else d
        if k == "go":                                    # go OBJ [TOL] [run]
            fast = "run" in a; a = [x for x in a if x != "run"]
            p = self.where(a[0]); self.go(p, tol=num(1, 70.0), run=fast)
        elif k == "face": self.face(self.where(a[0]), tol=6)
        elif k == "look": self.look(0, float(a[0]))
        elif k == "approach": self.approach(a[0], dist=num(1, None))
        elif k == "follow":
            c = " ".join(a[1:]); self.follow(a[0], lambda: self.cond(c), what=c)
        elif k == "talk": self.talk(a[0], secs=num(1, 60.0))
        elif k == "action":
            for _ in range(int(num(0, 1))): self.g.press("action"); self.g.advance(1.0)
        elif k == "select": self.select(a[0])
        elif k == "use":
            self.select(a[0])
            if len(a) > 1: self.go(self.where(a[1]), tol=80.0); self.face(self.where(a[1]), tol=6)
            self.g.press("action"); self.g.advance(1.0)
        elif k == "pick_up": self.pick_up(a[0], at=self.where(a[1]) if len(a) > 1 else None)
        elif k == "hide":                                    # hide WHO X0,X1,Z0,Z1 GUN [nudge X,Y,Z] route X,Y,Z ...
            r = a.index("route"); nudge = self.where(a[a.index("nudge") + 1]) if "nudge" in a[:r] else None
            self.hide(a[0], [float(v) for v in a[1].split(",")], a[2], [self.where(x) for x in a[r + 1:]], nudge=nudge,
                      strip="strip" in a[:r],                # [strip]: take his clothes while he hangs over the hole
                      item=a[a.index("item") + 1] if "item" in a[:r] else None)   # [item ITEM]: pick it up off him first
        elif k == "drag":                                    # drag WHO TO [over] [via X,Y,Z ...]
            spot = None                                      # drag WHO TO [over] [from X,Y,Z] [via X,Y,Z ...]
            if "from" in a: spot = self.where(a[a.index("from") + 1]); a = a[:a.index("from")] + a[a.index("from") + 2:]
            via = [self.where(x) for x in a[a.index("via") + 1:]] if "via" in a else []
            self.drag(a[0], self.where(a[1]), over="over" in a[2:], via=via, spot=spot)
        elif k == "drop": self.drop(a[0])
        elif k == "strangle":
            close = "close" in a[1:]; rest = [x for x in a[1:] if x != "close"]
            self.strangle(a[0], *rest[:1], close=close)
        elif k == "take_clothes": self.take_clothes(a[0])
        elif k == "shoot": self.shoot(a[0], weapon=a[1] if len(a) > 1 else None, dist=num(2, None))
        elif k == "wait":
            secs = 60.0
            if len(a) > {"scene": 4, "near": 3, "state": 3}.get(a[0].lstrip("!"), 2):   # a trailing number = seconds
                secs = float(a[-1]); a = a[:-1]
            c = " ".join(a); self.wait(lambda: self.cond(c), secs, c)
        elif k == "run": self.run(float(a[0]))
        elif k == "mark":                                   # $VAR = where CHAR (or OBJ) is now, "x,y,z"
            q = self.where(a[1]); self.vars[a[0]] = "%.0f,%.0f,%.0f" % (q[0], q[1], q[2])
            self.log("   mark %s = %s" % (a[0], self.vars[a[0]]))
        elif k == "bind":
            v = str(self.scene_int(a[1])); m = dict(x.split("=", 1) for x in a[2:])
            if v not in m: raise Fail("bind %s: scene int %s = %s has no entry" % (a[0], a[1], v))
            self.vars[a[0]] = m[v]
        elif k == "nearest":
            live = ["@%x" % t for t in self.all_chars(a[1].split("|"))]
            live = [c for c in live if not self.dead(c)]
            if not live: raise Fail("nearest %s: none alive" % a[1])
            self.vars[a[0]] = min(live, key=lambda c: self.dist(self.cpos(c)))
        elif k == "holster": self.holster()
        elif k == "frisk": self.frisk(a[0], self.where(a[1]), secs=num(2, 45.0))
        else: raise Fail("unknown op %r" % line)


# ---------------------------------------------------------------------- level data
class Level:
    def __init__(self, name):
        self.path = os.path.join(WALKS, "%s.ini" % name)
        cp = configparser.ConfigParser(interpolation=None); cp.optionxform = str
        if not cp.read(self.path): raise SystemExit("no walk data %s" % self.path)
        L = cp["level"]; self.name = L["name"]; self.zip = os.path.join(GAME_CLEAN, L["zip"])
        self.needs = L.get("needs", "").split()
        self.steps = []; self.do = {}; self.chk = {}
        for sec in cp.sections():
            if not sec.startswith("step "): continue
            s = sec[5:].strip(); self.steps.append(s)
            self.do[s] = [l.strip() for l in cp[sec].get("do", "").splitlines() if l.strip() and not l.strip().startswith("#")]
            self.chk[s] = [l.strip() for l in cp[sec].get("check", "").splitlines() if l.strip() and not l.strip().startswith("#")]
        self.out = os.path.join(OUTS, "walk_%s" % self.name.lower())

    def checks_for(self, step):
        """[(label, condition)] that must hold once `step` is done."""
        i = self.steps.index(step); out = []
        for s in self.steps[:i + 1]:
            for c in self.chk[s]:
                m = re.match(r"(.*?)\s+until\s+(\w+)\s*$", c)
                cond, until = (m.group(1), m.group(2)) if m else (c, None)
                if until and until in self.steps and self.steps.index(until) <= i: continue
                out.append(("%s: %s" % (s, cond), cond))
        return out


def checks(w, lv, step):
    out = {}
    for label, c in lv.checks_for(step):
        try: out[label] = w.cond(c)
        except Exception as e: out[label] = False; w.log("   check %s: %s" % (label, e))
    return out


def play(w, lv, step):
    t0 = w.t(); w.log("== %s (game %.0f s)" % (step, t0))
    w.cap["step"] = step
    for line in lv.do[step]:
        w.log("   > %s" % line); w.cap["op"] = line; w.cap["note"] = ""; w.cap["target"] = None; w.op(line)
    w.log("   %s done in %.0f s game time" % (step, w.t() - t0))


# ---------------------------------------------------------------------- game start / saves
def loadout(level):
    """walks/loadout.ini: [Equipment] checkbox_x / laptop_pages defaults, [<level>] buy = Equipment-page row y of each
    item to tick (640x480 menu coordinates), optional laptop_pages. No buy rows: the laptop is skipped (default kit)."""
    cp = configparser.ConfigParser(); cp.read(os.path.join(WALKS, "loadout.ini"))
    d = dict(cp["Equipment"]) if cp.has_section("Equipment") else {}
    if cp.has_section(level): d.update(cp[level])
    return {"checkbox_x": float(d.get("checkbox_x", 150)), "laptop_pages": float(d.get("laptop_pages", 4)),
            "buy": [float(y) for y in d.get("buy", "").split()],
            "clicks": [tuple(float(v) for v in c.split(",")) for c in d.get("clicks", "").split()]}


def start_game(level, plugins=True, asi=None, **kw):
    """Real menu route into `level` (LEVEL_ROWS row), Easy (unlimited saves), c47menu (`asi`, default ASI) loaded."""
    import test_saves_all_levels as A
    asi = asi or ASI
    plugs = [asi] + ([TURN_ASI] if os.path.exists(TURN_ASI) else []) if plugins else []
    g = headless.Game(None, lock=True, timeout=600, own_profile=True, plugins=plugs, **kw)
    call = (lambda name, *a: g.plugin_call(asi, name, a)) if plugins else (lambda *a: 0)
    lo = loadout(level)
    if lo["buy"]:                                       # briefing laptop -> Equipment page: tick each item, Enter
        g.capture_log(); g.menu_start_level(level, laptop_pages=int(lo["laptop_pages"]))
        for y in lo["buy"]:
            # tick it and LOOK that it is ticked (a click got lost now and then: C1_3 2026-12-21, 47 without his wire):
            # a ticked box reads ~130 grey around its centre, an empty one ~30 (Equipment page, 640x480 frame)
            for k in range(4):
                im = g.shot(None, blank_ok=True).convert("L").resize((640, 480))
                box = np.asarray(im, dtype=float)[int(y) - 4:int(y) + 5, int(lo["checkbox_x"]) - 5:int(lo["checkbox_x"]) + 6].mean()
                if box > 90: break
                g.menu_click(lo["checkbox_x"], y); g.advance(1.0)
            else: print("walklib: the Equipment box at y %d did not tick" % y)
        for x, y in lo["clicks"]:                       # e.g. the ammo FILL button (C1_3: no rounds without it)
            g.menu_click(x, y); g.advance(1.0)
        if lo["clicks"] and os.environ.get("C47_WALK_SHOTS"):
            os.makedirs(os.environ["C47_WALK_SHOTS"], exist_ok=True)
            g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "equipment_%s.png" % level), blank_ok=True)
        g.press("enter"); g.advance(10)
    else:
        A.to_level(g, g.LEVEL_ROWS.index(level), A.has_laptop(level))
    if plugins: call("c47menu_sv_set_difficulty", 0)
    g.advance(3.0)
    return g, call


def quicksave_files():
    import test_saves as ts
    return ts.quick_saves("*")


def save(w, call):
    """F5 -> the quicksave slot. Returns the files written."""
    before = {f: os.path.getmtime(f) for f in quicksave_files()}
    w.g.press("f5"); w.g.advance(1.5)
    new = [f for f in quicksave_files() if before.get(f) != os.path.getmtime(f)]
    if not new: raise Fail("F5 wrote no quicksave")
    return new


def load(w, call):
    """F9 -> the restart and the plugin's load (test_saves_c1_4.wait_load), then 47's object again."""
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    w.g.take_log(); w.g.press("f9")
    lvn = getattr(getattr(w, "lv", None), "name", None)
    if lvn:    # the all-levels wait: it knows THIS level's briefing (test_saves_c1_4's looks for C1_4_Laptop only, so a
        import test_saves_all_levels as A          # C1_3 load never counted as done: 240 s on C1_3_pre, 12-22)
        ok = A.wait_load(w.g, call, loads0, lvn, A.has_laptop(lvn), [0])
    else:
        import test_saves_c1_4 as T
        ok = T.wait_load(w.g, call, loads0, "walk")
    if not ok: raise Fail("F9: the load did not finish")
    w.g.advance(2.0); w.g._hero = 0; w.off = None


def restore(w, call, out, step):
    """Put the checkpoint <out>/<step>.* back as the quicksave and F9 into it."""
    if not glob.glob(os.path.join(out, step + ".*")): raise Fail("no checkpoint %s in %s (run with --keep-saves)" % (step, out))
    try: save(w, call)                                     # makes the quicksave files exist at their paths
    except Fail:                                           # refused (47 falling / down the sewer): fine if they exist
        if not all(os.path.exists(f) for f in quicksave_files()): raise
    for f in quicksave_files():
        src = os.path.join(out, step + os.path.splitext(f)[1])
        if os.path.exists(src): shutil.copy2(src, f)
    load(w, call)


def probe(w):
    """Calibration facts for walk.ini [Steer]."""
    g = w.g; p = w.pos()
    print("47 at", np.round(p), "room", w.nav.room_of(p), "outfit", w.dress())
    print("inventory:", w.inventory()); print("objectives:", w.objectives())
    print("characters:", sorted(w.chars()))
    y0 = g.hero_yaw(); w.look(400); dy = (g.hero_yaw() - y0 + 180) % 360 - 180
    print("turn +400 px: yaw %+.1f deg -> %.2f px/deg (turn_px_per_deg = %.1f)" % (dy, 400 / dy if dy else 0, S["turn_px_per_deg"]))
    w.measure_off = True; w.off = None; w.heading(); print("walk heading offset %.1f deg (walk_heading_offset = %.1f)" % (w.off, S["walk_heading_offset"]))


def plan(lv):
    """Offline: every go / pick_up / use target of the walk, in order, with its room path from the previous one."""
    nv = levelnav.load(lv.zip); prev = None
    for s in lv.steps:
        for line in lv.do[s]:
            t = line.split()
            tgt = t[2] if t[0] in ("pick_up", "use") and len(t) > 2 else t[1] if t[0] in ("go", "face") and len(t) > 1 else None
            if not tgt or "$" in tgt: continue
            p = nv.objects.get(tgt)
            if p is None: print("%-10s %-40s MISSING OBJECT" % (s, line)); continue
            r = nv.room_of(p)
            if prev is not None:
                rooms, _ = nv.room_path(nv.room_of(prev), r) if nv.room_of(prev) and r else (None, None)
                print("%-10s %-40s %s" % (s, line, " > ".join(rooms) if rooms else "NO PATH (%s -> %s)" % (nv.room_of(prev), r)))
            else: print("%-10s %-40s in %s" % (s, line, r))
            prev = p


def main_level(name, argv=None):
    """walk.py / walk_<level>.py: [--until STEP] [--from STEP] [--keep-saves] [--plan] [--probe] [--shots]"""
    a = sys.argv if argv is None else argv
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    lv = Level(name)
    if "--plan" in a: plan(lv); return
    until = opt("--until"); frm = opt("--from"); keep = "--keep-saves" in a
    os.makedirs(lv.out, exist_ok=True)
    g, call = start_game(lv.name)
    w = Walk(g, call, lv.zip)
    try:
        if "--probe" in a: probe(w); return
        missing = [i for i in lv.needs if not w.has(i)]
        if missing: raise Fail("start loadout lacks %s" % missing)
        if frm: restore(w, call, lv.out, frm)
        steps = lv.steps[lv.steps.index(frm) + 1 if frm else 0:]
        last = frm or lv.steps[0]
        for s in steps:
            play(w, lv, s); last = s
            if "--shots" in a: g.shot(os.path.join(lv.out, "%s.png" % s))
            if keep:
                for f in save(w, call): shutil.copy2(f, os.path.join(lv.out, s + os.path.splitext(f)[1]))
            if s == until: break
        c = checks(w, lv, last)
        for k, v in c.items(): print("   %-60s %s" % (k, "ok" if v else "NO"))
        print("walk %s: reached %s, %d/%d state checks" % (lv.name, last, sum(c.values()), len(c)))
    except Fail as e:
        print("walk %s: FAILED: %s" % (lv.name, e))
        try: g.shot(os.path.join(lv.out, "failed.png"))
        except Exception: pass
        sys.exit(1)
    finally:
        g.close()
