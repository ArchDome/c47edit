"""Automated headless test: a thrown knife really flies and hits only whoever it reaches (feature `throw_any`,
[Throw] KnifeFlight=1, stage 4 of the knife plan; c47menu throw_any.rs kf_frame; tasks/notes/knives.md 2026-12-08).

C1_2 test copy (test_throwing_knives' level: a guard placed ~2.85 m from 47 in the open), "invisible 1", giveall,
muted, lockstep. [Throw] TapMs 150, ChargeMs 2000, MinCm 100, MaxCm 750. One knife (quick key 1), 47 turned to face
the guard. Each case runs in a fresh game:
1. reach: G held 2 s (the arc reaches him at chest height) -> the flight hits the guard (dbg[59] +1, victim = the
   guard, zone head/torso), he dies, the knife lies within 200 cm of him.
2. short: G held 0.2 s (the arc lands ~1.6 m out, short of him) -> no character hit, he lives, the knife lies short
   of him (closer to 47 than he is).
3. miss: G held 2 s, the throw turned off to the side (test export c47menu_throw_test_lat 150 at 3 m) -> no hit, he
   lives, the knife lies more than 100 cm from him. A screenshot is taken on the first frame the knife is in the air
   (60 cm or more above the floor, 120 cm or more out from 47): test-results/knife_flight_midair.png.
4. wall: the nearest wall 2.5-9 m away (test export c47menu_throw_test_scan, game thread), 47 faces it, G held 2 s
   -> the flight stops at the scene (dbg[60] +1), no character hit, the knife rests no further than the wall
   (+30 cm) and within 250 cm of it.
Sound ([Throw] Sound=1): reach asks for Impact_Flesh at the hit, miss for Impact_Metal at the landing (c47menu_tsnd;
a muted headless run has no sound manager, so it shows the call, not the sound; --sound runs with Sound.dll -
AUDIBLE, only with the owner's OK at that moment - and then needs 'played' +1). --case=reach|short|miss|wall runs one. --stock: KnifeFlight=0 -> expected FAIL (the stage 2 instant targeting).
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from headless import u32
import numpy as np
from test_throwing_knives import build_level

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "knife_flight_plugins")
MUTATE = [("ini", "c47menu", "Throw", "KnifeFlight", "0")]   # tests/mutate.py: throw_any.rs (= its --stock; batch 6 notes)
SHOT = os.path.join(TOOLS, "test-results", "knife_flight_midair.png")
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nTapMs=150\nChargeMs=2000\nMinCm=100\nMaxCm=750\nAnim=1\nKnifeFlight=%d\n" % (0 if stock else 1)
                + "".join(x[6:] + "\n" for x in sys.argv if x.startswith("--ini="))
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    cases = [a[7:] for a in sys.argv if a.startswith("--case=")] or ["reach", "short", "miss", "wall", "late"]
    try:
        for case in cases:
            print("== case", case)
            g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=180,
                              sound="--sound" in sys.argv)   # --sound: AUDIBLE, only with the owner's OK at that moment
            try:
                from test_saves_items import world
                def exp(name, n):
                    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                    base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\x00")))
                    return struct.unpack("<%dI" % n, g.p.read(base, 4 * n)) if base else (0,) * n
                ta = lambda: exp("c47menu_throw", 64)
                fl = lambda b: struct.unpack("<f", struct.pack("<I", b))[0]
                in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
                dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
                g.advance(2); g.press("esc"); g.advance(1)
                # quick key 1 sometimes does nothing while several games run (seen 2026-12-08 under 7 games): keep trying
                for k in range(14):
                    if in_hand(): break
                    if k == 7: g.press("esc"); g.advance(1.0)
                    g.press("one"); g.advance(1.5)
                print("knife in hand: %#x%s" % (in_hand(), "" if in_hand() else "  <- SETUP FAILED (quick key), not a flight result"))
                h = np.array(g.hero_pos())
                others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
                guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
                act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
                p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
                off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
                def heading_err(to):
                    # judged by the facing the throw itself uses (hero +0x8c4 row 0 = -forward; the walking direction
                    # differs from it by a few degrees: 25-30 cm off at 2.85 m in the first runs)
                    hp = np.array(g.hero_pos()); gp = np.array(to); hb = g.hero()
                    fx, fz = -struct.unpack("<f", g.p.read(hb + 0x8c4, 4))[0], -struct.unpack("<f", g.p.read(hb + 0x8cc, 4))[0]
                    want = math.degrees(math.atan2(gp[2] - hp[2], gp[0] - hp[0]))
                    return (want - math.degrees(math.atan2(fz, fx)) + 180) % 360 - 180
                def face(to, tol=0.6):
                    # adaptive gain: playtest 020's ship (7+ games at once) left the wall case 23.8 deg off after 60
                    # tries with a fixed 4 px/deg, so the knife flew past the wall into the open. Shrink the gain when a
                    # turn overshoots or does nothing useful, grow it back when it works.
                    k = 4.0
                    for _ in range(90):
                        e = heading_err(to)
                        if abs(e) < tol: break
                        act(); g.turn(-e * k, 0, steps=max(1, int(abs(e * k) // 40))); g.step(4)
                        e2 = heading_err(to)
                        if abs(e2) > abs(e): g.turn(e * k * 2, 0); g.step(4); k = max(0.5, k * 0.5)
                        elif abs(e2) > abs(e) * 0.8: k = min(8.0, k * 1.5) if (e2 > 0) == (e > 0) else max(0.5, k * 0.5)
                    return heading_err(to)
                hz = lambda a, b: float(np.linalg.norm((np.array(a) - np.array(b))[[0, 2]]))
                s_kind = lambda o, k: o["snd"][1] == k and o["snd"][2] + o["snd"][3] >= 1   # muted: no manager, else played
                def throw(hold_s, to, lat=0, shot=False):
                    if to is None:                              # a guard who may move: face him again until he stands
                        for _ in range(4):
                            to = g.char_pos(guard); e = face(to)
                            if hz(g.char_pos(guard), to) < 5: break
                    e = face(to)
                    if abs(e) > 2: act(); g.advance(0.5); e = face(to)
                    if abs(e) > 2: print("   <- SETUP FAILED: 47 never faced the aim (%.1f deg off), not a flight result" % e)
                    res["%s: 47 faced the aim within 2 deg (setup)" % case] = abs(e) <= 2
                    if lat: g.plugin_call(asi, "c47menu_throw_test_lat", (lat,))
                    before = [p for m, p in world(g) if "knife" in m.lower()]
                    a = ta(); s0 = exp("c47menu_tsnd", 8); hp = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
                    if callable(hold_s): hold_s = hold_s(hz(to, hp))
                    print("   hold %.2f s" % hold_s)
                    g.hold("g", hold_s)
                    track, shot_at = [], None
                    for _ in range(90):                     # 3 s, every frame
                        g.step(1)
                        ks = [p for m, p in world(g) if "knife" in m.lower()
                              and not any(float(np.linalg.norm(p - q)) < 5 for q in before)]
                        if not ks: continue
                        track.append(ks[0])
                        if shot and shot_at is None and ks[0][1] - hp[1] >= 60 and hz(ks[0], hp) >= 120:
                            g.shot(SHOT); shot_at = (round(hz(ks[0], hp)), round(float(ks[0][1] - hp[1])))
                    g.advance(1.0)
                    b = ta(); s1 = exp("c47menu_tsnd", 8)
                    rest = track[-1] if track else None
                    out = dict(err=e, flights=b[58] - a[58], hits=b[59] - a[59], scene=b[60] - a[60], victim=b[18],
                               zone=b[19], up=b[61], side=b[62], frames=b[63], old_target=b[18] if b[1] - a[1] else 0,
                               kills=b[23] - a[23], limbs=b[24] - a[24], die=b[31] - a[31], engine=b[38] - a[38],
                               throws=b[1] - a[1], samples=len(track), shot_at=shot_at,
                               rest=None if rest is None else np.round(rest).tolist(),
                               rest_guard=None if rest is None else round(hz(rest, gp)),
                               rest_47=None if rest is None else round(hz(rest, hp)), guard_47=round(hz(gp, hp)),
                               top=round(max((float(p[1] - hp[1]) for p in track), default=-1)),
                               # impact sound: tries, kind (1 metal 4 flesh), muted (no sound manager), played
                               snd=(s1[0] - s0[0], s1[4], s1[1] - s0[1], s1[3] - s0[3]))
                    if track:                                   # diagnosis: each sample's (along, side, height) on the 47 -> guard line
                        u = (gp - hp)[[0, 2]]; u = u / np.linalg.norm(u)
                        print("   track (along, side, up):", [(round(float(np.dot((q - hp)[[0, 2]], u))), round(float(u[0] * (q - hp)[2] - u[1] * (q - hp)[0])), round(float(q[1] - hp[1]))) for q in track[:14]])
                        print("   guard (along, side): (%d, %d), facing at release %s" % (round(float(np.dot((gp - hp)[[0, 2]], u))), round(float(u[0] * (gp - hp)[2] - u[1] * (gp - hp)[0])), round(heading_err(gp), 1)))
                    if out["hits"] == 0: out["victim"] = out["zone"] = 0
                    print("   %s" % out)
                    print("   kf diag (segments, scene hits, last hit cm, last seg cm, why, closest pass cm, its height):", exp("c47menu_kf", 7))
                    return out
                gp = g.char_pos(guard)
                if case == "reach":
                    o = throw(float(next((a[7:] for a in sys.argv if a.startswith("--hold=")), "1.0")), gp)
                    for _ in range(6):
                        if dead(guard): break
                        g.advance(0.5)
                    print("   guard dead %s (engine kills +%d, Die fallbacks +%d)" % (dead(guard), o["engine"], o["die"]))
                    res["reach: one flight, it hits the guard"] = o["flights"] == 1 and o["hits"] == 1 and o["victim"] == guard
                    res["reach: head / torso -> the knife kill, he dies"] = o["zone"] == 1 and o["kills"] == 1 and dead(guard)
                    res["reach: the impact sound asked for, flesh"] = o["snd"][0] >= 1 and s_kind(o, 4)
                    res["reach: the knife lies by him (200 cm)"] = o["rest_guard"] is not None and o["rest_guard"] < 200
                elif case == "late":
                    # the engine's own knife kill through a flight: C1_2's characters sit in the limo state
                    # C1_2_BlueBase.sLeaveCar for the first ~30-40 s and their script drops every hit there (the Die
                    # fallback then kills: bm-throw-log.md 2026-12-08), so wait it out and throw at someone standing still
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
                             and 150 < hz(g.char_pos(t), h) < 2500]
                    guard = min(still, key=lambda t: hz(g.char_pos(t), h))
                    for _ in range(40):                     # walk up to ~2.9 m from him
                        dd = hz(g.char_pos(guard), g.hero_pos())
                        if dd < 300: break
                        face(g.char_pos(guard), 3); g.hold("forward", 0.2 if dd > 500 else 0.1)
                    print("   late: target in %s, %.0f cm" % (state(guard), hz(g.char_pos(guard), g.hero_pos())))
                    # range ~1.5 x his distance (reach: range 425 cm passed a man 2.86 m out at chest height); MinCm 100,
                    # MaxCm 750 over ChargeMs 2 s
                    o = throw(lambda dd: min(2.0, max(0.2, (1.5 * dd - 100) / 650 * 2)), None)
                    for _ in range(6):
                        if dead(guard): break
                        g.advance(0.5)
                    print("   late: dead %s, now in %s" % (dead(guard), state(guard)))
                    res["late: the flight hits him in the head / torso"] = o["hits"] == 1 and o["victim"] == guard and o["zone"] == 1
                    res["late: the engine's own kill (no fallback), he dies"] = o["engine"] == 1 and o["die"] == 0 and dead(guard)
                elif case == "short":
                    o = throw(0.2, gp)
                    g.advance(1.0)
                    res["short: no one hit"] = o["hits"] == 0 and o["kills"] + o["limbs"] == 0 and o["flights"] == 1
                    res["short: he lives"] = not dead(guard)
                    res["short: the knife lies short of him"] = o["rest_47"] is not None and o["rest_47"] < o["guard_47"] - 40
                elif case == "miss":
                    o = throw(2.0, gp, lat=150, shot=True)
                    g.advance(1.0)
                    res["miss: no one hit"] = o["hits"] == 0 and o["kills"] + o["limbs"] == 0 and o["flights"] == 1
                    res["miss: he lives"] = not dead(guard)
                    res["miss: the landing sound asked for, metal"] = o["snd"][0] >= 1 and s_kind(o, 1)
                    res["miss: the knife lies away from him (100 cm)"] = o["rest_guard"] is not None and o["rest_guard"] > 100
                    res["miss: a screenshot with the knife in mid-air"] = o["shot_at"] is not None and os.path.exists(SHOT)
                else:
                    g.plugin_call(asi, "c47menu_throw_test_scan"); g.step(2)
                    sc = [fl(x) for x in exp("c47menu_throw_scan", 4)]
                    print("   wall scan: %s" % [round(v) for v in sc])
                    if sc[0] != 2 or sc[3] <= 0:
                        res["wall: a wall found nearby"] = False
                    else:
                        wall = [sc[1], 0.0, sc[2]]
                        o = throw(2.0, wall)
                        hp = np.array(g.hero_pos())
                        res["wall: the flight stops at the scene, no one hit"] = o["flights"] == 1 and o["scene"] == 1 and o["hits"] == 0
                        res["wall: the knife rests at the wall, not beyond it"] = (o["rest"] is not None and o["rest_47"] <= sc[3] + 30
                                                                                and hz(o["rest"], wall) < 250)
                res["alive (%s)" % case] = g.alive()
            finally:
                g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= sum({"reach": 5, "short": 4, "miss": 6, "wall": 3, "late": 3}[c] for c in cases)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
