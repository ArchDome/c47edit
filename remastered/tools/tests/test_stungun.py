"""Automated headless test: the stun gun puts the man in front of 47 to sleep (feature `stun_gun`, [Stungun];
c47menu stungun.rs over sedative.rs' sleep path; tasks/notes/stungun-1224.md).

Private copy of the built C1_4 with the armory's stun gun added (rr_armory_groups.py: in the stock levels that have one,
47 cannot take it in hand, HeroCanPickup 0), being.sdl with rr_sleep and a test-only print in the Dead state
("RRDEADSTATE <ref>", the state that reports a death: OnDead, ActorDeadRef, KillPerson). c47menu with its own ini.
47 takes the stun gun from the item menu, is put near a guard with nobody else within 3.3 m of 47, and fires (one click). Every shot must reach the fire hook (c47menu_stungun 0), else the case
proves nothing. In this order, on guards that are awake:
  1. through a wall: 47 1.2-2.8 m from a guard with a wall between their chests (the scene ray c47menu_lean_ray).
  2. 5 m away, facing him, clear line: nothing.
  3. 1.5 m away, facing away from him, clear line: nothing.
  In 1-3 nobody may go down: no new dead flag (+0x76e), no RRSEDATED, no RRDEADSTATE.
  4. 1.5 m away, facing him: he goes down (dead flag = the ragdoll on the floor), RRSEDATED, one more sedated, the
     syringe's doses unchanged, the stun gun's group type and name back as they were.
  5. he stays alive: 10 s later no RRDEADSTATE; then a hit from 47 finishes him (RRSEDKILL, RRDEADSTATE), which only a
     living sleeper does.
  6. a man whose group hangs under a room that is not at the world origin (HallRoomCorr4 under CenterRoom): 1-2 m, facing
     him: he goes down. The plugin took the group's +8, his spot INSIDE the room, and found nobody
     (tasks/notes/fable-weapons-1224.md 3). Places here are world spots (vfunc 0x190), not g.char_pos (that same +8).
python tests/test_stungun.py
"""
import math, os, re, struct, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_syringe as TS, test_syringe_sleep as TSS, test_checkpoint as tc
import test_armory_groups as AG, rr_armory_groups as RA

# tests/mutate.py: Enabled=0 = the stock stun gun; [Syringe] TargetPolicy=1 = no sleep path, so it must not act (4 fails)
# RangeCm / ConeDeg / WallCheck opened up = the 5 m / facing away / wall case fails
MUTATE = [("ini", "c47menu", "Stungun", "Enabled", "0"), ("ini", "c47menu", "Syringe", "TargetPolicy", "1"),
          ("ini", "c47menu", "Stungun", "RangeCm", "600"), ("ini", "c47menu", "Stungun", "ConeDeg", "180"),
          ("ini", "c47menu", "Stungun", "WallCheck", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "stungun_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
INI = ("[Syringe]\nEnabled=1\nUses=2\nTargetPolicy=2\n[Stungun]\nEnabled=1\nRangeCm=300\nConeDeg=45\nWallCheck=1\n[Menu]\nLean=1\n")
GUN = "CloseCombatStungun"
CHEST = np.array([0, 120.0, 0])

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        tmp = p + ".src.zip"; shutil.copy2(src, tmp); TSS.patch_level(tmp)
        donors = RA.donor_map(AG.FRESH)
        print("added:", RA.apply_zip(tmp, p, donors, only={GUN}, buttons=RA.button_donors(donors), repeat_dir=AG.FRESH, log=lambda m: None))
        os.remove(tmp)
    path, rel = headless.cached_level("C1_HongKong", build, key=("stungun", GUN, TSS.CHECK),
        depends=[src, os.path.join(TOOLS, "rr_sleep.py"), os.path.join(TOOLS, "rr_armory_groups.py"), os.path.join(HERE, "test_syringe_sleep.py"),
                 os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py"), os.path.join(TOOLS, "c47lvl.py")])
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(SRC_ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    res = {}; logs = []
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=150, lock=True, plugins=[asi])
    u32 = headless.u32
    call = lambda n, *a: g.plugin_call(asi, n, a)
    st = lambda i: call("c47menu_stungun", i)
    def log():
        new = [l for l in g.take_log() if re.search(r"RRSED|RRDEADSTATE|strangulate", l)]
        for l in new: print("   log:", l.strip())
        logs.extend(new); return new
    def cname(t):
        try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: return "?"
    def sname(t):
        try: vm = g.p.u32(t + 0xa43); return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else ""
        except OSError: return ""
    down = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
    def ray(p, d):
        return call("c47menu_lean_ray", g.remote.alloc(struct.pack("<3f", *p)), g.remote.alloc(struct.pack("<3f", *d))) & 1
    bm, bp = g.remote.alloc(bytes(64)), g.remote.alloc(bytes(16))
    def pos(t):
        """His world spot (vfunc 0x190(&matrix, &pos), as saves / knife_aim.rs read it)."""
        g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (bm, bp), this=t)
        q = np.array(struct.unpack("<3f", g.p.read(bp, 12)))
        return q if np.all(np.isfinite(q)) else np.array(g.char_pos(t))
    flat = lambda v: float(np.linalg.norm(np.asarray(v)[[0, 2]]))
    try:
        g.capture_log(); g.advance(3.0)
        res["the fire hook is in"] = st(99) == 1
        cs = [t for t in g.characters() if g.p.u32(t + 0xa43)]
        hp = np.array(g.hero_pos())
        everyone = sorted((t for t in cs if re.search("Guard|RedDragon", cname(t))), key=lambda t: flat(pos(t) - hp))
        off = lambda t: float(np.linalg.norm(pos(t) - np.array(g.char_pos(t))))          # world spot against the group's +8
        inroom = [t for t in everyone if off(t) > 300]
        guards = [t for t in everyone if t not in inroom]
        print("world spot - group spot: under an offset room %s; the others at most %.1f cm"
              % ([(cname(t), int(off(t))) for t in inroom], max(off(t) for t in guards)))
        print("characters %d, guards: %s" % (len(cs), [(cname(t), [int(x) for x in pos(t)]) for t in guards]))
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        def click():
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        def group():
            """(type, name) of the weapon group of the item in 47's hand (item +0xb9 = the group's ref)."""
            it = g.p.u32(g.hero() + 0x4c); w = g.obj(g.p.u32(it + 0xb9)) if it else 0
            return (g.p.u32(w + 0xd9), g.p.cstr(g.p.u32(w + 0x34), 40)) if w else (None, None)
        row = next(b.name for w, b in RA.buttons_of(RA.L.open_level(path)).items() if w == GUN)
        held = AG.take(g, row)
        print("item menu row %s; in hand: %s, group %s" % (row, held, group()))
        res["stun gun in hand"] = group() == (1, GUN)

        def lonely(t, q):                                     # nobody else in the stun gun's reach of 47 at q
            return all(o == t or down(o) or flat(pos(o) - q) > 330 or abs(pos(o)[1] - q[1]) > 200 for o in cs)
        def floor(p): return ray(p, [0, -160.0, 0]) and not ray(p, [0, -90.0, 0])
        def spot(t, dists, want_wall):
            """A standing place at one of `dists` cm from t: (position, unit vector towards him) or None."""
            c = pos(t) + CHEST
            for dist in dists:
                for a in range(0, 360, 15):
                    u = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
                    q = c - u * dist
                    if not floor(q) or bool(ray(q, u * (dist - 30))) != want_wall: continue
                    if want_wall and not ray(c - u * 30, -u * (dist - 30)): continue       # a wall from his side as well
                    if want_wall and not all(ray(q + h, u * (dist - 30)) for h in (np.array([0, -60.0, 0]), np.array([0, 50.0, 0]))):
                        continue                                                           # a wall, not a railing or a beam
                    if any(ray(q, np.array(v) * 35.0) for v in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))): continue
                    if not lonely(t, q - CHEST): continue
                    return q - CHEST, u
            return None
        def shoot(t, sp, away, label):
            """47 at sp, facing t (or away from him); one click. (hook ran, distance at the shot, who is down now)."""
            q, u = sp; d = -u if away else u
            before = {o for o in cs if down(o)}; n0 = [st(i) for i in range(5)]
            TS.place_live(g, tuple(float(x) for x in q + np.array([0, 5.0, 0])), math.degrees(math.atan2(d[2], d[0]))); g.step(6)
            click(); dist = flat(pos(t) - np.array(g.hero_pos()))
            for _ in range(40):
                g.step(3)
                if st(0) > n0[0]: break
            dist = flat(pos(t) - np.array(g.hero_pos()))
            v = pos(t) - np.array(g.hero_pos()); m = struct.unpack("<9f", g.p.read(g.hero() + 0x8c4, 36))
            ang = math.degrees(math.acos(max(-1, min(1, -(v[0] * m[0] + v[2] * m[2]) / max(flat(v), 1e-3)))))
            g.advance(2.5); log()
            n1 = [st(i) for i in range(5)]
            new = {o for o in cs if down(o)} - before
            print("%s: %s at %.0f cm, %.0f deg off his facing; fired / asleep / nobody / behind wall / not taken %s -> %s; went down: %s"
                  % (label, cname(t), dist, ang, n0, n1, [cname(o) for o in new]))
            return n1[0] > n0[0], dist, ang, new
        def case(label, dists, want_wall, away, good, who=None):
            """The first guard (alive, alone) with such a place and a shot whose geometry (`good`) came out right."""
            tries = 0
            for t in who or guards:
                if down(t): continue
                if tries == 4: break                          # (the stock stun gun never "fires" here: don't try all 60)
                sp = spot(t, dists, want_wall)
                if sp is None: continue
                tries += 1
                fired, dist, ang, new = shoot(t, sp, away, label)
                if fired and good(dist, ang): return t, new
            print("%s: no usable shot (%d tried)" % (label, tries)); return None, None
        quiet = lambda new: new is not None and not new and not any("RRSED" in l or "RRDEAD" in l for l in logs)
        w0 = st(3)
        t, new = case("through a wall", range(120, 281, 40), True, False, lambda d, a: d < 290 and a < 30)
        g.shot(os.path.join(OUT, "stungun_wall.png")); res["through a wall: nothing, he was seen and skipped"] = quiet(new) and st(3) > w0
        t, new = case("5 m", (500,), False, False, lambda d, a: 400 < d < 600 and a < 30)
        res["at 5 m: nothing"] = quiet(new)
        t, new = case("facing away", (150,), False, True, lambda d, a: d < 250 and a > 120)
        res["facing away: nothing"] = quiet(new)
        s0 = call("c47menu_syringe")
        t, new = case("in front", (150, 120, 180), False, False, lambda d, a: 80 < d < 220 and a < 30)
        g.shot(os.path.join(OUT, "stungun_down.png"))
        res["1-2 m in front: he and only he goes down"] = new == {t}
        for _ in range(10): g.advance(1.0); log()
        s1 = call("c47menu_syringe")
        print("syringe export: uses %d -> %d, sedated %d -> %d" % (s0 & 0xff, s1 & 0xff, (s0 >> 8) & 0xff, (s1 >> 8) & 0xff))
        res["asleep: RRSEDATED, one more sedated, no dose used"] = (sum("RRSEDATED" in l for l in logs) == 1
            and (s1 >> 8) & 0xff == ((s0 >> 8) & 0xff) + 1 and s1 & 0xff == s0 & 0xff)
        res["alive: no death reported in 12 s"] = new == {t} and not any("RRDEADSTATE" in l for l in logs)
        ty, nm = group()
        print("the stun gun's group afterwards: type %s, name %s" % (ty, nm))
        res["the stun gun's group is unchanged"] = (ty, nm) == (1, GUN)
        if t is not None and new:
            # the hit's weapon: a knife / syringe group 47 carries (c47menu_syringe_test_hit takes types 5 and 6)
            refs = [(nm, g.p.u32(w + 0xb9)) for w, nm, _ in tc.inventory(g)]
            nm, wref = next((nm, r) for nm, r in refs if g.obj(r) and g.p.u32(g.obj(r) + 0xd9) in (5, 6))
            hit = call("c47menu_syringe_test_hit", t, wref); g.advance(2.0); log()
            print("a finishing hit from 47 (%s): handler returned %#x" % (nm, hit & 0xffffffff))
        k = next((i for i, l in enumerate(logs) if "RRSEDKILL" in l), None)
        res["he was alive: a later hit kills him"] = k is not None and any("RRDEADSTATE" in l for l in logs[k:])
        n2 = st(2)
        t6, new6 = case("under an offset room", (150, 120, 180), False, False, lambda d, a: 80 < d < 220 and a < 30, who=inroom)
        g.shot(os.path.join(OUT, "stungun_offset_room.png"))
        res["a man under an offset room goes down too"] = t6 is not None and new6 == {t6} and st(2) == n2
        res["the game runs"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("  %-55s %s" % (k, "ok" if v else "FAILED"))
    ok = all(res.values()) and len(res) == 12
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
