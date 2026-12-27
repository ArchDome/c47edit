"""Automated headless test: a thrown knife's chest hit kills an IDLE guard the engine's way, as it does an active one
(c47menu throw_any.rs send_hit, [Throw] WakeIdle; tasks/notes/knife-idle-kill.md).

C1_2 test copy (test_throwing_knives' level), "invisible 1", giveall, muted, lockstep, [Throw] Enabled=1, KnifeFlight=0
(test_throw_hits' setup: aim at release). Each case in a fresh game:
1. idle: right after the start; the nearest character still sits in C1_2's limo state C1_2_BlueBase.sLeaveCar, whose
   empty UnknownEvent drops SE_ProjectileHit (bm-throw-log.md 2026-12-08).
2. active: after every character left sLeaveCar (test_throw_hits --case=late), a standing character ~3 m off.
Both: the hit is a chest hit, he dies at once (no Die fallback), his body becomes a ragdoll, his script reaches
being.sdl's Dead state (kill credit: the rr_stats kill scene ints RR_StKGrd + RR_StKCiv + RR_StKTgt +1, then
SleepForEver).
--stock: WakeIdle=0 -> the idle case gets the old Die fallback (no ragdoll, no kill credit): expected FAIL.
--case=idle|active runs one.
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from headless import u32
import numpy as np
from test_throwing_knives import build_level
from test_syringe_sleep_saves import scene_int
from test_saves_ragdoll import particles

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "knife_idle_kill_plugins")
MUTATE = [("ini", "c47menu", "Throw", "WakeIdle", "0")]   # tests/mutate.py: throw_any.rs (= its --stock; batch 6 notes)
for k, v in {"one": (0x31, 0x02), "g": (0x47, 0x22)}.items():
    headless.Game.KEYS.setdefault(k, v)
KILLS = ("RR_StKGrd", "RR_StKCiv", "RR_StKTgt")

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nTapMs=150\nChargeMs=2000\nMinCm=100\nMaxCm=1500\nAnim=1\nDieMs=300\nKnifeFlight=0\n"
                "WakeIdle=%d\nChestCm=60\nLegPct=99\n" % (0 if stock else 1)
                + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick1Key=49\nQuick1=CloseCombatKnife*\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    cases = [a[7:] for a in sys.argv if a.startswith("--case=")] or ["idle", "active"]
    try:
        for case in cases:
            print("== case", case)
            g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1", "giveall"], plugins=[asi], timeout=240)
            try:
                def ta():
                    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                    base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_throw\x00")))
                    return struct.unpack("<68I", g.p.read(base, 272)) if base else (0,) * 68
                in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
                dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
                def state(t):
                    try:
                        vm = g.p.u32(t + 0xa43); return g.p.read(g.p.u32(vm + 0xb9), 96).split(b"\0")[0].decode("latin1")
                    except OSError: return ""
                kills = lambda: sum(scene_int(g, n) for n in KILLS)
                dist = lambda t: float(np.linalg.norm((np.array(g.char_pos(t)) - np.array(g.hero_pos()))[[0, 2]]))
                g.advance(2); g.press("esc"); g.advance(1)
                for _ in range(6):
                    if in_hand(): break
                    g.press("one"); g.advance(1.5)
                print("knife in hand: %#x" % in_hand())
                # turning (test_throw_hits): the hero's yaw offset from his walking direction, then mouse turns
                act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
                p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
                off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
                def heading_err(t):
                    h = np.array(g.hero_pos()); gp = np.array(g.char_pos(t))
                    want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
                    return (want - (g.hero_yaw() + off) + 180) % 360 - 180
                def face(t):
                    for _ in range(40):
                        e = heading_err(t)
                        if abs(e) < 2: break
                        act(); g.turn(-e * 4, 0); g.step(4)
                        if abs(heading_err(t)) > abs(e): g.turn(e * 8, 0); g.step(4)
                    return heading_err(t)
                h = np.array(g.hero_pos())
                if case == "idle":
                    others = [t for t in g.characters() if not dead(t) and dist(t) > 100]
                    guard = min(others, key=dist)
                else:
                    for _ in range(50):
                        if not any(state(t).endswith("sLeaveCar") for t in g.characters() if not dead(t)): break
                        g.advance(3.0)
                    g.advance(6.0)
                    h = np.array(g.hero_pos())
                    pp = {t: np.array(g.char_pos(t)) for t in g.characters() if not dead(t)}
                    g.advance(2.0)
                    still = [t for t in pp if not dead(t) and float(np.linalg.norm(np.array(g.char_pos(t)) - pp[t])) < 10
                             and 150 < dist(t) < 2500]
                    guard = min(still, key=dist)
                    for _ in range(40):                     # walk up to ~3 m from him
                        if dist(guard) < 330: break
                        face(guard); g.hold("forward", 0.2 if dist(guard) > 500 else 0.1)
                st0 = state(guard)
                e = face(guard)
                a = ta(); k0 = kills()
                print("%s: target %#x in %s, %.0f cm, heading err %.1f; kill scene ints %d" % (case, guard, st0, dist(guard), e, k0))
                g.hold("g", 2.0)
                for _ in range(8):
                    if dead(guard): break
                    g.advance(0.5)
                g.advance(4.0)                              # Strangulated waits for the death clip, then Killed / Dead
                b = ta()
                pts = particles(g, guard)
                k1 = kills()
                print("%s: throws +%d, target ok %s, zone %d; engine kills +%d, swallowed +%d, woken +%d (engine kill +%d),"
                      " Die fallbacks +%d; dead %s; ragdoll particles %s; kill scene ints +%d; now in %s"
                      % (case, b[1] - a[1], b[18] == guard, b[19], b[38] - a[38], b[39] - a[39], b[64] - a[64], b[65] - a[65],
                         b[31] - a[31], dead(guard), None if pts is None else len(pts), k1 - k0, state(guard)))
                if case == "idle":
                    res["idle: the target sat in the limo state (swallows events)"] = st0.endswith("sLeaveCar")
                res["%s: a chest hit on him" % case] = b[1] - a[1] == 1 and b[18] == guard and b[19] == 1
                res["%s: the engine's instant death (no Die fallback), he dies" % case] = dead(guard) and b[31] - a[31] == 0 \
                    and (b[38] - a[38]) + (b[65] - a[65]) == 1
                res["%s: a ragdoll" % case] = pts is not None and len(pts) > 0 and bool(np.all(np.isfinite(pts)))
                res["%s: kill credit (being.sdl Dead state: kill scene int +1)" % case] = k1 - k0 == 1
                g.shot(os.path.join(TOOLS, "test-results", "knife_idle_kill_%s.png" % case))
                res["alive (%s)" % case] = g.alive()
            finally:
                g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) == sum({"idle": 6, "active": 5}[c] for c in cases)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
