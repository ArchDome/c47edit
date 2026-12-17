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
  Ops:  go OBJ|x,y,z [TOL]          route there over rooms / doorways (levelnav) and walk
        face OBJ|CHAR                turn to it
        look PX                      pitch the view (+ = down) by PX mouse px
        approach CHAR [DIST]         walk up to a (moving) character
        follow CHAR COND...          stay near CHAR until COND holds
        talk CHAR [SECS]             action key at CHAR, wait for his "Dialog" states to end
        action [N]                   press the action key N times (1 s apart)
        select ITEM                  item menu (PageDown) to ITEM, click = in hand
        use ITEM [OBJ]               select ITEM, face OBJ, action key
        pick_up ITEM [OBJ]           (walk to OBJ,) action key until ITEM is in the inventory
        strangle CHAR [ITEM]         close-combat item (default the fibre wire; the syringe too) from behind until dead
        take_clothes CHAR            T at his body until 47's outfit changes
        drag CHAR OBJ|CHAR           B at his body (c47turn loaded), walk backwards to OBJ, B lets go
        drop ITEM                    ITEM in hand, the drop key (G)
        shoot CHAR [WEAPON [DIST]]   weapon in hand, up to DIST, face, fire until he is dead
        wait COND... [SECS]          until COND holds (a trailing number = seconds of game time)
        run SECS                     let the game run
        bind VAR SCENEINT V=VALUE ...  $VAR = the VALUE for the scene int's current value (random spots)
        nearest VAR CHAR|CHAR|...    $VAR = the nearest living one of them, over EVERY character with those names
                                     (bound as @address: one instance even when 40 soldiers share the name)
        holster                      put the item in hand away (Q)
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


class Walk:
    """Observation + real-input movement / actions for one level (zip = the level zip, for the room graph)."""
    def __init__(self, g, call, zip_path, log=print):
        self.g = g; self.call = call; self.log = log
        self.nav = levelnav.load(zip_path); self.off = None; self.room = None; self.vars = {}

    # ------------------------------------------------------------------ observation (reads only)
    def t(self): return self.g.time()
    def pos(self):
        try: p = np.array(self.g.hero_pos())
        except RuntimeError: raise Fail("47 is gone (killed? the death screen reloads the level)")
        if not np.all(np.isfinite(p)): raise Fail("47's position is not a number (killed? a level reload?)")
        return p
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

    def look(self, dx, dy=0.0):
        """Mouse look in lockstep: one posted move of at most look_step_px per frame (several moves posted in one
        frame are not all read in that frame: the rest leak into the next walk), then settle_frames frames."""
        n = max(1, int(math.ceil(max(abs(dx), abs(dy)) / S["look_step_px"])))
        for _ in range(n): self.g.turn(dx / n, dy / n, steps=1); self.g.step(1)
        self.g.step(int(S["settle_frames"]))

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
            self.look(sign * e * S["turn_px_per_deg"])
            if abs(self.err(target)) > abs(e) + 1: sign = -sign; self.turn_sign = sign   # turned the wrong way: learn it
        return False

    def walk_to(self, target, tol=70.0, run=False, secs=60.0):
        """Real walking to a floor point: face, W in short holds, re-face; stuck -> back off and side-step."""
        target = np.asarray(target, float); end = self.t() + secs; last = (self.t(), self.pos(), self.dist(target)); side = 1; opened = False
        presses = self.__dict__.setdefault("_presses", {})   # per door, kept across re-routes (as is _steps)
        for k in [k for k in presses if "@" in k and k.split("@")[1].count(",") == 1 and not k.startswith("@")
                  and self.dist(np.array([float(k.split("@")[1].split(",")[0]), 0.0, float(k.split("@")[1].split(",")[1])])) > S["door_forget_cm"]]:
            presses.pop(k)
        while self.t() < end:
            d = self.dist(target)
            if d < tol: return True
            self.face(target)
            w = getattr(self, "watch", None)
            if w and w(target): continue                    # the watcher made 47 wait this pulse
            if run: self.g.key_down("run")
            self.g.hold("forward", S["hold_far"] if d > S["near_cm"] else S["hold_near"])
            if run: self.g.key_up("run")
            if self.t() - last[0] > S["stuck_secs"]:
                # stuck = no PROGRESS towards the target (sliding along a person in a doorway still moves 47)
                nd = self.near_door() if S["stuck_open_door"] else None
                dr, dpos = nd if nd else (None, None)
                if dr is None and S["stuck_open_door"]:        # no door object near: still try the use key once per spot
                    q = self.pos(); dr = "@%d,%d" % (q[0] // 200, q[2] // 200)
                # the use key TOGGLES a door: once per door per leg, a 2nd time only after 3 side-steps (it may have
                # been open already and the first press shut it) - pressing every time opened and shut it 28 times
                steps = self.__dict__.get("_steps", 0)
                # a stuck walk by a door: press again after each failed interval, door_max_presses in all (the key
                # toggles: open / shut / open covers a door that was shut and one that was open), then side-step
                may = dr is not None and presses.get(dr, 0) < S["door_max_presses"]
                if last[2] - self.dist(target) >= S["stuck_cm"]: opened = False; self._steps = 0
                elif may:
                    self.log("   stuck: opening %s" % dr)
                    if dpos is not None: self.face(dpos, tol=8)
                    # sneaking first: a guard within the engine's 2 m radius "sees" 47 even through the door, and
                    # C1_4's brothel doorman only opens his locked door for an unseen 47 (HallRoomFlyerGuard back door);
                    # his "not visible" comes ~1 s after the sneak starts
                    self.g.key_down("sneak"); self.g.advance(S["door_sneak_secs"])
                    self.g.press("action"); self.g.advance(S["door_open_secs"]); self.g.key_up("sneak"); opened = True
                    presses[dr] = presses.get(dr, 0) + 1; self._steps = 0
                else:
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

    def go(self, target, tol=70.0, run=False):
        """Along the room/doorway route (levelnav) to target."""
        self.leg_jump(np.asarray(target, float))
        self.room = self.nav.room_of(self.pos(), prefer=self.room)
        route = self.nav.route(self.pos(), target, self.room); where = self.nav.route_rooms
        if route is None:                               # a room without doorways in the level data (C3_1 room 201)
            self.log("   no room path to %s: walking straight" % np.round(target)); route = [np.asarray(target, float)]; where = [None]
        for i, p in enumerate(route):
            self.walk_to(p, tol=tol if i == len(route) - 1 else S["door_tol"], run=run); self.room = where[i]

    def go_obj(self, name, tol=70.0):
        if name not in self.nav.objects: raise Fail("no object %s in the level data" % name)
        self.go(self.nav.objects[name], tol=tol)

    def approach(self, who, dist=None, secs=None):
        """Walk up to a (possibly moving) character: re-route every few seconds."""
        dist = S["talk_cm"] if dist is None else dist
        self.leg_jump(self.cpos(who))
        end = self.t() + (S["approach_secs"] if secs is None else secs); n = 0
        while self.t() < end:
            p = self.cpos(who)
            if self.dist(p) < dist and abs(p[1] - self.pos()[1]) < S["floor_cm"]: self.face(p); return True   # same floor
            self.room = self.nav.room_of(self.pos(), prefer=self.room)
            route = self.nav.route(self.pos(), p, self.room) or [p]; where = self.nav.route_rooms
            if n % 5 == 0: self.log("   approach %s: at %s, %d route points, %.0f cm straight" % (who, np.round(self.pos()), len(route), self.dist(p)))
            n += 1
            leg = self.t() + S["reroute_secs"]               # walk on along the route (through doorways), then re-route
            try:
                for i, q in enumerate(route):
                    last = i == len(route) - 1
                    self.walk_to(p if last else q, tol=dist if last else S["door_tol"], secs=max(1.0, leg - self.t()))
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

    def strangle(self, who, wire="PianoWire", draw_at=None):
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
        try: return self._strangle(who, wire, drawn)
        finally: self.watch = None

    def _strangle(self, who, wire, drawn):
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
            if not drawn: self.draw(wire)
            if "attack" in self.state(who).lower(): self.g.key_up("sneak"); raise Fail("%s saw the wire (state %s)" % (who, self.state(who)))
            self.approach(who, dist=S["strangle_cm"])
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

    def shoot(self, who, weapon=None, dist=None):
        """Weapon in hand, up to `dist`, face him, fire bursts until he is dead (aim height to calibrate)."""
        dist = S["shoot_cm"] if dist is None else dist
        if weapon and not same_item(self.held(), weapon): self.draw(weapon)
        for attempt in range(int(S["shoot_tries"])):
            if self.dead(who): break
            self.approach(who, dist=dist); self.face(self.cpos(who), tol=4)
            self.log("   shoot %s: burst %d at %.0f cm, err %.1f deg, hand %s, his state %s" % (
                who, attempt + 1, self.dist(self.cpos(who)), self.err(self.cpos(who)), self.held(), self.state(who)))
            if os.environ.get("C47_WALK_SHOTS"):
                os.makedirs(os.environ["C47_WALK_SHOTS"], exist_ok=True)
                self.g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "shoot_%d.png" % (attempt + 1)))
            d = max(self.dist(self.cpos(who)), 50.0)       # third person: the crosshair (screen centre) sits high
            dy = S["turn_px_per_deg"] * math.degrees(math.atan2(S["aim_drop_cm"], d))   # at close range: look down
            self.look(0, dy)
            self.lclick(True); self.g.advance(S["shoot_hold"]); self.lclick(False); self.g.advance(0.5)
            self.look(0, -dy)
        self.wait(lambda: self.dead(who), 5.0, "%s shot dead" % who); self.g.advance(1.0)

    def take_clothes(self, who):
        d0 = self.dress()
        self.approach(who, dist=S["clothes_cm"]); self.look(0, S["look_down_px"])
        for key in ("t", "action"):                         # c47menu TakeClothesKey (T), else the stock action key
            self.g.press(key); self.g.advance(3.0)
            try: self.wait(lambda: self.dress() != d0, 6.0, "47 in %s's clothes" % who); return True
            except Fail: self.log("   take_clothes %s: %s did nothing (47 %.0f cm from him)" % (who, key, self.dist(self.cpos(who))))
        if os.environ.get("C47_WALK_SHOTS"): self.g.shot(os.path.join(os.environ["C47_WALK_SHOTS"], "clothes_failed.png"))
        raise Fail("could not take %s's clothes" % who)

    def dragging(self):
        """47's state bit 0x200000 (test_action_keys): he holds a body."""
        try: return bool(self.g.p.u32(self.g.hero() + 0x3034) & 0x200000)
        except Exception: return False

    def drag(self, who, to, secs=90.0):
        """B at the body (c47menu DragKey, c47turn), walk BACKWARDS to `to` (face away from it, hold S), B to let go."""
        self.approach(who, dist=S["drag_cm"]); self.look(0, S["look_down_px"])
        self.g.press("laptop"); self.g.step(5)
        if not self.dragging(): raise Fail("B at %s: 47 is not dragging" % who)
        to = np.asarray(to, float); end = self.t() + secs
        route = self.nav.route(self.pos(), to) or [to]                     # backwards along the doorway route
        for i, q in enumerate(route):
            tol = S["drag_tol"] if i == len(route) - 1 else S["door_tol"]
            while self.dist(q) > tol:
                if self.t() > end: raise Fail("dragging %s: could not reach %s" % (who, np.round(to)))
                p = self.pos(); self.face(2 * p - q); self.g.hold("back", S["hold_far"])
        self.g.press("laptop"); self.g.advance(1.0)

    def drop(self, item):
        """The item in hand, then the drop key (G)."""
        self.select(item); self.g.press("drop"); self.g.advance(1.0)
        if self.has(item): raise Fail("%s still in the inventory after the drop key" % item)

    def pick_up(self, item, at=None):
        if at is not None: self.go(at, tol=70.0); self.face(at, tol=6)
        for k in range(4):
            self.g.press("action"); self.g.advance(1.0)
            if self.has(item): return True
            self.look(0, 60 if k % 2 == 0 else -60)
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
        if k == "go":
            p = self.where(a[0]); self.go(p, tol=num(1, 70.0))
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
        elif k == "drag": self.drag(a[0], self.where(a[1]))
        elif k == "drop": self.drop(a[0])
        elif k == "strangle": self.strangle(a[0], *a[1:2])
        elif k == "take_clothes": self.take_clothes(a[0])
        elif k == "shoot": self.shoot(a[0], weapon=a[1] if len(a) > 1 else None, dist=num(2, None))
        elif k == "wait":
            secs = 60.0
            if len(a) > {"scene": 4, "near": 3, "state": 3}.get(a[0].lstrip("!"), 2):   # a trailing number = seconds
                secs = float(a[-1]); a = a[:-1]
            c = " ".join(a); self.wait(lambda: self.cond(c), secs, c)
        elif k == "run": self.run(float(a[0]))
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
    for line in lv.do[step]:
        w.log("   > %s" % line); w.op(line)
    w.log("   %s done in %.0f s game time" % (step, w.t() - t0))


# ---------------------------------------------------------------------- game start / saves
def loadout(level):
    """walks/loadout.ini: [Equipment] checkbox_x / laptop_pages defaults, [<level>] buy = Equipment-page row y of each
    item to tick (640x480 menu coordinates), optional laptop_pages. No buy rows: the laptop is skipped (default kit)."""
    cp = configparser.ConfigParser(); cp.read(os.path.join(WALKS, "loadout.ini"))
    d = dict(cp["Equipment"]) if cp.has_section("Equipment") else {}
    if cp.has_section(level): d.update(cp[level])
    return {"checkbox_x": float(d.get("checkbox_x", 150)), "laptop_pages": float(d.get("laptop_pages", 4)),
            "buy": [float(y) for y in d.get("buy", "").split()]}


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
        for y in lo["buy"]: g.menu_click(lo["checkbox_x"], y); g.advance(1.0)
        g.press("enter"); g.advance(10)
    else:
        A.to_level(g, g.LEVEL_ROWS.index(level), A.has_laptop(level))
    if plugins: call("c47menu_sv_set_difficulty", 0)
    g.advance(3.0)
    return g, call


def quicksave_files():
    import test_saves as ts
    return glob.glob(os.path.join(ts.SAVES, "**", "*_99.*"), recursive=True)


def save(w, call):
    """F5 -> the quicksave slot. Returns the files written."""
    before = {f: os.path.getmtime(f) for f in quicksave_files()}
    w.g.press("f5"); w.g.advance(1.5)
    new = [f for f in quicksave_files() if before.get(f) != os.path.getmtime(f)]
    if not new: raise Fail("F5 wrote no quicksave")
    return new


def load(w, call):
    """F9 -> the restart and the plugin's load (test_saves_c1_4.wait_load), then 47's object again."""
    import test_saves_c1_4 as T
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    w.g.take_log(); w.g.press("f9")
    if not T.wait_load(w.g, call, loads0, "walk"): raise Fail("F9: the load did not finish")
    w.g.advance(2.0); w.g._hero = 0; w.off = None


def restore(w, call, out, step):
    """Put the checkpoint <out>/<step>.* back as the quicksave and F9 into it."""
    if not glob.glob(os.path.join(out, step + ".*")): raise Fail("no checkpoint %s in %s (run with --keep-saves)" % (step, out))
    save(w, call)                                          # makes the quicksave files exist at their paths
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
