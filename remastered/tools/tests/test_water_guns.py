"""Live test (Q48, owner playtest 041 in C2_2: "The gun still floats on the water"): a gun that goes into the water from the
quay or the bank sinks out of sight - dropped by 47, thrown by 47 (c47menu throw_any) and shot out of a guard's hand
(c47menu disarm) - in the C2_2 and C2_1 harbours, the C4_1 river and Lee Hong's garden stream (C1_4).

Cause (tasks/notes/water-guns-q48.md): a woken item's rigid body collides with every geom that has a flag bit of its scene
query's mask 0x800011 (geom +0x3c: 0x1 Background, 0x10 BlockSight) in the rooms being drawn. The water surfaces were
opened for 47 and bodies (Background 0: water_splash / water_walls) but kept BlockSight 1, so a gun let go of on the quay
lands on the water and stays there. test_weapons_sink never saw it: it drops the gun while 47 himself falls into the water,
and by the time the gun gets there the sheets are no longer in his drawn rooms. Fix: rr_water_walls.clear_water
(build_mod, switch water_splash): the water surfaces BlockSight 0.

One game per level (private copy of the built level; c47menu with [Throw] as playtest 041 and [Disarm] Enabled=1; god,
invisible, giveall, muted, off-screen). 47 (and the guard) stand on the quay / bank at the water's edge facing the water
(spots: tools/scratch/water_edges.py). Each gun's position is read every 0.25 s for SECS s; pass: it ends more than the
level's depth under the water surface. Parts:
  drop    - 47 lets go of a gun (MSG_DROPITEM: the engine's own drop, as the inventory's Drop) at every spot of the level.
  throw   - 47 takes a gun into his hand (hero vfunc 0x5c8) and throws it (c47menu_throw_hold: G held 0.8 s).
  disarm  - a guard put at the edge facing the water is hit once (he draws), then in the gun arm (c47menu_disarm_test_hit
            link 4): the plugin's drop releases his gun at the edge. He goes to fetch it: standing at the edge over the
            sunk gun he used to get it back from under the water (disarm.rs pickup tested only the distance across;
            now [Disarm] DeepCm: a gun deeper than that under his feet is gone).
  body    - (report only, no pass check) that guard is then killed by a head hit at the edge: where his body ends.
UNFIX (mutate.py sabotage): the test's level copy gets the water surfaces' BlockSight 1 back (the build without clear_water);
the 2nd sabotage, DeepCm=100000, lets a guard fetch his gun from under the water again.
One file runs two levels (TAGS) within run_all's 900 s per test: this one the C2_2 / C2_1 harbours, test_water_guns_banks.py
the C4_1 river and the C1_4 garden stream with this file's code.
python tests/test_water_guns.py [C2_2|C2_1|C4_1|C1_4 ...] [--no-drop] [--no-throw] [--no-disarm]      exit 0 = pass
"""
import glob, os, shutil, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc
import test_weapons_sink as ws

RUN_ALONE = False
UNFIX = False                                  # mutate.py: the water surfaces BlockSight 1 again (as before the fix): expected FAIL
TAGS = ("C2_2", "C2_1")                        # the harbours; C4_1 / C1_4: test_water_guns_banks.py (run_all's 900 s per test)
MUTATE = [("const", "UNFIX", True), ("ini", "c47menu", "Disarm", "DeepCm", "100000")]   # 2nd: no depth limit on the pickup
SECS = 3.5                                     # (a sinking gun is under -3000 by 3 s; run_all gives a test 900 s)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "water_guns_plugins_%d" % os.getpid())   # per process: two runs at once
# per level: (water surface y, pass depth cm under it, [(label, stand x, y, z, facing x, z, parts[, (own surface, depth)])]); parts: d drop, t throw,
# k disarm (stand y: a little over the quay / bank, he settles on it; tools/scratch/water_edges.py found the edges; each stand
# point is ~25 cm from the lip: the engine's drop lets go ~60 cm in front of him)
LEVELS = {
    "C2_2": (415.0, 300.0, [("Pier_02 east edge", 9010, 900, 2600, 1, 0, "dtk"),
                            ("Pier_01 east edge", -8600, 900, 2600, 1, 0, "dtk"),
                            ("north quay west", -5000, 900, 11001, 0, -1, "dt"),
                            ("north quay east", 13620, 900, 11002, 0, -1, "d"),
                            ("Pier_02 west edge", 1000, 900, -4455, -1, 0, "d"),
                            ("north quay, section 3", 18620, 900, 11001, 0, -1, "d")]),
    "C2_1": (-415.0, 300.0, [("harbour 1 quay", 300, 90, 5, 0, 1, "dt"),
                             ("harbour 1 quay lip", 300, 90, 20, 0, 1, "k"),       # the guard 10 cm from the lip (C2_2's are)
                             ("harbour 5 quay", 32296, 90, -60, 0, 1, "dt"),
                             ("warehouse 3 quay", 4900, 90, -24205, 0, -1, "dt"),
                             ("harbour 3 jetty", 3796, 430, 500, 1, 0, "d")]),
    "C4_1": (-50.0, 300.0, [("river bend 2 bank", -2905, 60, -25128, 1, 0, "t"),
                            # the drop from the outer end of the bank's grass (GrassEdge_10: solid, sloping from y -2 to -46,
                            # over the water to x -2680). From -2905 a drop lands on that slope: guns slid off it after
                            # 2.5-5 s, the syringe (first in 47's list since 12-24) lies still there at y -23
                            ("river bend 2 grass edge", -2725, 10, -25128, 1, 0, "d"),
                            ("bridge 2 bank", 52875, 60, 15088, 0, 1, "t")]),     # (a drop there slides down the sloping bank)
    # the garden stream keeps its bed (River floor, 0.4 - 3.3 m under the surface): a gun goes under and lies on the bed; held
    # by the surface (before the fix) it rests at about -790
    "C1_4": (-800.0, 25.0, [("garden stream west bank", -4253, -630, 5257, 1, 0, "dt"),
                             ("garden stream east bank", -3484, -610, 8257, -1, 0, "d"),
                             # the sewers: 47 stands in the water (a see-through sheet over a solid bed); own (surface, depth)
                             ("basement sewer west", -3750, -770, 1500, 0, 1, "dt", (-750.0, 25.0)),
                             ("basement sewer north", 800, -870, 7150, 1, 0, "d", (-850.0, 25.0)),
                             ("street sewer", 860, -510, -2125, 1, 0, "d", (-520.0, 5.0))]),
}
SKIP = ("Ammo", "Binocular", "Key", "Card", "Bomb", "Camera", "Passport", "Group", "Knife", "Wire", "Syringe", "Coin")

def level_copy(tag):
    src = glob.glob(os.path.join(headless.GAME, "C*", tag + ".zip"))[0]
    ch = os.path.basename(os.path.dirname(src))
    path, rel = headless.private_level(ch); shutil.copy2(src, path)
    if UNFIX:
        import c47spk as S, rr_water_walls as W
        lv = S.Level(path); n = 0
        for o in lv.objects:
            if W.water_surface(tag, o) and o.get("BlockSight") == 0:
                W.own_dbl(lv, o); o.set("BlockSight", 1); n += 1
        tmp = path + ".tmp.zip"; lv.save(tmp); del lv; os.replace(tmp, path)
        print("UNFIX: %d water surfaces BlockSight 1 again in the copy" % n)
    return path, rel

def plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:       # [Throw] / [Disarm] as playtest 041's c47menu.ini
        f.write("[Throw]\nEnabled=1\nKey=71\nTapMs=200\nChargeMs=800\nMinCm=150\nMaxCm=750\nWallBackCm=60\nLosMask=2\nAnim=0\n"
                "Pitch=1\nLiftDeg=12\nDropRetryMs=1200\nArc=1\n[Disarm]\nEnabled=1\nChance=100\nLeftArm=0\nPickupCm=250\n")
    return os.path.join(PLUG, "c47menu.asi")

def face(g, obj, pos, fx, fz):
    """Put obj at pos facing (fx, fz): its rotation (obj +0x8c4, row 0 = -forward) turned about y, then vfunc 0x5a0."""
    m = np.array(struct.unpack("<9f", g.p.read(obj + 0x8c4, 36))).reshape(3, 3)
    a0 = math.atan2(-m[0, 2], -m[0, 0]); d = math.atan2(fz, fx) - a0
    c, s = math.cos(d), math.sin(d)
    r = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])          # (x, z) -> (x c - z s, x s + z c), as row vectors
    m2 = m @ r
    bm = g.remote.alloc(struct.pack("<9f", *m2.reshape(-1)) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (bm, bp), this=obj)

def put(g, t, pos):
    """A guard at pos with 47's rotation (one vfunc 0x5a0 call, as test_blend_in / test_body_blame place characters;
    moving him every frame made his position NaN)."""
    bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)

def track(g, read):
    ps = []
    for _ in range(int(SECS * 4)):
        g.advance(0.25)
        if not g.alive(): break
        ps.append(tuple(float(v) for v in read()))
    return ps

def verdict(res, key, surf, sink, ps, extra=""):
    """ps: positions every 0.25 s. Pass: the last one is more than `sink` cm under the surface."""
    if not ps:
        res[key] = False; print("  %s: game died / no reading %s" % (key, extra), flush=True); return
    end = ps[-1]; ok = end[1] < surf - sink                # (NaN: the gun could not be read - not a pass)
    res[key] = bool(ok)
    r = lambda v: None if v != v else round(v)
    print("  %s: %s heights every 1 s %s -> ends at %s (pass: y < %d) %s" % (key, "ok" if ok else "FLOATS / STOPS",
          [r(p[1]) for p in ps[3::4]], [r(v) for v in end], surf - sink, extra), flush=True)

def run_level(tag, res, parts):
    surf, sink, spots = LEVELS[tag]
    path, rel = level_copy(tag); asi = plugin()
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=150, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    try:
        call = lambda e, a=(): g.plugin_call(asi, e, a)
        g.advance(2); g.press("esc"); g.advance(1)
        used = set()
        def next_gun():
            inv = [(w, m) for w, m, a in tc.inventory(g) if w not in used and a > 0 and not any(s in m for s in SKIP)]   # guns: reserve ammo
            if not inv: return None, None
            used.add(inv[0][0]); return inv[0]
        lsurf, lsink = surf, sink
        for label, x, y, z, fx, fz, kinds, *own in spots:
            surf, sink = own[0] if own else (lsurf, lsink)
            # drop: 47 at the edge lets go of a gun (the engine's drop)
            if "d" in kinds and "d" in parts:
                key = "%s drop at %s" % (tag, label); w, m = next_gun()
                if not w: res[key] = False; print("  %s: no gun left" % key); continue
                face(g, g.hero(), (x, y, z), fx, fz); g.advance(1.0)
                ws.drop(g, w)
                verdict(res, key, surf, sink, track(g, lambda: ws.getpos(g, w)[1]), "(%s; 47 at %s)" % (m, [round(v) for v in g.hero_pos()]))
            # throw: the gun into his hand, G held 0.8 s
            if "t" in kinds and "t" in parts:
                key = "%s throw at %s" % (tag, label); w, m = next_gun()
                if not w: res[key] = False; print("  %s: no gun left" % key); continue
                face(g, g.hero(), (x, y, z), fx, fz); g.advance(0.5)
                h = g.hero(); g.remote.call(tc._vf(g, h, 0x5c8), (g.p.u32(w - 4),), this=h)       # take it into his hand
                for _ in range(8):
                    g.advance(0.5)
                    if call("c47menu_throw_held") == w: break
                face(g, g.hero(), (x, y, z), fx, fz); g.advance(1.0)          # (the take-out may turn him) camera settles
                held = call("c47menu_throw_held")
                if held != w: res[key] = False; print("  %s: the gun did not get into his hand (%#x, wanted %#x %s)" % (key, held, w, m)); continue
                call("c47menu_throw_hold", (800,)); g.advance(0.3)
                verdict(res, key, surf, sink, track(g, lambda: ws.getpos(g, w)[1]),
                        "(%s; 47 at %s; left his hand: %s)" % (m, [round(v) for v in g.hero_pos()], call("c47menu_throw_held") != w))
        if "k" in parts:
            disarm(g, call, asi, tag, lsurf, lsink, [s for s in spots if "k" in s[6]], res)
        res["%s game alive" % tag] = g.alive()
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
        shutil.rmtree(PLUG, ignore_errors=True)

def disarm(g, call, asi, tag, surf, sink, spots, res):
    """A guard at the edge facing the water: hit once (he draws), then in the gun arm; his gun drops there. Then his body."""
    if not spots: return
    k32 = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    dbase = g.remote.call(k32, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_disarm\x00")))
    dbg = lambda: struct.unpack("<21I", g.p.read(dbase, 84))
    buf = g.remote.alloc(bytes(16))
    alive = lambda t: g.p.read(t + 0x76e, 1)[0] != 1
    guards = [t for t in g.characters() if t != g.hero() and alive(t) and call("c47menu_disarm_gunref", (t,))]
    hp = np.array(g.hero_pos()); guards.sort(key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp))
    print("  %d armed living guards" % len(guards))
    r = lambda v: None if v != v else round(v)
    for label, x, y, z, fx, fz, kinds in spots:
        key = "%s disarm at %s" % (tag, label)
        for _ in range(4):                     # the next guards in turn until one draws a gun and drops it at the edge
            if not guards: break
            if disarm_one(g, call, dbg, buf, alive, guards.pop(0), key, (x, y, z), fx, fz, surf, sink, res): break
        else: res.setdefault(key, False)

def disarm_one(g, call, dbg, buf, alive, guard, key, spot, fx, fz, surf, sink, res):
    """One guard: True when his gun was dropped (and judged), False when he did not draw / drop (try the next one)."""
    r = lambda v: None if v != v else round(v)
    x, y, z = spot; label = key.split(" at ", 1)[1]
    if not alive(guard): return False
    face(g, g.hero(), (x - fx * 600, y, z - fz * 600), fx, fz); g.step(2)          # 47 6 m behind him, facing the water too
    for k in range(6): g.p.write(guard + 0x1fa + 4 * k, struct.pack("<f", 0.01))   # hits must not kill him
    w0 = call("c47menu_disarm_gunref", (guard,))
    put(g, guard, spot); g.advance(1.0)
    call("c47menu_disarm_test_hit", (guard, w0, 0)); g.advance(3.0)                # attacked: he draws
    hand = call("c47menu_disarm_hand", (guard,)) & 0x7fffffff
    put(g, guard, spot); g.step(1)                                                # back at the edge facing the water (once)
    print("  %s: guard %#x at %s, drawn hand %#x" % (key, guard, [r(v) for v in g.char_pos(guard)], hand), flush=True)
    d0 = dbg()[2]
    call("c47menu_disarm_test_hit", (guard, w0, 4))                               # the gun arm
    for i in range(60):
        g.step(1)
        if dbg()[2] > d0: break
    d = dbg()
    if d[2] <= d0:
        res[key] = False; print("  %s: guard %#x: no drop (drawn hand %#x; requests %d drops %d no-gun %d)" % (key, guard, hand, d[1], d[2], d[3]))
        return False
    ref = d[10]
    def gun():
        call("c47menu_disarm_item", (ref, buf)); return struct.unpack("<3f", g.p.read(buf, 12))
    verdict(res, key, surf, sink, track(g, gun), "(guard %#x at %s, facing (%d, %d); gun ref %#x)" % (
        guard, [r(v) for v in g.char_pos(guard)], fx, fz, ref))
    # the body: head hit at full damage at the edge (report only)
    for k in range(6): g.p.write(guard + 0x1fa + 4 * k, struct.pack("<f", 1.0))
    for _ in range(10):
        call("c47menu_disarm_test_hit", (guard, w0, 1)); g.advance(0.3)
        if not alive(guard): break
    ps = track(g, lambda: g.char_pos(guard))
    print("  (report) %s body: dead %s, heights every 1 s %s, ends at %s (water at %d)" % (
        label, not alive(guard), [r(p[1]) for p in ps[3::4]], [r(v) for v in ps[-1]] if ps else None, surf), flush=True)
    return True

def main(tags=None):
    only = [a for a in sys.argv[1:] if not a.startswith("--")] or list(tags or TAGS)
    parts = "".join(c for c, f in (("d", "--no-drop"), ("t", "--no-throw"), ("k", "--no-disarm")) if f not in sys.argv)
    res = {}
    for tag in LEVELS:
        if only and tag not in only: continue
        print("== %s%s" % (tag, " (UNFIX: water surfaces BlockSight 1)" if UNFIX else ""), flush=True)
        run_level(tag, res, parts)
    bad = [k for k, v in res.items() if not v]
    print("%d checks, %d failed: %s" % (len(res), len(bad), bad))
    ok = bool(res) and not bad
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
