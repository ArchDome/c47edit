"""Automated headless test: thrown knives hit people (feature `throw_any`, stage 2; c47menu throw_any.rs;
tasks/notes/bm-throw.md section 5).

C1_2 test copy (test_throwing_knives' level: a guard about 2.85 m from 47), "invisible 1", giveall, muted, lockstep.
[Throw] Enabled=1, TapMs 150, ChargeMs 2000, MinCm 100 (so a light hold ends just past him), zone defaults (ChestCm 25,
ArmCm 60, LegPct 80, ReachCm 60). One knife (quick key 1), turned to face the guard. Each case runs in a fresh game
(after a limb hit the guard reacts and walks off); --case=arm|leg|chest runs one.
1. arm: the throw line shifted 40 cm sideways (test export), G held 2 s -> target the guard, zone arm, a limb hit
   sent, he lives, the knife lies within 150 cm of him, 47 walks to it and the test export picks it up (gone from the
   world = "can be taken back").
2. leg: centred, G held 0.29 s (throw length ~310 cm, the guard past 80 % of it) -> zone leg, a limb hit, he lives,
   the knife lies by him.
3. chest: centred, G held 2 s -> zone chest, the knife kill, he dies; the knife lies within 200 cm of him and is
   taken back.
4. load (bughunt-combat.md #2): as chest, but right after the release the game clock "goes back" 30 s under the
   pending hit (c47menu_throw_test_rewind: what an F9 load / a respawn mid-flight does to the level's game time) ->
   the pending hit is dropped (dbg[66] +1), never delivered: no kill / limb / item hit, no landing noise, he lives.
   [Throw] DropStale=0 (the old code: fire it at once) -> FAIL.
Diagnosis flags: --diag, --noanim, --miss (chest case, line 200 cm off), --direct [--close] (sedative's test hit).
--stock: [Throw] Enabled=0 -> expected FAIL.
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from headless import u32

MUTATE = [("ini", "c47menu", "Throw", "DropStale", "0")]   # tests/mutate.py: the pending hit fires after the "load"
import numpy as np
from test_throwing_knives import build_level

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Throw", "Enabled", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "throw_hits_plugins")
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    # --coinlevel: test_coin's testcopy-built level (script prints reach the log; its nearest character is ~3 m off)
    if "--coinlevel" in sys.argv:
        from test_coin import build_level as coin_level
        path, rel = coin_level()
    else:
        path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        # the guard stands ~2.8 m off: a short minimum throw so a light hold can end just past him (leg)
        # KnifeFlight=0: this test covers stage 2's aim-at-release hits (items, and knives with the flight off);
        # the knife flight's hits are test_knife_flight's
        f.write("[Throw]\nEnabled=%d\nTapMs=150\nChargeMs=2000\nMinCm=100\nMaxCm=1500\nAnim=%d\nDieMs=%d\nKnifeFlight=0\n" % (0 if stock else 1, 0 if "--noanim" in sys.argv else 1, 0 if "--nofallback" in sys.argv else 300)
                # --ini=Key=Val: extra [Throw] keys (diagnosis), e.g. --ini=ChestCm=60
                + "".join(x[6:] + "\n" for x in sys.argv if x.startswith("--ini="))
                # late: the turn is ~2 deg off at ~3.5 m (an arm by 39 cm once): that case judges the kill, not the aim
                # and a wall behind him cuts the throw short (419 cm: he stood past 80 % of it = a leg)
                + ("ChestCm=60\nLegPct=99\n" if "--case=late" in sys.argv else "")
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n"
                # --alert: knives.rs' enemy thrower (test export) to put the guard out of his idle state first
                + ("[Knives]\nEnabled=1\nNeedKnife=0\nDamage=1\nCount=2\nCadenceMs=1200\n" if "--alert" in sys.argv else ""))
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    cases = [a[7:] for a in sys.argv if a.startswith("--case=")] or ["arm", "leg", "chest", "load"]
    try:
        for case in cases:  # each case in a fresh game: after a limb hit the guard reacts and walks off
            print("== case", case)
            g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=180)
            try:
                from test_saves_items import world
                def ta():
                    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                    base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                    return struct.unpack("<68I", g.p.read(base, 272)) if base else (0,) * 68
                in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
                dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
                if "--log" in sys.argv: g.capture_log()
                g.advance(2); g.press("esc"); g.advance(1)
                for _ in range(6):
                    if in_hand(): break
                    g.press("one"); g.advance(1.5)
                print("knife in hand: %#x" % in_hand())
                k0 = ta(); res["installed"] = k0[8] == 1
                h = np.array(g.hero_pos())
                others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
                guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
                # turning (test_throwing_knives): the hero's yaw offset from his walking direction, then mouse turns
                start = np.array(g.hero_pos())
                act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
                p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
                off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
                def heading_err(to=None):
                    h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard)) if to is None else np.array(to)
                    want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                    return (want - (g.hero_yaw() + off) + 180) % 360 - 180
                def face(to=None):
                    for _ in range(40):
                        e = heading_err(to)
                        if abs(e) < 2: break
                        act(); g.turn(-e * 4, 0); g.step(4)
                        if abs(heading_err(to)) > abs(e): g.turn(e * 8, 0); g.step(4)
                    return heading_err(to)
                def walk_to(p, within=70):
                    for _ in range(30):
                        if float(np.linalg.norm((np.array(p) - np.array(g.hero_pos()))[[0, 2]])) < within: return True
                        face(p); g.hold("forward", 0.15)
                    return False
                def throw(name, hold_s, lat=0):
                    e = face()
                    dist = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
                    if lat:
                        try: g.plugin_call(asi, "c47menu_throw_test_lat", (lat,))
                        except KeyError: pass
                    a = ta(); gp = np.array(g.char_pos(guard))
                    g.hold("g", hold_s); g.advance(3.0)
                    b = ta()
                    near = sorted(((m, float(np.linalg.norm((p - gp)[[0, 2]]))) for m, p in world(g)
                                   if "knife" in m.lower()), key=lambda x: x[1])
                    if "--diag" in sys.argv:
                        from test_saves_items import wrappers
                        print("   diag: knife wrappers (holder, model, parent):", [(hex(o), mo, pn) for o, hd, mo, pn, *_ in wrappers(g) if "knife" in mo.lower()], "handler ret %#x gref %#x; hand at release %#x, at hit %#x, thrown %#x; Die fallbacks %d" % (b[26], b[27], b[30], b[28], b[29], b[31]))
                        print("   diag: all world items %s; hand %#x; spot %s; guard at %s" % ([(m, np.round(p).tolist()) for m, p in world(g)],
                              in_hand(), [round(struct.unpack("<f", struct.pack("<I", b[i]))[0]) for i in (5, 6, 7)], np.round(gp).tolist()))
                    print("%s: heading err %.1f, guard %.0f cm; throws +%d, target %s, zone %d (1 chest 2 arm 3 leg), along %d / off %d cm,"
                          " throw length %d, kills +%d, limb hits +%d, behind walls +%d; guard dead %s; knives lying near him %s"
                          % (name, e, dist, b[1] - a[1], "the guard" if b[18] == guard else hex(b[18]), b[19], b[20], b[21], b[4],
                             b[23] - a[23], b[24] - a[24], b[16] - a[16], dead(guard), [(m, round(d)) for m, d in near[:2]]))
                    return b[1] - a[1] == 1 and b[18] == guard, b[19], b[23] - a[23], b[24] - a[24], (near[0][1] if near else 1e9)
                def take_back():
                    ks = [p for m, p in world(g) if "knife" in m.lower()]
                    kd = None
                    if ks:                                      # the pickup needs 47 at the item (from 12 m it did nothing)
                        kp = min(ks, key=lambda p: float(np.linalg.norm((p - np.array(g.hero_pos()))[[0, 2]])))
                        walk_to(kp); kd = round(float(np.linalg.norm((kp - np.array(g.hero_pos()))[[0, 2]])))
                    try: q = g.plugin_call(asi, "c47menu_throw_test_pickup")
                    except KeyError: return False
                    g.advance(2.0)
                    # taken = that knife is no longer lying in the world (a stock pickup goes to the inventory, not the hand)
                    got = kd is not None and not any(float(np.linalg.norm((p - kp)[[0, 2]])) < 30 for m, p in world(g) if "knife" in m.lower())
                    for _ in range(6):                          # a knife in hand for the next throw
                        if in_hand(): break
                        g.press("one"); g.advance(1.5)
                    print("   take back: 47 %s cm from the knife, queued %d, pickups sent %d, gone from the world %s, knife in hand %#x"
                          % (kd, q, ta()[25], got, in_hand()))
                    walk_to(start, 40)                          # back to the start spot for the next throw's distance
                    return got

                if "--direct" in sys.argv:      # diagnosis: the same knife hit sent by sedative.rs's test export, no throw
                    face()
                    if "--close" in sys.argv:
                        for _ in range(20):
                            if float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]])) < 140: break
                            g.hold("forward", 0.15); face()
                    print("direct: guard %.0f cm" % float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]])))
                    g.capture_log(); g.step(5); g.take_log()
                    print("direct: ret %#x" % g.plugin_call(asi, "c47menu_syringe_test_hit", (guard, 0x404bd)))
                    g.advance(1.0)
                    for l in g.take_log()[-30:]: print("   log:", l.strip()[:140])
                    for _ in range(8):
                        if dead(guard): break
                        g.advance(0.5)
                    print("direct: guard dead %s" % dead(guard))
                elif case == "late":
                    # the engine's own knife kill through a real throw: C1_2's characters sit in the limo state
                    # C1_2_BlueBase.sLeaveCar for the first ~30-40 s and their script drops every hit there
                    # (bm-throw-log.md 2026-12-08), so wait it out, then throw at a character standing still
                    def state(t):
                        try:
                            vm = g.p.u32(t + 0xa43); return g.p.read(g.p.u32(vm + 0xb9), 96).split(b"\0")[0].decode("latin1")
                        except OSError: return ""
                    for _ in range(50):
                        if not any(state(t).endswith("sLeaveCar") for t in g.characters() if not dead(t)): break
                        g.advance(3.0)
                    g.advance(6.0)
                    h = np.array(g.hero_pos())
                    p0 = {t: np.array(g.char_pos(t)) for t in g.characters() if not dead(t)}
                    g.advance(2.0)
                    still = [t for t in p0 if not dead(t) and float(np.linalg.norm(np.array(g.char_pos(t)) - p0[t])) < 10
                             and 150 < float(np.linalg.norm((np.array(g.char_pos(t)) - h)[[0, 2]])) < 2500]
                    print("   late: %d standing characters; states %s" % (len(still), sorted({state(t) for t in still})[:6]))
                    guard = min(still, key=lambda t: float(np.linalg.norm((np.array(g.char_pos(t)) - h)[[0, 2]])))
                    for _ in range(40):                     # walk up to ~3 m from him
                        dd = float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))
                        if dd < 330: break
                        face(); g.hold("forward", 0.2 if dd > 500 else 0.1)
                    print("   late: target in %s, %.0f cm" % (state(guard), float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]]))))
                    k0 = ta()
                    ok4, z, kills, limbs, near = throw("late", 2.0)
                    for _ in range(6):
                        if dead(guard): break
                        g.advance(0.5)
                    k1 = ta()
                    print("   late: engine kills +%d, swallowed +%d, Die fallbacks +%d, dead %s, now in %s"
                          % (k1[38] - k0[38], k1[39] - k0[39], k1[31] - k0[31], dead(guard), state(guard)))
                    res["late: a chest hit on a character out of the limo state"] = ok4 and z == 1
                    res["late: the engine's own kill (no fallback), he dies"] = k1[38] - k0[38] == 1 and k1[31] - k0[31] == 0 and dead(guard)
                elif case == "chest":
                    if "--alert" in sys.argv:
                        print("   alert: thrower export %r" % g.plugin_call(asi, "c47menu_knife_test_thrower", (guard,)))
                        g.advance(4.0); g.plugin_call(asi, "c47menu_knife_test_thrower", (0,)); g.advance(1.0)
                        print("   alert: guard now %.0f cm" % float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]])))
                    k0 = ta(); die0 = k0[31]
                    if "--log" in sys.argv: g.take_log()
                    ok3, z, kills, limbs, near = throw("chest", 2.0, lat=200 if "--miss" in sys.argv else 0)
                    for _ in range(40 if "--nofallback" in sys.argv else 6):   # --nofallback: the engine kill alone, 20 s
                        if dead(guard): break
                        g.advance(0.5)
                    print("   chest: dead %s after the hit" % dead(guard))
                    if "--log" in sys.argv:     # being.sdl prints "strangulate proj" on its instant-death branch
                        L = g.take_log(); print("   log: %d lines; last: %s" % (len(L), [x.strip()[:90] for x in L[-3:]]))
                        for l in L:
                            if any(k in l.lower() for k in ("strangul", "projectile", "shooting", "quip", "dead", "die", "hit")):
                                print("   log:", l.strip()[:150])
                    res["chest: zone chest, the knife kill, he dies"] = ok3 and z == 1 and kills == 1 and dead(guard)
                    k1 = ta()
                    # send_hit checks right after the post (the script runs it synchronously): engine kill (ragdoll, kill
                    # credit) or swallowed by the guard's state (C1_2's limo state sLeaveCar in the first ~30 s) -> Die
                    print("   chest: engine kills +%d, swallowed by his script state +%d, Die fallbacks +%d"
                          % (k1[38] - k0[38], k1[39] - k0[39], k1[31] - die0))
                    res["chest: the hit is classed (engine kill or swallowed)"] = (k1[38] - k0[38]) + (k1[39] - k0[39]) == 1
                    if "--shots" in sys.argv: g.shot(os.path.join(TOOLS, "test-results", "throw_hits_kill.png"))   # not by default: a shot with a body down kills the engine (system.dll+0x2767e) when c47turn is not loaded
                    res["chest: the knife stays by the body"] = near < 200
                    res["chest: 47 takes the knife back"] = take_back()
                elif case == "load":
                    e = face(); k0 = ta()
                    g.hold("g", 2.0)
                    moved = 0
                    for _ in range(8):                  # the release is handled within a frame; the flight is ~4 frames
                        g.step(1)
                        moved = g.plugin_call(asi, "c47menu_throw_test_rewind", (30,)) or 0
                        if moved: break
                    g.advance(3.0)
                    k1 = ta()
                    print("load: heading err %.1f; throws +%d, target %s, zone %d; pending moved %#x (1 hit, 2 Die, 4 retry);"
                          " dropped as stale +%d; knife kills +%d, limb hits +%d, item hits +%d, Die fallbacks +%d, noises +%d;"
                          " guard dead %s" % (e, k1[1] - k0[1], "the guard" if k1[18] == guard else hex(k1[18]), k1[19], moved,
                                              k1[66] - k0[66], k1[23] - k0[23], k1[24] - k0[24], k1[22] - k0[22],
                                              k1[31] - k0[31], k1[32] - k0[32], dead(guard)))
                    res["load: a throw at the guard, its hit caught in flight"] = k1[1] - k0[1] == 1 and k1[18] == guard and moved & 1 == 1
                    res["load: the pending hit dropped, not delivered"] = (k1[66] - k0[66] >= 1 and k1[23] == k0[23]
                                                                          and k1[24] == k0[24] and k1[22] == k0[22] and k1[31] == k0[31])
                    res["load: no landing noise at the old spot"] = k1[32] == k0[32]
                    res["load: he lives"] = not dead(guard)
                elif case == "arm":
                    ok1, z, kills, limbs, near = throw("arm", 2.0, lat=40)
                    res["arm: the guard is the target"] = ok1
                    res["arm: zone arm, a limb hit, no kill"] = z == 2 and limbs == 1 and kills == 0
                    g.advance(2.0)
                    res["arm: he lives"] = not dead(guard)
                    res["arm: the knife lies by him"] = near < 150
                    res["arm: 47 takes the knife back"] = take_back()
                else:
                    ok2, z, kills, limbs, near = throw("leg", 0.29)
                    g.advance(2.0)
                    res["leg: zone leg, a limb hit, he lives"] = ok2 and z == 3 and limbs == 1 and kills == 0 and not dead(guard)
                    res["leg: the knife lies by him"] = near < 150
                res["alive (%s)" % case] = g.alive()
            finally:
                g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 1 + sum({"arm": 6, "leg": 3, "chest": 5, "late": 2, "load": 5}[c] for c in cases)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
