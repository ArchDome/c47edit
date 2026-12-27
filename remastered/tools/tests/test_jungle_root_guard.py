"""Automated test: a C4_1 soldier who loses 47 behind a tree root a few metres away closes in (tools/rr_close_hunt.py;
Q32, tasks/notes/sw-jungle.md).

Owner, playtest 041 (12:23, snapshots 006-007): "a guard behind a tree root does nothing at all". Patrol_03_Solder_02
at (4929, 0, 25303), 47 at (4805, 14, 25538): 2.7 m apart with a root between. Stock Guard.sdl: the root cuts his
sight -> HuntTarget -> (aiming, 47 within 4 m) SlowApproachAiming -> the walk to the last seen spot has no path in the
jungle -> Stand_Tense 10 s -> StandDown, never closer, no shot (rr_close_hunt.py docstring).

Live (headless, muted, no god; a private copy of the TEST install's C4_1 (the full build); the plugin with the
playtest's [Hunt] (Level=C4_1, its c47hunt.ini), [Npc] Collide=1, Suspicion=1):
  The guard is put at his snapshot spot; 47 stands 6 m in his view until he attacks (AttackTarget), then 47 is put
  2.7 m from him behind the root (the snapshot spot) and stands still for 12 s (health restored first). Judged:
    he lost sight there (HuntTarget / SlowApproachAiming: else it isn't the case under test), and
    he reacts: closes in to within 150 cm of 47, or attacks him again (AttackTarget after the hunt, or 47 hurt).
  Prints his closest distance, moves, states. --angles=0,90,120 adds spots round the same root (reported only: in one
  game the guard is often walking back to his post by then and doesn't re-attack from 6 m - the 2026-12-22 run).
`--stock`: the same copy with rr_close_hunt taken out (stock SlowApproachAiming) - expected FAIL.
"""
import math, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy
import detection_rig as R
import rr_close_hunt as CH
import rr_hunt_ai as H

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
GUARD_NAME = "Patrol_03_Solder_02"
GUARD = (4929.3, 0.0, 25303.0)
HERO = (4805.2, 14.0, 25538.4)
ANGLES = (0,)                    # --angles=0,90,120: more spots round the same root (reported, not judged)
for _a in sys.argv[1:]:
    if _a.startswith("--angles="): ANGLES = tuple(int(v) for v in _a[9:].split(","))
RAD = 270.0
WATCH = 12.0
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def make_level(path):
    src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    zf = zipfile.ZipFile(src); cur = {}
    for n in zf.namelist():
        if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl":
            t = zf.read(n).decode("latin-1")
            check("the TEST install's C4_1 Guard.sdl has the close hunt", CH.MARK in t)
            if STOCK:
                r = CH.unpatch(t); check("close hunt taken out (--stock)", r is not None)
                if r: cur[n] = r.encode("latin-1")
    zf.close()
    if cur: testcopy.make(src, path, scripts=cur)
    else: shutil.copy2(src, path)

def plugin():
    asi = R.plugin_dir("rootguard", {"Level": "C4_1"})
    d = os.path.dirname(asi)
    with open(os.path.join(d, "c47menu.ini"), "a") as f:
        f.write("[Npc]\nCollide=1\n[Hunt]\nEnabled=1\nAllies=3\nAsk=10\nJoinCm=4000\nFlankCm=1200\nSearchS=30\nMaxS=90\n"
                "SenseCm=800\nRunSenseCm=2000\nLoseCm=5000\nRadiusCm=600\nChaseDirect=1\nLevel=C4_1\n")
    with open(os.path.join(d, "c47hunt.ini"), "w") as f:
        f.write(H.ini_text(True, os.path.join(C47, "Hitman Codename 47 GOG FRESH"), ("C4_1",)))
    return asi

def live():
    path, rel = headless.private_level("C4_ColombianRainForest"); asi = plugin()
    make_level(path)
    g = None
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=[], lock=True, timeout=180, plugins=[asi])
        a_sus = R.sym(g, asi, "c47menu_sus"); sus = lambda: struct.unpack("<16I", g.p.read(a_sus, 64))
        def put(t, pos):
            bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)
        hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        sethp = lambda v: g.p.write(g.hero() + 0x3024, struct.pack("<i", v))
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        G = R.chars_by_name(g).get(GUARD_NAME)
        if not G: check("%s found" % GUARD_NAME, False); return
        a0 = math.degrees(math.atan2(HERO[2] - GUARD[2], HERO[0] - GUARD[0]))
        g.capture_log()
        res = {}
        for da in ANGLES:
            a = a0 + da
            # up to 6 starts of 3 s: he is on patrol (WalkToWayPoint) and may turn away before his meter is full
            # (12-24: one start of 6 s, he walked on and never attacked)
            for n in range(6):
                s0 = sus()
                put(G, GUARD); g.step(2); sethp(150)
                fx, fz = R.view_dir(g, G)
                R.place(g, (GUARD[0] + fx * 600, 60.0, GUARD[2] + fz * 600), math.degrees(math.atan2(-fz, -fx)))
                for _ in range(30):
                    g.step(3)
                    if "AttackTarget" in R.state(g, G): break
                if "AttackTarget" in R.state(g, G): break
                gp = g.char_pos(G); vx, vz = R.view_dir(g, G); h = g.hero_pos(); dd = R.hdist(gp, h) or 1.0
                print("  %+4d: start %d: %s, 47 %.0f cm away, %.0f deg off his view, height %+.0f; records held %d, passed %d + %d, meter %.2f" % (da, n + 1, R.state(g, G), dd,
                      math.degrees(math.acos(max(-1.0, min(1.0, ((h[0] - gp[0]) * vx + (h[2] - gp[2]) * vz) / dd)))), h[1] - gp[1],
                      *[sus()[i] - s0[i] for i in (1, 2, 3)], sus()[4] / 1000.0))
            if "AttackTarget" not in R.state(g, G):
                print("  %+4d: he never attacked from 6 m (%s), skipped" % (da, R.state(g, G))); continue
            spot = (GUARD[0] + RAD * math.cos(math.radians(a)), 80.0, GUARD[2] + RAD * math.sin(math.radians(a)))
            R.place(g, spot, a + 180); g.take_log(); sethp(150)
            t0 = g.time(); h0 = hp(); seq = []; last = None; hunted = reattack = False; closest = 1e9; moved = 0.0
            gp0 = g.char_pos(G); close_log = 0
            while g.time() - t0 < WATCH:
                g.step(3)
                st = R.state(g, G).split(".")[-1]
                if st != last: seq.append("%.1f:%s" % (g.time() - t0, st)); last = st
                if st in ("HuntTarget", "SlowApproachAiming"): hunted = True
                elif hunted and ("AttackTarget" in R.state(g, G) or st.startswith("Dist")): reattack = True
                gp, hpos = g.char_pos(G), g.hero_pos()
                closest = min(closest, R.hdist(gp, hpos)); moved = max(moved, R.hdist(gp, gp0))
                for l in g.take_log():
                    if "RRCLOSE direct" in l: close_log += 1
                if hp() <= 0: break
            hurt = h0 - hp()
            reacts = hunted and (closest < 150.0 or reattack or hurt > 0)
            res[da] = (hunted, reacts)
            print("  %+4d: start %.0f cm, closest %.0f cm, moved %.0f cm, 47 hurt %d, re-attack %s, RRCLOSE %d | %s"
                  % (da, R.hdist(gp0, spot), closest, moved, hurt, reattack, close_log, " ".join(seq)[:170]))
            if hp() <= 0: sethp(150)
            R.place(g, (GUARD[0], 3000.0, GUARD[2] + 4000), 0); g.step(45)
        tested = {k: v for k, v in res.items() if v[0]}
        check("the snapshot spot: he lost sight behind the root (the case under test)", tested.get(0) is not None)
        check("the snapshot spot: he closes in / attacks again", tested.get(0, (0, False))[1])
        print("  other spots: %s" % {k: ("reacts" if v[1] else "nothing") for k, v in tested.items() if k != 0})
    finally:
        if g: g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
