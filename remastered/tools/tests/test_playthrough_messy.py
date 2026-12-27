"""Soak test: a messy average playthrough with saves (c47menu saves.rs / checkpoint.rs / ragdoll_pose.rs).

Owner (playtest 020 hold): "all the essential gameplay elements are still intact after each save". This test plays
C1_2, C1_4 and C5_1 the way an average player with lots of mistakes does, in a seeded-random order, and checks the game
after EVERY load (F9, a respawn after death, a re-entered mission + F9):
  - 47: spot (1 m), health (as saved; lower only while under fire), outfit, inventory, item in hand (from 4 s on, and
    never an item outside his inventory), every gun's spare ammo (SMG / rifle / shotgun / pistol reserves);
  - the dead: still dead, script asleep (*.SleepForEver), body within 1 m of where it lay, lying still (< 10 cm in
    4 s), not sunk / fallen through the floor (< 50 cm lower), a ragdoll again if it was one at the save;
  - the living (killed after the save): alive again; living characters within 2 m of their saved spot (>= 75 %);
  - sleepers (C5_1, syringe): the sedated count as saved;
  - no crash, no hang (the load finishes in 240 s and game time runs afterwards); the load time is logged.
Actions (weighted, seeded): walk, kills (pistol shot, fibre wire, knife hit; a real attempt first, then the engine's
own death path if the attempt missed - the timeline says which), get spotted (alert forced + stand at a guard), take
damage, die and respawn at the newest save (the death prompt's Enter), sedate (C5_1), drag a body away (and check it
is draggable), take a disguise (T), pick up and drop a gun, throw the item in hand (G), F5 (also mid-combat), F9
(also 2-3 in a row), Esc -> Exit to main menu -> the same mission again -> F9.

python tests/test_playthrough_messy.py [--seed N] [--levels C1_2,C1_4,C5_1] [--steps N] [--asi PATH] [--strict-hp] [--sound]
--sound: with Sound.dll (muted). Without it nobody hears anything: a run for the guard extras needs it.
Results: tools/test-results/soak/seed<N>/ (timeline.txt, timeline.json, summary.txt, failNN_*.png/.json and the
plugin's F12 snapshots of each failure). Muted, off-screen, posted window messages only (never the real mouse /
desktop). RUN_ALONE. run_all runs it as one job per level (RUN_ALL_SPLIT), each with a 480 s step budget
(--level-secs N; --long = every step, no budget, ~16 min for all 3 levels). Exit 0 = no failed check.
"""
import glob, json, math, os, random, shutil, struct, sys, time, traceback
REMOTE_TIMEOUT = 900   # laptop limit (remote.py): a level's 480 s step budget + start + the last F5 / F9; 270 s cut C1_2 at step 9
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "scratch")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc                 # chars, run, move, dress, inventory; F5 / F9 keys
import test_saves as ts                      # SAVES, F6 key
import test_saves_all_levels as al           # to_level, wait_load, dead, ROW
import test_saves_ragdoll as rgt             # ragdoll_kill, particles
import test_saves_drag as DR                 # drag (hero vfunc 0x934), wpos
import test_syringe as TS                    # place_live
import saves_state as SS                     # snap
from test_saves_alert import state
from test_death_wait import kill as kill_47

RUN_ALONE = True
# mutate.py (C47_SOAK_LEVELS=C5_1 python tests/mutate.py playthrough_messy): SV_SKIP_LOADS 1 = every load leaves the
# living where the fresh level has them (saves.rs SV_SKIP bit 1) -> red at "living where saved"; DRAG_SETTLE 0 = the
# dragged body judged right at the let-go, still swinging -> red at "dragged body rests on the floor"; HELD_VT another
# vtable = held() takes no wrapper for an item (reads "?") -> red at "item in hand reads" (act_holster_swap)
MUTATE = [("const", "SV_SKIP_LOADS", 1), ("const", "DRAG_SETTLE", 0.0), ("const", "HELD_VT", 0x0fec7900)]
HELD_VT = 0x0fec78fc                  # hitmandlc 'Item' wrapper vtable (image base 0x0fcc0000)
SV_SKIP_LOADS = 0
DRAG_SETTLE = 10.0                          # s after letting go of a dragged body before its 3 s "at rest" look (act_drag)
RUN_ALL_SPLIT = [["--levels", "C1_2"], ["--levels", "C1_4"], ["--levels", "C5_1"]]   # run_all: one job (and row) per level
os.environ.setdefault("C47_CRASHLOG", "1")      # close() prints where a dead game crashed (module + offset)
u32 = headless.u32
headless.Game.KEYS.setdefault("t", (0x54, 0x14)); headless.Game.KEYS.setdefault("g", (0x47, 0x22))
headless.Game.KEYS.setdefault("f12", (0x7B, 0x58))

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

SEED = int(arg("--seed", "47"))
LEVELS = arg("--levels", os.environ.get("C47_SOAK_LEVELS", "C1_2,C1_4,C5_1")).split(",")   # env: for mutate.py (no argv there)
STEPS = int(arg("--steps", "24"))
SRC_ASI = arg("--asi", tc.ASI)
STRICT_HP = "--strict-hp" in sys.argv
F12 = "--f12" in sys.argv                   # [Menu] PlaytestDebug=1: F12 snapshots per failure; ~3x slower game (screen read-back)
SOUND = "--sound" in sys.argv               # with Sound.dll: only then do guards hear 47 (steps, shots, noise_stance, alert_levels' heard shots)
LIGHT = "--light" in sys.argv               # snapshots by plain memory reads only (no remote calls: crash bisect)
LONG = "--long" in sys.argv                 # the full soak: every step, no time budget (3 levels ~16 min: past run_all's 900 s)
LEVEL_SECS = 0 if LONG else float(arg("--level-secs", "480"))   # no new step after this many s in a level (then the last F5 / F9)
ONLY = arg("--only", "")                    # e.g. --only F9,F9 chain: only these actions (NAMES)
OUT = os.path.join(TOOLS, "test-results", "soak", "seed%d" % SEED + ("" if len(LEVELS) > 1 else "_" + LEVELS[0]))
PLUG = os.path.join(TOOLS, "test-results", "soak_plugins")
ASI = os.path.join(PLUG, "c47menu.asi")
# tc.move (hero vfunc 0x5a0) takes 47's pivot, ~100 cm above his feet (+0x8e8: y 120 on C1_2's street, feet at 20).
# The body / gun spots here are floor level; +10 put 47 ~90 cm INTO the floor: he stood there until a load placed him
# at that saved spot, then fell out of the world (y -999883, health 0; soak bug C, and every respawn after it).
PIVOT = 100.0
HP_FLOOR = 100                             # the keep-alive floor (off while 47 is meant to die): below it 47 is topped up to
#   HP_TOP. Was 40: one burst took 47 from 40 to 0 between two 30 ms checks, the test wrote health back, F5 saved a
#   dying 47 and every load after it came back dead ~10 km under the map (seed 1, C1_2 steps 17-22: a TEST artifact).
HP_TOP = 150
PISTOLS = ("Hardballer", "Beretta", "Silverballer", "Desert", "Glock", "Colt", "Gun", "Revolver", "Derringer", "Magnum", "BallerSD")
NOT_GUNS = ("Stungun", "PianoWire", "Binoculars", "PoisonInjection", "AntiDope", "Key", "LAMP", "Group", "ChildrensBook",
            "RubberDuck", "Teddybear", "Knife", "Coin", "Camera", "Bomb", "Mine", "Syringe", "Letter", "Card", "Poison")

# ---------------------------------------------------------------- the run's record
class Run:
    def __init__(self):
        self.t0 = time.time(); self.timeline = []; self.fails = []; self.loads = []; self.methods = {}
        self.level = "-"; self.step = 0
    def log(self, action, detail="", ok=None):
        e = {"t": round(time.time() - self.t0, 1), "level": self.level, "step": self.step, "action": action, "detail": detail}
        if ok is not None: e["ok"] = ok
        self.timeline.append(e)
        line = "%7.1f %-5s #%-3d %-18s %s%s" % (e["t"], self.level, self.step, action, "" if ok is None else ("ok   " if ok else "FAIL "), detail)
        print(line, flush=True)
        try:                                  # as it goes: a run that is killed (run_all's timeout) still shows where it was
            with open(os.path.join(OUT, "timeline.txt"), "a", encoding="utf-8") as f: f.write(line + "\n")
        except OSError: pass
R = Run()

# ---------------------------------------------------------------- small game helpers
class Ctx:
    """One game process and what the test remembers about it."""
    def __init__(self, g):
        self.g = g; self.saved = None; self.floor = [HP_FLOOR]; self.hangs = 0; self.used_names = set(); self.level = None
    def call(self, name, *a):
        try: return self.g.plugin_call(ASI, name, a) or 0
        except KeyError: return None

def keep_alive(c):
    """Daemon: a living 47 never drops below c.floor[0] (0 = off). Plain memory reads / writes only."""
    import threading
    stop = threading.Event(); g = c.g
    # 2026-12-09 (soak crashes D: system.dll's heap free, during F9 / after Exit to menu): this thread kept writing to
    # the OLD 47 (g._hero is only cleared after a load) - once the level is torn down that is freed heap, and a
    # 1..99 there became 150: heap corruption, the game died in a later free. Now: off during loads / menus (floor 0)
    # and only while the address still holds a player object.
    vt = [0]
    def loop():
        while not stop.is_set():
            try:
                h = getattr(g, "_hero", 0); fl = c.floor[0]
                if h and fl and not vt[0]: vt[0] = g.p.modules()["hitmandlc.dlc"] + g.HERO_VTABLE
                if h and fl and g.p.u32(h) == vt[0]:
                    v = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
                    if 0 < v < fl: g.p.write(h + 0x3024, struct.pack("<i", max(fl, HP_TOP)))
            except Exception: pass
            stop.wait(0.03)
    threading.Thread(target=loop, daemon=True).start()
    return stop.set

def hp(g):
    try: return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
    except Exception: return None

def held(g):
    """(model name of the item in 47's hand or "", that wrapper) - test_saves_dead's reading."""
    h = g.hero(); w = g.p.u32(h + 0x4c) if h else 0
    if not w: return "", 0
    m = tc.item_model(g, w)                      # not the first child: "PullWeapon" stands there while the gun is drawn
    vt = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000 + HELD_VT                 # an 'Item' wrapper
    if m and g.p.u32(w) == vt: return g.p.cstr(g.p.u32(m + 0x34), 48), w
    # not an item in hero +0x4c: checkpoint.rs held_wrapper's rule (an item only if it is one). In C5_1 the slot holds
    # the level start's "OutLine" object (no model) and the item in hand is a child of its parent (the "Hero" group) -
    # read as '?' before, 2026-12-20 runs 1-3. "PullWeapon", read here now and then until 12-25 ("phantom item"), was
    # the gun itself while the load drew it: the state group is the first child then (tasks/notes/draw-tests.md).
    try:
        c = g.p.u32(g.p.u32(w + 0x44) + 0x70)
        for _ in range(16):
            if not c: break
            if c != w and g.p.u32(c) == vt and g.p.u32(c + 0x70):
                return g.p.cstr(g.p.u32(tc.item_model(g, c) + 0x34), 48), c
            c = g.p.u32(c + 0x48)
    except OSError: pass
    return "?", w

def use_item(g, w):
    """hero vfunc 0x5c8(wrapper ref) on the game thread: what the item menu's pick ends in."""
    h = g.hero(); ref = g.p.u32(w - 4); fn = g.p.u32(g.p.u32(h) + 0x5c8)
    code = (bytes([0x68]) + struct.pack("<I", ref) + bytes([0xb9]) + struct.pack("<I", h) + bytes([0xb8]) + struct.pack("<I", fn)
            + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00]))
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

# g.characters() reads each of the 256k object-table entries one by one (several seconds); tc.chars, saves_state.snap
# and this test call it many times per check. Cached per game: dropped after every load / level entry and every 60 s.
_characters = headless.Game.characters
_CH = {}
def cached_characters(self):
    e = _CH.get(id(self))
    if e and time.time() - e[0] < 60: return list(e[1])
    lst = _characters(self); _CH[id(self)] = (time.time(), lst); return list(lst)
headless.Game.characters = cached_characters
def new_world(g): _CH.pop(id(g), None); g._hero = 0

_inventory = tc.inventory
def safe_inventory(g):
    """test_checkpoint.inventory, skipping a wrapper with no model yet (seen right after giveall: [w+0x70] = 0)."""
    h = g.hero(); lst = g.remote.alloc(bytes(1024))
    g.remote.call(0x0fe7e8f0 + tc._rb(g), (), this=lst)
    g.remote.call(tc._vf(g, h, 0x268), (tc._msg(g, "MSG_GETINVENTORYLIST"), lst, 0), this=h)
    out = []
    for r in tc.list_refs(g, lst):
        w = g.obj(r)
        if not w: continue
        try:
            m = tc.item_model(g, w)
            if not m: continue
            nm = tc._name(g, m)
        except OSError: continue
        out.append((w, nm, g.remote.call(tc._vf(g, h, 0x7d8), (w,), this=h)))
    return out
tc.inventory = safe_inventory                 # saves_state.snap reads it through tc

def inv(g):
    try: return tc.inventory(g)
    except Exception: return []

def is_pool(nm): return nm.startswith("Ammo") or nm.endswith("Ammo")
def is_gun(nm): return not any(nm.startswith(x) for x in NOT_GUNS) and not nm.startswith("Ammo") and not nm.endswith("Ammo")

def take_item(g, pred):
    for w, nm, _ in inv(g):
        if pred(nm): use_item(g, w); tc.run(g, 1.0); return nm
    return None

def weapon_ref(g, types):
    """The ref of a carried item whose weapon type is in `types` (5 syringe, 6 knife) - test_syringe_sleep_saves."""
    for w, nm, _ in inv(g):
        for o in (w, g.p.u32(w + 0x70)):
            try: ty = g.p.u32(o + 0xd9)
            except OSError: continue
            if ty in types: return g.p.u32(o - 4), nm
    return 0, None

def activate(g):
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)

def centre(g):
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    return ((r.bottom // 2) << 16) | (r.right // 2)

def mouse(g, secs):
    """Left button held `secs` of game time at the window centre (posted)."""
    c = centre(g); activate(g)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); tc.run(g, secs); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.step(2)

def living(c):
    g = c.g; out = []
    for nm, t in tc.chars(g).items():
        if al.dead(g, t) is False and al.pos(g, t) is not None and not nm.startswith("Hero"): out.append((nm, t))
    return out

def bodies(c):
    g = c.g; return [(nm, t) for nm, t in tc.chars(g).items() if al.dead(g, t)]

def nearest(c, cands):
    hp_ = np.array(c.g.hero_pos())
    cands = [(float(np.linalg.norm(al.pos(c.g, t) - hp_)), nm, t) for nm, t in cands if al.pos(c.g, t) is not None]
    cands.sort(); return cands

def guard_victim(c, rng):
    """A living guard-ish character near 47 (random among the 4 nearest)."""
    # plain guards only: a random "living" pick could be the mission target or a civilian, and an engine kill of that
    # ends / restarts the mission (2026-12-15 C1_4 step 19, twice: scenes push c1_4 again, 47 gone from the table)
    GUARDS = ("BlueLotusMember", "RedDragonMember", "AsianBodyguard", "Police SWAT Team")
    cands = [(nm, t) for nm, t in living(c) if nm.startswith(GUARDS) and not any(k in nm for k in ("Negotiator", "Leader", "Car"))]
    near = nearest(c, cands)[:4]
    if not near: return None, None
    d, nm, t = rng.choice(near); R.log("note", "victim %s, %.0f cm away" % (nm, d)); return nm, t

def engine_kill(c, t):
    """The death a shot gives: BecomeRagDoll + the script asleep (test_saves_dead)."""
    g = c.g; rgt.ragdoll_kill(g, t, (0.0, 0.0, 0.0))
    try: DR.set_state(g, t, "Being.SleepForEver")
    except Exception: pass

# 2026-12-12 (A2's soak, 47 at y -999883 after a load): every save that dropped 47 through the floor on its loads was made
# right after a test teleport (face_place / move_47) with no step since - at C1_2's curb a teleport left him standing
# wedged against the curb at road height (y -30 under the pavement edge at 14), and a load placed him back into that
# wedge and he fell through the street (scratch/messy_wire_probe.py). A player can't get there: real wire / knife kills
# leave 47 on a floor he walks on (scratch/real_kill_sink_probe.py). So after a teleport 47 takes a short walk before
# the next F5 (act_save), as a player would have walked there.
PLACED = [False]

def move_47(g, pos, wait=0.8):
    """tc.move 47 to `pos` (pivot). False (and 47 put back) when he dropped far below it: no floor there. Soak bug C
    (2026-12-09, scratch/fall_probe2.py / fall_probe3.py): next to a C1_2 body (x 110, z -2470) 47 dropped from y 106 to
    -170, under the street; the drag's walk took him further under it, F5 saved that spot, and every load / respawn
    then put him where no floor is - out of the world (y -999883, dead). Not reachable in play."""
    before = tuple(float(v) for v in np.array(g.hero_pos()))
    tc.move(g, g.hero(), tuple(float(v) for v in pos)); tc.run(g, wait); PLACED[0] = True
    if float(g.hero_pos()[1]) < float(pos[1]) - 150.0:
        tc.move(g, g.hero(), before); tc.run(g, 0.5); return False
    return True

def face_place(g, target, dist, behind=False):
    """47 `dist` cm from the character, facing it (behind=True: behind its back, facing the way it faces).
    The spot is from the character's WORLD position (al.wpos, vfunc 0x190): its group +8 (al.pos) is relative to its
    parent group, ~30-50 cm low on C1_2's street - 47 was placed into the pavement, stayed there sunk, and a save of
    that spot dropped him through the street on every load (soak 2026-12-12, scratch/real_kill_sink_probe.py)."""
    try: p = np.array(al.wpos(g, target), dtype=float)
    except Exception: p = None
    if p is None or not np.all(np.isfinite(p)): p = al.pos(g, target)
    if behind:
        a = math.radians(g.obj_yaw(target)); d = np.array([math.cos(a), 0.0, math.sin(a)])
    else:
        d = p - np.array(g.hero_pos()); d[1] = 0.0; n = np.linalg.norm(d)
        d = d / n if n > 1 else np.array([1.0, 0.0, 0.0])
    spot = p - d * dist + np.array([0.0, 5.0, 0.0])
    TS.place_live(g, tuple(float(x) for x in spot), math.degrees(math.atan2(d[2], d[0]))); tc.run(g, 0.6); PLACED[0] = True

# ---------------------------------------------------------------- snapshot / compare
def light_snap(g):
    """saves_state.snap's shape from plain memory reads (no engine calls)."""
    import collections
    h = g.hero()
    s = {"hero": {"pos": SS._pos(g, h), "hp": hp(g), "dress": None, "hand": None, "inv": []}, "chars": {},
         "items": collections.Counter(), "hidden": collections.Counter()}
    for nm, t in tc.chars(g).items():
        if nm.startswith("Hero"): continue                # C1_4 has a second "Hero" object (not a character)
        s["chars"][nm] = {"dead": SS._dead(g, t), "pos": SS._pos(g, t), "state": None}
    s["walk"] = walk_snap(g)
    return s

def world_spots(g, tlos):
    """Each character's own WORLD position (TLO vfunc 0x190(&matrix, &pos), ret 8 - what saves.rs stores and places
    with) in ONE game-thread call (al.wpos costs a frame per character)."""
    if not tlos: return []
    P = lambda v: struct.pack("<I", v)
    buf = g.remote.alloc(bytes(64 + 16 * len(tlos)))
    code = b"\x60"                                                       # pushad
    for i, t in enumerate(tlos):
        code += b"\x68" + P(buf + 64 + 16 * i) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190)
    code += b"\x61\xc2\x04\x00"                                          # popad; ret 4
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    raw = g.p.read(buf + 64, 16 * len(tlos))
    return [np.array(struct.unpack_from("<3f", raw, 16 * i)) for i in range(len(tlos))]

def walk_snap(g):
    """EVERY character as (name, dead, world position) - the 'living where saved' check's reading (2026-12-21, C5_1
    step 24 "8 of 31 over 2 m"; tools/scratch/c51_living_probe.py against a no-load control):
    - tc.chars is a dict, ONE character per name, and C5_1 shares names: three "Madman - C112 - 1" (two Maddog
      patients and the basement CellGuy), two "Madman - C112 - 1#0", a scriptless "CIA_Agent_Madman" double at
      (0, 0, 0) beside the real agent. Which one the dict kept follows the object table's order, and that order can
      change with a load - the check then compared two different characters (CIA_Agent_Madman "2323 cm" = the real
      agent's distance from the double at the origin). Same-name characters are now paired one-to-one (compare).
    - the group position (+0x44 -> +8) lies in the group's PARENT frame and some C5_1 guards change frame as they
      walk: SP_North read 27 m away and back within seconds in the no-load control too. The world position (vfunc
      0x190) is what the load restores. LIGHT runs (memory reads only) keep the group position."""
    out = []
    ts_ = []
    for t in g.characters():
        if t == g.hero(): continue
        try: nm = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: continue
        if nm.startswith("Hero"): continue
        ts_.append((nm, t))
    world = None
    if not LIGHT:
        try: world = world_spots(g, [t for _, t in ts_])
        except Exception as e: R.log("note", "world positions not read: %r" % e)
    for i, (nm, t) in enumerate(ts_):
        p = world[i] if world is not None else SS._pos(g, t)
        if p is not None and not np.all(np.isfinite(p)): p = None
        out.append((nm, SS._dead(g, t), p))
    return out

def pair_walkers(a_walk, b_walk):
    """[(name, saved pos, loaded pos)] for the characters alive in both: same name, one-to-one, nearest first (a
    name shared by several characters - see walk_snap - must not pair two of them with one)."""
    from collections import defaultdict
    A, B = defaultdict(list), defaultdict(list)
    for nm, dead, p in a_walk:
        if not dead and p is not None: A[nm].append(p)
    for nm, dead, p in b_walk:
        if not dead: B[nm].append(p)
    out = []
    for nm, ps in A.items():
        qs = list(B.get(nm, []))
        pairs = sorted(((float(np.linalg.norm(q - p)) if q is not None else 1e9, i, j) for i, p in enumerate(ps) for j, q in enumerate(qs)))
        used_a, used_b = set(), set()
        for d, i, j in pairs:
            if i in used_a or j in used_b: continue
            used_a.add(i); used_b.add(j); out.append((nm, ps[i], qs[j]))
        for i, p in enumerate(ps):
            if i not in used_a and qs: out.append((nm, p, None))    # more saved than loaded: no position
    return out

def heavy_snap(g):
    """saves_state.snap without its unguarded reads (C5_1: Q.in_hand read [0 + 0x34] and the snapshot raised)."""
    import collections
    from world_items_probe import wrappers
    s = light_snap(g)
    try: s["hero"]["dress"] = tc.dress(g)
    except Exception: s["hero"]["dress"] = "?"
    s["hero"]["inv"] = sorted(n for _, n, _ in inv(g))
    for nm, t in tc.chars(g).items():
        if nm in s["chars"]: s["chars"][nm]["state"] = state(g, t)
    try:
        for o, holder, model, pname, pos, *_ in wrappers(g):
            if not model or pname in ("ROOT", ""): continue
            # a gun in a character's hand (or 47's) is that character's state, not a world item: C1_4 step 22 - a
            # guard alerted at the save held his Beretta, the same guard after the load had his holstered (no wrapper)
            # = the alert state (living / states checks), which the saves restore by state name. Kept as a note.
            if pname == "Hero" or pname in s["chars"]:
                s.setdefault("held_items", collections.Counter())[model] += 1
                continue
            s["items"][model] += 1
            hid = False
            try:
                if g.p.u32(o + 0x3c) & 0x400: s["hidden"][model] += 1; hid = True
            except OSError: pass
            s.setdefault("wraps", {}).setdefault(model, []).append((hex(o), pname, hex(holder), pos, "hidden" if hid else ""))
    except Exception as e: R.log("note", "world items not read: %r" % e)
    return s

def snap(c):
    g = c.g; g._hero = 0
    if LIGHT:
        s = light_snap(g); s["hand"] = ""; s["reserve"] = {}; s["sedated"] = None
        s["bodies"] = {nm: {"w": DR.wpos(g, t), "rag": False, "state": "SleepForEver"} for nm, t in bodies(c)}
        return s
    s = heavy_snap(g)
    s["hand"] = held(g)[0]
    iv = inv(g)
    s["reserve"] = {nm: a for w, nm, a in iv if is_gun(nm)}
    s["pools"] = sorted((nm, a) for w, nm, a in iv if is_pool(nm))
    s["hero"]["inv"] = sorted(n for n in s["hero"]["inv"] if not is_pool(n))
    s["bodies"] = {}
    for nm, t in bodies(c):
        try: P = rgt.particles(g, t)
        except Exception: P = None
        s["bodies"][nm] = {"w": DR.wpos(g, t), "rag": P is not None, "state": state(g, t)}
    sy = c.call("c47menu_syringe")
    s["sedated"] = None if sy is None else (sy >> 8) & 0xff
    return s

def compare(c, a_list, after, under_fire):
    """Failures of the hero / world compare (a_list: the snapshots around the F5; a check passes if one matches)."""
    out = []
    def any_ok(fn): return any(fn(a) for a in a_list)
    a = a_list[0]; hb = after["hero"]
    if hb["pos"] is None: out.append(("47", "no position after the load"))
    elif not any_ok(lambda a: a["hero"]["pos"] is not None and np.linalg.norm(a["hero"]["pos"] - hb["pos"]) <= 100):
        out.append(("47 spot", "%.0f cm from his saved spot (saved %s, now %s, health now %s)" % (np.linalg.norm(a["hero"]["pos"] - hb["pos"]),
                    a["hero"]["pos"].round(), hb["pos"].round(), hb["hp"])))
    if hb["hp"] is not None and hb["hp"] <= 0:
        out.append(("47 alive after the load", "health %s after the load (saved %s)" % (hb["hp"], [x["hero"]["hp"] for x in a_list])))
    elif not any_ok(lambda a: a["hero"]["hp"] == hb["hp"]) and not (
            # between the snapshots taken around the F5: 47 was being hit while it saved (full run 12-24, C1_2 step 24:
            # 132 before, 126 after, the save wrote 129 = one of the hits in between; three guards had Uzis out)
            hb["hp"] is not None and None not in [x["hero"]["hp"] for x in a_list]
            and min(x["hero"]["hp"] for x in a_list) <= hb["hp"] <= max(x["hero"]["hp"] for x in a_list)):
        saved = [x["hero"]["hp"] for x in a_list]
        lower = hb["hp"] is not None and hb["hp"] < min(saved)
        if hb["hp"] is not None and hb["hp"] > max(saved): out.append(("47 health", "%s after the load, saved %s (MORE than saved)" % (hb["hp"], saved)))
        elif not lower or STRICT_HP or not under_fire: out.append(("47 health", "%s after the load, saved %s" % (hb["hp"], saved)))
        else: R.log("note", "47 health %s after the load, saved %s (under fire: not a failure)" % (hb["hp"], saved))
    if not any_ok(lambda a: a["hero"]["dress"] == hb["dress"]): out.append(("47 outfit", "%s -> %s" % (a["hero"]["dress"], hb["dress"])))
    if not any_ok(lambda a: a["hero"]["inv"] == hb["inv"]):
        A, B = list(a["hero"]["inv"]), list(hb["inv"])
        for x in list(A):
            if x in B: A.remove(x); B.remove(x)
        out.append(("47 inventory", "lost %s, gained %s" % (A, B)))
    pa, pb = a.get("pools", []), after.get("pools", [])
    if pa != pb:
        lost = list(pa)
        for x in pb:
            if x in lost: lost.remove(x)
        if any(n for _, n in lost):
            out.append(("ammo pools", "pools with rounds lost: saved %s, loaded %s" % (pa, pb)))
        else: R.log("note", "empty ammo pools gone after the load (0 rounds lost): saved %s, loaded %s" % (pa, pb))
    if not any_ok(lambda a: a["reserve"] == after["reserve"]):
        bad = {k: (a["reserve"].get(k), after["reserve"].get(k)) for k in set(a["reserve"]) | set(after["reserve"])
               if a["reserve"].get(k) != after["reserve"].get(k)}
        kind = "pistol" if all(k.startswith(PISTOLS) for k in bad) else "SMG / rifle"
        out.append(("spare ammo (%s)" % kind, "saved -> loaded: %s" % bad))
    # characters
    cb = after["chars"]
    for nm, ca in a["chars"].items():
        b = cb.get(nm)
        if b is None: out.append(("characters", "%s missing after the load" % nm)); continue
        if ca["dead"] and not b["dead"]: out.append(("the dead stay dead", "%s is ALIVE again" % nm))
        if not ca["dead"] and b["dead"] and not any(x["chars"].get(nm, {}).get("dead") for x in a_list):
            out.append(("the living", "%s (alive at the save) is dead after the load" % nm))
    for nm, ba in a["bodies"].items():
        bb = after["bodies"].get(nm)
        if bb is None: continue
        d = float(np.linalg.norm(bb["w"] - ba["w"]))
        if d > 100: out.append(("bodies where they lay", "body of %s %.0f cm from where it lay (saved %s, now %s)" % (nm, d, ba["w"].round(), bb["w"].round())))
        if not (bb["state"] or "").endswith("SleepForEver"): out.append(("bodies asleep", "body of %s in script state %s" % (nm, bb["state"])))
        if ba["rag"] and not bb["rag"]: out.append(("bodies ragdoll", "body of %s was a ragdoll at the save, none after the load" % nm))
    # world positions, same-name characters paired one-to-one (walk_snap); `after["walk"]` is read the moment the load
    # is done (after_load_checks), before the level's own scripts move anyone
    walkers = pair_walkers(a["walk"], after["walk"])
    off = []
    for nm, pa, pb in walkers:
        if pb is None or np.linalg.norm(pb - pa) > 200: off.append((nm, None if pb is None else round(float(np.linalg.norm(pb - pa)))))
    if walkers and len(off) > 0.25 * len(walkers):
        out.append(("living where saved", "%d of %d living characters over 2 m from their saved spot: %s" % (len(off), len(walkers), off[:8])))
    if a["sedated"] is not None and after["sedated"] is not None and a["sedated"] != after["sedated"]:
        out.append(("sleepers asleep", "sedated %d at the save, %d after the load" % (a["sedated"], after["sedated"])))
    # visible items only: the load's world-item restore (saves.rs witems_restore) takes a re-killed guard's gun that fell
    # elsewhere (or one 47 had picked up) out of play by HIDING it (flag 0x400: not drawn, no pickup) and makes the saved
    # one at its saved spot - the hidden wrapper stays in the object table. Counting hidden ones too failed every load
    # after a kill (C5_1: HKMP5 13 -> 15 = the 2 visible guns at their saved spots + the 2 re-killed guards' guns hidden)
    # and the other way round when the save was made in a copy that already had hidden ones (C1_2 Uzi 4 -> 1).
    ha, hb = a.get("held_items") or {}, after.get("held_items") or {}
    dh = {m: (ha.get(m, 0), hb.get(m, 0)) for m in set(ha) | set(hb) if ha.get(m, 0) != hb.get(m, 0)}
    if dh: R.log("note", "guns in characters' hands (save, load) differ: %s" % dh)
    vis = lambda x, m: x["items"][m] - x["hidden"][m]
    for m in set(a["items"]) | set(after["items"]):
        if not any_ok(lambda x: vis(x, m) == vis(after, m)):
            out.append(("world items", "%s: %d at the save, %d after the load (visible; hidden %d / %d)" % (m, vis(a, m), vis(after, m), a["hidden"][m], after["hidden"][m])))
            R.log("note", "world items %s at the save (wrapper, parent, holder, pos; %d Item wrappers in all, plugin: %s past its cap): %s" % (
                  m, sum(a["items"].values()), c.call("c47menu_sv_items_over"), a.get("wraps", {}).get(m)))
            R.log("note", "world items %s after the load: %s" % (m, after.get("wraps", {}).get(m)))
            try: R.log("note", "plugin world items: restore %#x (kept | moved << 8 | made << 16 | taken << 24), check %#x (missing | drops again << 8 | given again << 16)" % (
                       c.call("c47menu_sv_items"), c.call("c47menu_sv_items_fix")))
            except Exception as e: R.log("note", "plugin world items: %r" % e)
    return out

def fail(c, check, detail, kind="game?"):
    n = len(R.fails) + 1
    f = {"n": n, "level": R.level, "step": R.step, "check": check, "detail": detail, "kind": kind, "t": round(time.time() - R.t0, 1)}
    R.fails.append(f); R.log("CHECK", "%s: %s" % (check, detail), ok=False)
    try:
        g = c.g
        if g.alive():
            fb = os.path.join(headless.GAME, "Feedback")
            before = set(glob.glob(os.path.join(fb, "*")))
            if F12: c.call("c47menu_pt_snap"); tc.run(g, 1.5)
            for p in sorted(set(glob.glob(os.path.join(fb, "*"))) - before):
                shutil.copy2(p, os.path.join(OUT, "fail%02d_F12_%s" % (n, os.path.basename(p))))
            g.shot(os.path.join(OUT, "fail%02d_%s_step%02d.png" % (n, R.level, R.step)))
        if kind == "crash":
            ev = [e for e in (getattr(c.g, "_crash", None) or []) if isinstance(e, dict) and "addr" in e]
            mods = getattr(c.g, "_modmap", None) or {}
            if ev:
                e = ([x for x in ev if x["addr"] < 0x7fff0000] or ev)[-1]
                near = max(((b, n) for n, b in mods.items() if b <= e["addr"]), default=(0, "?"))
                def where(v):
                    b_ = max(((b, n) for n, b in mods.items() if b <= v), default=(0, "?"))
                    return "%s+0x%x" % (b_[1], v - b_[0]) if b_[0] and v - b_[0] < 0x1000000 else "%08x" % v
                rets = [where(v) for v in e.get("stack", []) if isinstance(v, int) and any(b <= v < b + 0x400000 for b in mods.values())][:6]
                f["crash"] = "exception %08x at %s; stack %s" % (e.get("code", 0), where(e["addr"]), rets)
                R.log("crash", f["crash"])
        with open(os.path.join(OUT, "fail%02d.json" % n), "w") as fh:
            json.dump({"fail": f, "last_steps": R.timeline[-12:]}, fh, indent=1, default=str)
    except Exception as e: print("   (snapshot failed: %r)" % e)

def checked(c, ok, check, detail_bad, detail_ok=""):
    if ok: R.log("CHECK", "%s %s" % (check, detail_ok), ok=True)
    else: fail(c, check, detail_bad)
    return ok

# ---------------------------------------------------------------- the load and its checks
LAST_SCENES = []
def wait_load(c, loads0, limit=240, esc_after=60):
    """test_saves_all_levels.wait_load for a laptop level, but its fallback Esc (the plugin powers the briefing
    laptop itself, [Saves] AutoBriefing) waits 60 s, not 25: a 25 s Esc landed just as the plugin's own press closed
    the laptop, opened the Options screen in the mission, and the replay waited behind it (sv_err 9, soak seed 2).
    Returns (done, seconds the briefing was up, test Esc presses)."""
    g = c.g; seen = []; t0 = time.time(); powered = 0; brief_at = 0; last_esc = 0; lv = c.level.lower(); escs = 0; brief_secs = 0.0
    while time.time() - t0 < limit:
        tc.run(g, 0.25)
        if not g.alive(): return False, brief_secs, escs
        seen += [l.rstrip().lower() for l in g.take_log() if "cene" in l]
        LAST_SCENES[:] = seen[-6:]
        if powered and time.time() - powered > 3:
            try:
                if ((c.call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (c.call("c47menu_sv_state") >> 28) == 0: return True, brief_secs, escs
            except TimeoutError: pass
        # the fresh level's briefing: its laptop pushed after the level, and no scene popped since. C1_1 pushes its
        # arrival cutscene (CutScenes/C1_HongKong/C1_1_HitmanArrive.zip) right after the laptop, so "the last line is
        # the laptop" never held there: the test only looked for the load's end after the 90 s fallback, with 47
        # standing on the restored spot all that time - and C1_1's limo runs him over on the start spot at ~67 s of
        # game time (nightly 2026-12-21 "C5_1 step 2", which was C1_1: y -999883, health 0; saves-c5_1-load.md)
        li = max([i for i, l in enumerate(seen) if l.endswith(lv + "_laptop")], default=-1)
        brief = li >= 1 and any(l.endswith("\\" + lv) for l in seen[max(0, li - 2):li]) and not any("pop scene" in l for l in seen[li + 1:])
        if brief and not brief_at: brief_at = time.time()
        if not brief and brief_at and not powered: powered = time.time(); brief_secs = powered - brief_at
        if brief and brief_at and time.time() - brief_at > esc_after and time.time() - last_esc > 6:
            g.press("esc"); g.advance(1); last_esc = time.time(); powered = powered or time.time(); escs += 1
            R.log("note", "briefing laptop still up %.0f s into the load: the test pressed Esc" % (time.time() - brief_at))
        if not powered and time.time() - t0 > 90: powered = time.time()
    LAST_SCENES[:] = seen[-6:]
    print("  no load done in %d s; last scene lines:" % limit, seen[-6:])
    return False, brief_secs, escs

def wait_after_trigger(c, loads0, how, t_press):
    g = c.g
    done, brief, escs = wait_load(c, loads0)
    new_world(g)
    secs = time.time() - t_press
    alive = g.alive()
    R.loads.append({"level": R.level, "step": R.step, "how": how, "secs": round(secs, 1), "done": done and alive, "briefing": round(brief, 1), "test_esc": escs})
    R.log("load", "%s: %s in %.1f s (briefing up %.1f s, sv_err %s, new 47 at the old 47's address %s times so far)" % (how, "done" if done else "NOT DONE", secs, brief,
          c.call("c47menu_sv_err") if alive else "-", c.call("c47menu_ck_reuse") if alive else "-"), ok=done and alive)
    if alive: R.log("note", "load wait (plugin ck_why): %s; trace %s" % (hex(c.call("c47menu_ck_why") or 0), load_trace(c)))
    if alive and secs > 60:
        R.log("note", "slow load: scenes %s; plugin %s" % ([l[-30:] for l in LAST_SCENES], {k[8:]: hex(c.call(k) or 0) for k in (
              "c47menu_sv_state", "c47menu_sv_dbg", "c47menu_rs", "c47menu_checkpoint", "c47menu_ck_repower", "c47menu_ck_cutskip", "c47menu_ck_menu_route", "c47menu_sv_respawns")}))
    if not alive: fail(c, "no crash", "the game process is gone after %s" % how, "crash"); raise GameGone()
    if not done:
        dbg = {k: c.call(k) for k in ("c47menu_sv_err", "c47menu_sv_state", "c47menu_sv_dbg", "c47menu_rs", "c47menu_checkpoint",
                                      "c47menu_ck_repower", "c47menu_ck_cutskip")}
        fail(c, "no hang", "%s did not finish in 240 s (briefing up %.1f s, test Esc %d; last scene: %s; plugin %s)" % (how, brief, escs,
             LAST_SCENES[-1][-40:] if LAST_SCENES else "?", {k[8:]: hex(v) if isinstance(v, int) else v for k, v in dbg.items()}), "hang")
        # what a player does next: Esc out of the Options screen if that is what is up (an Esc in a running mission
        # opens it), then carry on (the next F9 / death)
        sc = []
        if LAST_SCENES and LAST_SCENES[-1].endswith("optionsscreen"):
            g.press("esc"); tc.run(g, 3.0); sc = [l.rstrip()[-40:] for l in g.take_log() if "cene" in l]
        new_world(g)
        R.log("recover", "%s; game alive %s, 47 at %s, health %s" % ("Esc on the Options screen: scenes %s" % sc[-3:] if sc else "no key pressed",
              g.alive(), np.round(g.hero_pos()) if g.alive() else None, hp(g) if g.alive() else None))
        if not g.alive(): raise GameGone()
        c.hangs += 1
        if c.hangs >= 3: raise LoadStuck()
        return None
    return secs

TRACE_NAMES = {1: "start", 2: "why", 3: "steady", 4: "replay", 5: "scene", 6: "cutscene", 7: "step1"}   # why 80 (hex) = 128
def load_trace(c):
    """checkpoint.rs ck_trace of the last load: [event wall-ms game-ms frames scene-seq extra], compact."""
    try:
        g = c.g; buf = g.remote.alloc(bytes(32 * 24)); n = c.call("c47menu_ck_trace", buf, 32) or 0
        raw = struct.unpack("<%dI" % (6 * n), g.p.read(buf, 24 * n)) if n else ()
        return " ".join("%s:%d/%d/%d/s%d/%x" % (TRACE_NAMES.get(raw[6 * i], raw[6 * i]), *raw[6 * i + 1:6 * i + 6]) for i in range(n))
    except Exception as e: return "? %r" % e

class GameGone(Exception): pass
class LevelGone(Exception): pass
class LoadStuck(Exception): pass
class WrongLevel(Exception): pass

def after_load_checks(c, how):
    """Right after the load, plain memory reads only (47's spot / health, who is dead, where everyone is, the body
    spots, the item in his hand); the engine-call reads (inventory, outfit, ammo, script states, world items) wait until
    the load's own late steps are over (6 s: the held item at ~4 s). Two soak runs lost the game in renderopengl.dll
    while those calls ran 1.5 s after a load (the calls come from another thread); with memory reads only the same
    F9 chain lived."""
    g = c.g; g._hero = 0
    if c.saved is None: R.log("note", "no save to compare with"); return
    # the living where the load put them, read before any time passes: the load is done once they are placed, and
    # from then on the level's scripts move them as they would without a load. Read 1.5 s later (the old reading),
    # C5_1's running patients (Maddog.RunAround, ~2.2 m/s) and the orderlies resuming their rounds were 2-4 m on
    # in 1.5 s - the same speeds as in a run with no load (tools/scratch/c51_living_probe.py, control columns)
    walk0 = walk_snap(g)
    tc.run(g, 0.5)
    t0 = g.time(); tc.run(g, 1.0); t1 = g.time()
    checked(c, t1 - t0 > 0.3, "game time runs", "game time %.2f -> %.2f in 1 s after %s" % (t0, t1, how))
    early = light_snap(g)
    early_bodies = {nm: DR.wpos(g, t) for nm, t in bodies(c)}
    hands = []
    for k in range(13):                                    # 6.5 s: the hand by memory
        hands.append((k * 0.5, held(g)[0])); tc.run(g, 0.5)
    w0 = time.time()
    a = snap(c) if not LIGHT else light_snap(g)
    if LIGHT: a.update(hand="", reserve={}, sedated=None, bodies={})
    R.log("note", "late read %.1f s" % (time.time() - w0))
    a["hero"]["pos"] = early["hero"]["pos"]; a["hero"]["hp"] = early["hero"]["hp"]; a["walk"] = walk0
    for nm, ch in early["chars"].items():
        if nm in a["chars"]: a["chars"][nm].update(dead=ch["dead"], pos=ch["pos"])
        else: a["chars"][nm] = ch
    for nm, w in early_bodies.items():
        if nm in a["bodies"]: a["bodies"][nm]["w"] = w
        elif LIGHT: a["bodies"][nm] = {"w": w, "rag": False, "state": "SleepForEver"}
    under_fire = c.saved_fire                         # alerted / shooting near the save (the test's own record)
    probs = compare(c, c.saved, a, under_fire)
    try:                                              # Q18 diagnosis: what the replay wrote, and what the game did next
        i32 = lambda x: struct.unpack("<i", struct.pack("<I", (x or 0) & 0xffffffff))[0]
        v = [c.call("c47menu_ck_hp", k) for k in range(16)]
        seq = " ".join("%d@%.1fs" % (x & 0xffff if x & 0xffff < 0x8000 else (x & 0xffff) - 0x10000, (x >> 16) / 1000.0) for x in v[8:8 + min(v[4], 8)])
        R.log("note", "47 health the load wrote %d; then %s; lowest so far %d, highest %d, last %d (%d changes: %s)%s; test read %s" % (
              i32(v[0]), "first change to %d %d ms later" % (i32(v[2]), v[1]) if v[4] else "no change", i32(v[3]), i32(v[5]), i32(v[6]),
              v[4], seq, "; hero() became another 47 (health %d)" % ((v[7] >> 8) & 0xffff) if v[7] & 1 else "", a["hero"]["hp"]))
    except Exception as e: R.log("note", "47 health watch: %r" % e)
    # 47's hand: never an item outside his inventory; the saved item from 4 s on
    want = [s["hand"] for s in c.saved]
    if not LIGHT:
        names = set(a["hero"]["inv"]) | {n for n, _ in a.get("pools", [])}
        outside = [(t, nm) for t, nm in hands if nm and nm != "?" and nm not in names]
        wrong = [(t, nm) for t, nm in hands if t >= 4 and nm not in want]
        if outside: probs.append(("no phantom item in hand", "47 holds %s, which is not in his inventory (s after the load: %s)" % (outside[0][1], [x for x, _ in outside])))
        if wrong: probs.append(("item in hand", "saved %r, in hand %r (from 4 s on)" % (want[0], wrong[-1][1])))
    # the dead lie still and do not sink (4 s more)
    cs = tc.chars(g); first = {nm: DR.wpos(g, cs[nm]) for nm in c.saved[0]["bodies"] if nm in cs}
    tc.run(g, 4.0)
    for nm, p0 in first.items():
        p1 = DR.wpos(g, cs[nm]); lay = c.saved[0]["bodies"][nm]["w"]
        if not np.all(np.isfinite(p1)): probs.append(("bodies", "body of %s has no finite position" % nm)); continue
        if np.linalg.norm(p1 - p0) > 10: probs.append(("bodies lie still", "body of %s moved %.0f cm in 4 s after the load" % (nm, np.linalg.norm(p1 - p0))))
        if lay[1] - p1[1] > 50: probs.append(("bodies not through the floor", "body of %s %.0f cm below where it lay" % (nm, lay[1] - p1[1])))
    seen = set()
    for chk, det in probs:
        fail(c, chk, det); seen.add(chk)
    R.log("CHECK", "after %s: %d problems (%d characters, %d bodies, inventory %d, hand %r)" % (how, len(probs), len(a["chars"]),
          len(a["bodies"]), len(a["hero"]["inv"]), a["hand"]), ok=not probs)

# ---------------------------------------------------------------- actions
def act_walk(c, rng):
    """Straight, diagonal (two direction keys: c47turn [Move] WalkDirections=1's 8-direction walk), running, or
    crouched (Ctrl held: c47menu crouch.rs) - with WalkDirections on, crouched diagonals too."""
    g = c.g; key = rng.choice(["forward", "forward", "back", "left", "right"]); secs = rng.uniform(0.8, 3.0)
    side = rng.choice(["left", "right"]) if key in ("forward", "back") and rng.random() < 0.45 else None
    mod = rng.choices(["", "run", "ctrl"], [5, 3, 3])[0]
    g.turn(rng.randint(-300, 300), 0); tc.run(g, 0.2)
    p0 = np.array(g.hero_pos())
    if mod: g.key_down(mod); g.step(2)
    if side: g.key_down(side)
    g.hold(key, secs)
    if side: g.key_up(side)
    if mod: g.key_up(mod)
    g.step(2)
    d = np.array(g.hero_pos()) - p0
    R.log("walk", "%s%s%s %.1f s: moved %.0f cm, 47 at %s" % (key, "+" + side if side else "", " (" + {"run": "running", "ctrl": "crouched"}[mod] + ")" if mod else "",
          secs, float(np.linalg.norm(d[[0, 2]])), np.round(g.hero_pos())))
    PLACED[0] = False

def step_off(c, rng):
    """After a test teleport: 47 walks ~1 s (see PLACED) before a save."""
    g = c.g; p0 = np.array(g.hero_pos()); y0 = float(p0[1])
    for key in rng.sample(["back", "forward", "left", "right"], 4):
        g.hold(key, 1.0); g.step(2)
        if float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])) > 40: break
    R.log("note", "step off the teleport spot before F5: moved %.0f cm, height %.0f -> %.0f" % (
          float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])), y0, float(g.hero_pos()[1])))
    PLACED[0] = False
    return float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))

def act_kill(c, rng, how=None):
    g = c.g; how = how or rng.choice(["gun", "wire", "knife"])
    nm, t = guard_victim(c, rng)
    if not t: R.log("kill", "nobody alive near 47"); return
    method = "?"
    if how == "gun":
        gun = take_item(g, lambda n: is_gun(n) and n.startswith(PISTOLS)) or take_item(g, is_gun)
        face_place(g, t, 220.0)
        s0 = (c.call("c47menu_shots") or 0) >> 16
        activate(g); mouse(g, 0.1); tc.run(g, 1.2)                 # raise
        for _ in range(4):
            if al.dead(g, t): break
            mouse(g, 0.8); tc.run(g, 0.5)
        fired = ((c.call("c47menu_shots") or 0) >> 16) - s0
        c.spotted_at = time.time()
        method = "shot (%s, fired %d)" % (gun, fired) if al.dead(g, t) else None
    elif how == "wire":
        w = take_item(g, lambda n: n.startswith("PianoWire"))
        face_place(g, t, 55.0, behind=True)
        mouse(g, 1.0); tc.run(g, 7.0)                              # the strangle clip is ~5.8 s
        method = "fibre wire" if al.dead(g, t) else None
        if not w: method = method and method + " (no wire carried)"
    else:
        ref, knm = weapon_ref(g, (6,))
        face_place(g, t, 80.0, behind=True)
        if ref:
            c.call("c47menu_syringe_test_hit", t, ref); tc.run(g, 2.0)
            method = "knife hit (%s)" % knm if al.dead(g, t) else None
    if not method:
        engine_kill(c, t); tc.run(g, 1.0); method = "engine death path (the %s attempt missed)" % how
    R.methods.setdefault(how, []).append(method)
    tc.run(g, 2.0)
    R.log("kill", "%s by %s: dead %s" % (nm, method, al.dead(g, t)))

def act_spotted(c, rng):
    g = c.g; nm, t = guard_victim(c, rng)
    c.call("c47menu_alert_force", 2); c.spotted_at = time.time()
    if t: face_place(g, t, 300.0)
    tc.run(g, rng.uniform(2.0, 5.0))
    R.log("spotted", "alert forced, 47 stands 3 m from %s; health %s" % (nm, hp(g)))

def act_damage(c, rng):
    g = c.g; h0 = hp(g)
    if h0 is None: return
    v = max(HP_FLOOR + 1, h0 - rng.randint(10, 40))
    g.p.write(g.hero() + 0x3024, struct.pack("<i", v)); tc.run(g, 0.5)
    R.log("damage", "health %s -> %s" % (h0, hp(g)))

def act_save(c, rng, combat=False):
    g = c.g
    if combat:
        c.call("c47menu_alert_force", 2); c.spotted_at = time.time(); nm, t = guard_victim(c, rng)
        if t: face_place(g, t, 400.0)
        tc.run(g, 2.0)
    if PLACED[0] and step_off(c, rng) < 40:
        # A test teleport can wedge 47 under the floor, where he can't walk; a save there loads him dead.
        # Players can't reach that state (see saves-handoff.md), so the soak just doesn't save there.
        R.log("F5", "skipped: 47 can't walk off the teleport spot (wedged by the test, not a game bug)")
        return False
    a = snap(c)
    f0 = (c.call("c47menu_sv_dbg") or 0) & 0xff
    g.press("f5")
    b = snap(c)
    tc.run(g, 1.5)
    f1 = (c.call("c47menu_sv_dbg") or 0) & 0xff
    ok = f1 > f0
    if ok:
        c.saved = [a, b]; c.saved_fire = combat or time.time() - c.spotted_at < 90
        R.log("F5" + (" mid-combat" if combat else ""), "saved: 47 %s hp %s, hand %r, %d bodies, %d inventory" % (np.round(a["hero"]["pos"]),
              a["hero"]["hp"], a["hand"], len(a["bodies"]), len(a["hero"]["inv"])), ok=True)
    else:
        R.log("F5" + (" mid-combat" if combat else ""), "refused: sv_f5 %s, blocked %s" % (c.call("c47menu_sv_f5"), c.call("c47menu_sv_blocked")))
    return ok

def act_load(c, rng, n=1):
    g = c.g
    if c.saved is None: R.log("F9", "no save yet: F5 instead"); act_save(c, rng); return
    for k in range(n):
        if k: tc.run(g, rng.uniform(0.5, 3.0))
        if (hp(g) or 0) <= 0:                         # F9 is refused while 47 is dead: the death prompt's respawn
            R.log("F9", "47 is dead: the respawn instead"); act_die(c, rng); return
        loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
        c.floor[0] = 0                                # keep-alive off while the level is rebuilt (see keep_alive)
        if SV_SKIP_LOADS: c.call("c47menu_sv_skip", SV_SKIP_LOADS)
        g.take_log(); t = time.time(); g.press("f9"); tc.run(g, 0.3)
        try: r = wait_after_trigger(c, loads0, "F9 %d/%d" % (k + 1, n), t)
        finally: g._hero = 0; c.floor[0] = HP_FLOOR
        if r is None: return
        after_load_checks(c, "F9 %d/%d" % (k + 1, n))

def act_die(c, rng):
    g = c.g
    if c.saved is None: act_save(c, rng)
    if c.saved is None: return
    c.floor[0] = 0; tc.run(g, 0.1)
    kill_47(g)
    held_ = False; end = time.time() + 40
    while time.time() < end:
        if ((c.call("c47menu_death") or 0) >> 8) & 1: held_ = True; break
        tc.run(g, 0.5)
    R.log("die", "47 killed; death prompt held %s" % held_, ok=held_)
    if not held_: fail(c, "death prompt", "no respawn prompt within 40 s of 47's death"); c.floor[0] = HP_FLOOR; raise LoadStuck()
    tc.run(g, rng.uniform(0.5, 4.0))
    loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
    if SV_SKIP_LOADS: c.call("c47menu_sv_skip", SV_SKIP_LOADS)
    g.take_log(); t = time.time(); g.press("enter"); tc.run(g, 0.3)
    try: r = wait_after_trigger(c, loads0, "respawn", t)
    finally: c.floor[0] = HP_FLOOR
    if r is not None: after_load_checks(c, "respawn")

def act_sedate(c, rng):
    g = c.g
    nm, t = guard_victim(c, rng)
    syr = take_item(g, lambda n: n.startswith("PoisonInjection"))
    if not t or not syr: R.log("sedate", "no syringe (%s) or nobody near" % syr); return
    s0 = c.call("c47menu_syringe") or 0
    for off in (0.0, 90.0, -90.0):                       # test_syringe_sleep_saves' strike: from behind, then the sides
        face_place(g, t, 55.0, behind=True)
        if off: TS.place_live(g, tuple(float(x) for x in np.array(g.hero_pos())), g.hero_yaw() + 180.0 + off); tc.run(g, 0.3)
        mouse(g, 0.6)
        for _ in range(8):
            tc.run(g, 0.5)
            if ((c.call("c47menu_syringe") or 0) >> 8) & 0xff > (s0 >> 8) & 0xff: break
        if ((c.call("c47menu_syringe") or 0) >> 8) & 0xff > (s0 >> 8) & 0xff: break
    tc.run(g, 3.0)
    s1 = c.call("c47menu_syringe") or 0
    R.log("sedate", "%s: sedated %d -> %d, uses left %d, body down %s" % (nm, (s0 >> 8) & 0xff, (s1 >> 8) & 0xff, s1 & 0xff, al.dead(g, t)))

def act_drag(c, rng):
    g = c.g; bs = bodies(c)
    if not bs: R.log("drag", "no body yet"); return
    nm, t = rng.choice(bs)
    p = DR.wpos(g, t)
    if not move_47(g, (float(p[0]) + 70.0, float(p[1]) + PIVOT, float(p[2]))):
        R.log("drag", "body of %s: no floor beside it (47 dropped under the level), skipped" % nm); return
    p0 = DR.bpos(g, t); DR.drag(g, t)
    was = DR.dragging(g)
    g.hold("back", rng.uniform(1.5, 3.5)); tc.run(g, 0.3)
    # "at rest" is judged 10-13 s after the let-go (was 4-7 s): a body let go on C5_1's porch settles for up to
    # ~9-12 s - the engine's own ragdoll (2026-12-21 soak step 17, "moving 13.1 cm in 3 s"; scratch/c51_drag_probe.py:
    # 11.5 cm at 4-7 s, 2.4 cm at 6-9 s, 0.1 cm from 9 s on, asleep at ~21 s; with NO plugin loaded the same: 15.8 cm
    # at 4-7 s, 0.1-0.5 cm at 9-12 s. Not a saves fault, and in play it is the body coming to rest after the drop)
    p1 = DR.bpos(g, t); DR.drag(g, 0); tc.run(g, DRAG_SETTLE); p2 = DR.wpos(g, t); tc.run(g, 3.0); p3 = DR.wpos(g, t)
    moved = float(np.linalg.norm((p1 - p0)[[0, 2]])) if p1 is not None and p0 is not None else 0.0
    loaded_body = c.saved is not None and nm in c.saved[0]["bodies"]
    R.log("drag", "body of %s%s: dragging %s, moved %.0f cm, still afterwards %.1f cm, %.0f cm lower than before" % (nm,
          " (a body from the last load)" if loaded_body else "", was, moved, float(np.linalg.norm(p3 - p2)), float(p[1] - p3[1])))
    if R.loads and loaded_body:      # after a load: the body must still be draggable
        checked(c, was and moved >= 15, "bodies draggable after a load", "body of %s: dragging %s, moved %.0f cm" % (nm, was, moved))
    checked(c, float(p[1] - p3[1]) < 50 and float(np.linalg.norm(p3 - p2)) < 10, "dragged body rests on the floor",
            "body of %s %.0f cm lower after the drag, moving %.1f cm in 3 s" % (nm, float(p[1] - p3[1]), float(np.linalg.norm(p3 - p2))))

def act_disguise(c, rng):
    g = c.g; bs = [(nm, t) for nm, t in bodies(c) if nm not in c.used_names]
    if not bs: act_kill(c, rng, "wire"); bs = [(nm, t) for nm, t in bodies(c) if nm not in c.used_names]
    if not bs: return
    nm, t = nearest(c, bs)[0][1:]; c.used_names.add(nm)
    d0 = tc.dress(g); t0 = c.call("c47menu_take") or 0
    body = DR.wpos(g, t); hero = g.hero()
    if not move_47(g, body + np.array([70.0, PIVOT, 0.0]), 0.5):
        R.log("disguise", "%s: no floor beside the body, skipped" % nm); return
    p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    def he():
        hp_ = np.array(g.hero_pos()); return (math.degrees(math.atan2(body[2] - hp_[2], body[0] - hp_[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(40):                                  # test_hold_context's aim at the body
        e = he()
        if abs(e) < 3: break
        activate(g); g.turn(-e * 4, 0); g.step(4)
        if abs(he()) > abs(e): g.turn(e * 8, 0); g.step(4)
    for dy in (0, 120, 120):
        if dy: activate(g); g.turn(0, dy); g.step(4)
        g.press("t"); tc.run(g, 3.0)
        if tc.dress(g) != d0: break
    t1 = c.call("c47menu_take") or 0
    R.log("disguise", "%s: outfit %s -> %s (takes %d -> %d)" % (nm, d0, tc.dress(g), t0 & 0xff, t1 & 0xff))

def act_pickup_drop(c, rng):
    g = c.g
    from item_msg_probe import send
    from world_items_probe import wrappers
    hp_ = np.array(g.hero_pos()); guns = []
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if holder or pname in ("ROOT", "", "Hero") or not model or "ammo" in model.lower() or not ppos or not is_gun(model): continue
        # holder 0 only: a gun a guard holds was picked before (seed 1 C1_4 crash, call to 1 from hitmandlc+0xdb0ce)
        wp = np.array(ppos, dtype=float) + np.array(pos, dtype=float)
        guns.append((float(np.linalg.norm(wp - hp_)), model, ref, wp))
    guns.sort(key=lambda x: x[0])
    n0 = len(inv(g)); picked = None
    if guns and guns[0][0] < 3000:
        d, model, ref, wp = guns[0]
        if not move_47(g, (float(wp[0]) + 40.0, float(wp[1]) + PIVOT, float(wp[2])), 0.5):
            R.log("pickup+drop", "%s: no floor beside it, skipped" % model); return
        send(g, "MSG_PICKUPITEM", ref); tc.run(g, 2.0); picked = model
    n1 = len(inv(g))
    gun = take_item(g, is_gun)
    tc.run(g, 0.5); g.press("g"); tc.run(g, 1.5)                    # a G tap = the stock drop
    R.log("pickup+drop", "picked up %s (inventory %d -> %d), dropped %s with a G tap: in hand now %r, inventory %d" % (picked, n0, n1, gun, held(g)[0], len(inv(g))))

def act_throw(c, rng):
    g = c.g
    nm = take_item(g, lambda n: n.startswith(("Knife", "Coin")) or not is_gun(n) and not n.startswith(("PianoWire", "Binoculars", "Key", "PoisonInjection"))) \
        or take_item(g, is_gun)
    g.turn(rng.randint(-200, 200), rng.randint(-150, 50)); tc.run(g, 0.3)
    ms = rng.randint(300, 1500)
    c.call("c47menu_throw_hold", ms); tc.run(g, 3.0)
    R.log("throw (G)", "%s held %d ms: in hand now %r" % (nm, ms, held(g)[0]))

def act_holster_swap(c, rng):
    g = c.g; nm = take_item(g, lambda n: rng.random() < 0.3)
    hol = rng.random() < 0.4
    if hol: g.press("holster"); tc.run(g, 1.0)
    now = held(g)[0]
    R.log("hand", "took %s, in hand %r" % (nm, now))
    # held()'s reading itself (the load checks lean on it): the item just taken reads as that item
    if nm and not hol: checked(c, now == nm, "item in hand reads", "took %s, held() reads %r" % (nm, now))

def act_exit_reload(c, rng):
    g = c.g
    if c.saved is None: act_save(c, rng)
    c.floor[0] = 0                                    # keep-alive off: the level is freed (see keep_alive)
    g.press("esc"); tc.run(g, 2.0)
    g.menu_click(200, 333); tc.run(g, 2.0)
    g.menu_click(298, 257); g.advance(10)
    R.log("exit to menu", "Esc -> Exit to main menu -> Yes; alive %s" % g.alive(), ok=g.alive())
    if not g.alive(): fail(c, "no crash", "the game died on Exit to main menu", "crash"); raise GameGone()
    g.shot(os.path.join(OUT, "exit_menu_%s_step%02d.png" % (R.level, R.step)))
    try: enter_level(c, again=True)
    finally: g._hero = 0; c.floor[0] = HP_FLOOR
    R.log("re-entered", "%s started again; 47 at %s" % (c.level, np.round(g.hero_pos())))
    act_load(c, rng, 1)

ACTIONS = [(act_walk, 14), (act_kill, 14), (act_spotted, 5), (act_damage, 6), (act_die, 4), (act_sedate, 0), (act_drag, 7),
           (act_disguise, 4), (act_pickup_drop, 4), (act_throw, 5), (act_holster_swap, 4),
           (lambda c, r: act_save(c, r), 12), (lambda c, r: act_save(c, r, True), 4),
           (lambda c, r: act_load(c, r, 1), 10), (lambda c, r: act_load(c, r, r.randint(2, 3)), 4), (act_exit_reload, 2)]
NAMES = ["walk", "kill", "spotted", "damage", "die", "sedate", "drag", "disguise", "pickup", "throw", "hand", "F5", "F5 combat",
         "F9", "F9 chain", "exit+reload"]

# ---------------------------------------------------------------- levels
def enter_level(c, again=False):
    g = c.g; lv = c.level
    g.capture_log()
    if not again:
        if lv == "C5_1":
            g.menu_start_level("C5_1"); g.briefing_power(); g.advance(8.0); g.press("esc"); g.advance(3.0)
        else:
            al.to_level(g, al.ROW[lv], True)
    else:                                   # main menu -> Start game -> profile -> the level list
        for s in "enter,w4,enter,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        if lv == "C5_1":
            row = g.LEVEL_ROWS.index("C5_1"); g.menu_click(60, 190 + 18 * row); g.step(10); g.press("enter"); g.advance(10)
            g.press("esc"); g.advance(8.0); g.press("esc"); g.advance(3.0)
        else:
            for k in ["arrowdown"] * (al.ROW[lv] + 1) + ["enter", "enter"]: g.press(k); g.advance(0.6)
            g.advance(4); g.briefing_power(); g.advance(10)
    # the level that really started: "The Setup" (C5_1) is reached by a click only, and a missed click lets Enter
    # start the default C1_1 - the nightly of 2026-12-21 then judged C1_1 as "C5_1" (its limo death read as a saves bug)
    started = [l.rstrip().lower() for l in g.take_log() if "push scene" in l.lower()]
    want = "\\" + lv.lower()
    if not any(l.endswith(want) for l in started):
        fail(c, "level started", "%s did not start (scenes pushed: %s) - the level list click / keys missed it" % (
             lv, [l[-30:] for l in started][-3:]), "test")
        raise WrongLevel()
    new_world(g)
    for i in range(6):                          # an intro scene still up: Esc it (test_saves_dead)
        if not ((c.call("c47menu_sv_state") or 0) >> 1) & 1: break
        g.press("esc"); tc.run(g, 5.0)
    c.call("c47menu_sv_set_difficulty", 0)          # Easy: unlimited saves, respawn on death
    tc.run(g, 1.0)
    if lv == "C1_2": tc.wait_limo(g)

def walk_dirs():
    """c47turn's [Move] WalkDirections in the test install (playtest 020 ships 1; the code default is 0)."""
    import re
    try: t = open(os.path.join(headless.GAME, "scripts", "c47turn.ini"), encoding="latin-1").read()
    except OSError: return "no ini"
    m = re.search(r"(?im)^\s*WalkDirections\s*=\s*(\d+)", t)
    return m.group(1) if m else "unset (0)"

def ini_set(text, sets):
    """text with each (section, key, value) of sets set: the key's line replaced, else added under its section."""
    import re
    for sec, key, val in sets:
        m = re.search(r"(?ms)^\[%s\][^\n]*\n(.*?)(?=^\[|\Z)" % re.escape(sec), text)
        if not m: text = text.rstrip(chr(10)) + chr(10) + "[%s]" % sec + chr(10) + "%s=%s" % (key, val) + chr(10); continue
        body = m.group(1)
        k = re.search(r"(?m)^%s\s*=.*$" % re.escape(key), body)
        body = body[:k.start()] + "%s=%s" % (key, val) + body[k.end():] if k else "%s=%s" % (key, val) + chr(10) + body
        text = text[:m.start(1)] + body + text[m.end(1):]
    return text

def write_plugin(level):
    """c47menu copy with the test install's OWN ini (what the playtest plays) plus: ThirdPersonMode=1 (the centred view
    the T take-clothes aim needs), PlaytestDebug=1 (F12 snapshots of failures), [Syringe] on in C5_1."""
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC_ASI, ASI)
    try: base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    except OSError: base = ""
    # AutosaveMinutes=0: a respawn loads the NEWEST save, and the test compares with its own last F5. On Easy (this test)
    # the 5-minute autosave came ~2 s before 47 was shot dead (C1_2 seed 47 step 16, 2026-12-20): the respawn rightly
    # loaded that autosave (47 under fire at 111 hp, 2 more guards dead) and the test reported 7 "failures" against the
    # older F5. (Autosaves are not what this soak checks.)
    sets = [("Menu", "ThirdPersonMode", "1"), ("Menu", "PlaytestDebug", "1" if F12 else "0"), ("Saves", "Enabled", "1"), ("Saves", "AutosaveMinutes", "0"), ("Throw", "Enabled", "1")]
    if level == "C5_1": sets += [("Syringe", "Enabled", "1"), ("Syringe", "Uses", "9"), ("Syringe", "TargetPolicy", "2")]
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini_set(base, sets))

def play_level(lv, rng):
    R.level = lv; R.step = 0
    write_plugin(lv)
    lvl = bak = None
    if lv == "C5_1":                        # the syringe sleep script (rr_sleep) in the test install's level, put back after
        import test_syringe_sleep as SSL
        lvl = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip"); bak = lvl + ".rrsleep.bak"
        if not os.path.exists(bak): shutil.copy2(lvl, bak)
        shutil.copy2(bak, lvl); SSL.patch_level(lvl)
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI], cmds=["giveall"], sound=SOUND)
    c = Ctx(g); c.level = lv; c.saved_fire = False; c.spotted_at = 0.0
    stop = keep_alive(c)
    weights = [w for _, w in ACTIONS]
    if lv == "C5_1": weights[NAMES.index("sedate")] = 6
    if ONLY: weights = [w if NAMES[i] in ONLY.split(",") else 0 for i, w in enumerate(weights)]
    try:
        R.log("start", "%s, seed %d; c47turn.ini [Move] WalkDirections=%s" % (lv, SEED, walk_dirs()))
        t = time.time(); enter_level(c)
        R.log("in mission", "%.0f s; 47 at %s, %d characters, items %s" % (time.time() - t, np.round(g.hero_pos()), len(tc.chars(g)),
              [nm for _, nm, _ in inv(g)][:14]))
        try: act_save(c, rng)
        except Exception as e: R.log("test error", "first F5: %r" % e); traceback.print_exc()
        tl0 = time.time()
        for R.step in range(1, STEPS + 1):
            if LEVEL_SECS and time.time() - tl0 > LEVEL_SECS:
                R.log("note", "time budget: %.0f s of steps used, %d of %d steps done (--long = all)" % (time.time() - tl0, R.step - 1, STEPS)); break
            i = rng.choices(range(len(ACTIONS)), weights)[0]
            try: resp0 = (c.call("c47menu_sv_respawns") or 0) & 0xff; loads_b = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
            except Exception: resp0 = loads_b = None
            try:
                if hp(g) is not None and hp(g) <= 0 and c.floor[0]:      # died on its own anyway: the respawn prompt
                    R.log("note", "47 died on his own"); R.current = "die"; act_die(c, rng); continue
                R.current = NAMES[i]; ACTIONS[i][0](c, rng)
            except (GameGone, LoadStuck, LevelGone, WrongLevel): raise
            except Exception as e:
                # VirtualQueryEx failing / no hitmandlc module = the process is gone even if alive() still says yes
                # (2026-12-15 C1_4: 6 steps of "test errors" after the game died, and no crash row)
                if not g.alive() or "VirtualQueryEx failed" in repr(e) or "hitmandlc.dlc" in repr(e):
                    fail(c, "no crash", "the game process is gone during %s" % R.current, "crash"); raise GameGone()
                if "47 not found" in repr(e) or "read failed at 8 " in repr(e):
                    try: g._hero = 0; g.hero(); gone = False
                    except Exception: gone = True
                    # 2026-12-20 (C1_2 step 19): 47 was shot dead during the kill step and the step's own held left
                    # click landed on the death screen, where a click = Accept = respawn (death.rs dh_msg) - the level
                    # went because the respawn was restarting it. That is a respawn: wait for it and check it.
                    try: resp1 = (c.call("c47menu_sv_respawns") or 0) & 0xff
                    except Exception: resp1 = None
                    if gone and resp0 is not None and resp1 is not None and resp1 != resp0:
                        R.log("note", "47 was killed during %s and the step's own click / key accepted the respawn (respawns %d -> %d)" % (R.current, resp0, resp1))
                        c.floor[0] = 0
                        try: r = wait_after_trigger(c, loads_b, "respawn (during %s)" % R.current, time.time())
                        finally: c.floor[0] = HP_FLOOR
                        if r is not None: after_load_checks(c, "respawn")
                        continue
                    if gone:
                        try:
                            sc = [l.rstrip()[-50:] for l in g.take_log() if "cene" in l]
                            R.log("note", "47 gone: exception %r; new scene lines %s; plugin %s" % (e, sc[-6:], {k[8:]: hex(c.call(k) or 0) for k in (
                                  "c47menu_drown", "c47menu_sv_respawns", "c47menu_rs", "c47menu_checkpoint", "c47menu_ql_stats", "c47menu_death", "c47menu_sv_dbg")}))
                        except Exception as e2: R.log("note", "47 gone: plugin state not read: %r" % e2)
                        fail(c, "level still loaded", "47 is gone from the object table during %s (last scenes %s)" % (R.current, LAST_SCENES[-3:]), "game?")
                        raise LevelGone()
                R.log("test error", "%s: %r" % (NAMES[i], e)); traceback.print_exc()
        # end of the level: one last save + load
        try:
            if act_save(c, rng): act_load(c, rng, 1)
        except (GameGone, LoadStuck, LevelGone, WrongLevel): raise
        except Exception as e: R.log("test error", "last F5 / F9: %r" % e); traceback.print_exc()
    except GameGone: R.log("abort", "%s: the game is gone" % lv)
    except LoadStuck: R.log("abort", "%s: a load / death never finished" % lv)
    except LevelGone: R.log("abort", "%s: the level is gone (no 47 in the object table); rest of the level skipped" % lv)
    except WrongLevel: R.log("abort", "%s: another level started; nothing of it tested" % lv)
    finally:
        stop()
        try: g.close()
        except Exception: pass
        if lvl: shutil.copy2(bak, lvl); os.remove(bak)
        shutil.rmtree(ts.SAVES, ignore_errors=True)

def summary():
    lines = ["Soak: messy playthrough, seed %d, levels %s, %d steps per level, %.0f min" % (SEED, ",".join(LEVELS), STEPS, (time.time() - R.t0) / 60)]
    ls = [l for l in R.loads if l["done"]]
    if ls:
        secs = [l["secs"] for l in ls]
        lines.append("loads: %d done of %d (F9 %d, respawn %d); time min %.0f s, median %.0f s, max %.0f s" % (len(ls), len(R.loads),
                     sum(1 for l in ls if l["how"].startswith("F9")), sum(1 for l in ls if l["how"] == "respawn"), min(secs), float(np.median(secs)), max(secs)))
    for how, ms in R.methods.items():
        real = sum(1 for m in ms if not m.startswith("engine"))
        lines.append("kills by %s: %d, real %d, engine fallback %d" % (how, len(ms), real, len(ms) - real))
    errs = [e for e in R.timeline if e["action"] == "test error"]
    lines.append("test errors (test problems, not game checks): %d" % len(errs))
    for e in errs[:20]: lines.append("   %s #%d %s" % (e["level"], e["step"], e["detail"][:160]))
    lines.append("FAILED CHECKS: %d" % len(R.fails))
    for f in R.fails: lines.append("  %2d. %s step %d [%s] %s: %s" % (f["n"], f["level"], f["step"], f["kind"], f["check"], f["detail"][:300]))
    return "\n".join(lines)

def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT, exist_ok=True)
    rng = random.Random(SEED)
    for lv in LEVELS:
        play_level(lv, random.Random(rng.randrange(1 << 30)))
    s = summary(); print(s)
    with open(os.path.join(OUT, "summary.txt"), "w") as f: f.write(s + "\n")
    with open(os.path.join(OUT, "timeline.json"), "w") as f: json.dump({"timeline": R.timeline, "loads": R.loads, "fails": R.fails}, f, indent=1, default=str)
    print("PASS" if not R.fails else "FAIL")
    sys.exit(0 if not R.fails else 1)

if __name__ == "__main__":
    main()
