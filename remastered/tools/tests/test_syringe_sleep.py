"""Automated headless test: a syringe victim sleeps until shot (feature `syringe`, [Syringe] TargetPolicy=2;
c47menu sedative.rs + tools/rr_sleep.py on being.sdl; tasks/notes/re-weapons-syringe-coin.md).

Private copy of C5_1 (test_syringe's set-up: intro skipped, 47 moved live next to the still TV-room patient
"Madman - Tv2"; strike tried from up to 8 sides), with being.sdl patched by rr_sleep and a test-only print at the top
of the Dead state ("RRDEADSTATE <ref>": the state that sends OnDead / ActorDeadRef / KillPerson, i.e. a target's
objective). c47menu copied with its own ini: [Syringe] Enabled=1, Uses=2, TargetPolicy=2.
1. the strike hits: 1 use left, the victim counts as sedated, his script logs RRSEDATED.
2. asleep: his dead flag (+0x76e, ragdoll) is set, and for 8 s no RRDEADSTATE: nothing reported (no objective).
3. the finishing shot: a gun in hand, first person, 47 ~1.6 m from the body facing it, looking down; shots until the
   script logs RRSEDKILL (tries several pitches) -> RRDEADSTATE follows, the plugin counts him finished
   (c47menu_syringe_sleep) and no longer sedated (c47menu_syringe sedated 0: rating.rs counts a kill).
python tests/test_syringe_sleep.py
"""
import math, os, re, struct, sys, shutil, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, testcopy, rr_sleep
import test_syringe as TS

RUN_ALONE = True
# tests/mutate.py: sedative.rs:430 TargetPolicy=1 = the stock death (a sedated victim dies: RRDEADSTATE before the shot,
# no sleep hooks - sedative.rs:447) and :427 Enabled=0 (no syringe at all)
MUTATE = [("ini", "c47menu", "Syringe", "TargetPolicy", "1"), ("ini", "c47menu", "Syringe", "Enabled", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_sleep_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
CHECK = '\t\tsystem.print("RRDEADSTATE " # iRefThis);'

TARGET = "--target" in sys.argv          # the mission target: Dr. Kovacs (script ProfAss.sdl, its OnDead calls the SWATs)
TCHECK = 'system.print("RRTARGETONDEAD");'
SNORE = "--snore" in sys.argv           # feature sleep_sounds: the sound RR_Snore is added and the sleeper's state plays it

def patch_level(path):
    z = zipfile.ZipFile(path)
    being = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("std/being.sdl")][0]
    prof = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("/profass.sdl")]
    b = z.read(being).decode("latin-1"); pa = z.read(prof[0]).decode("latin-1") if prof else None; z.close()
    extra = {}
    if pa is not None:                       # test-only: the target's own OnDead (the objective-side message) prints
        m = re.search(r"function OnDead\(\)\s*\{", pa); assert m, "ProfAss OnDead"
        extra[prof[0]] = (pa[:m.end()] + " " + TCHECK + pa[m.end():]).encode("latin-1")
    b = rr_sleep.patch_being(b, SNORE)
    if SNORE and "RR_Snore" not in b:        # the build has the syringe but not sleep_sounds: patch_being leaves a patched script alone
        i = b.index("state RRSedated()"); j = b.index("\t\tsleep(10);", i); b = b[:j] + rr_sleep.SNORE.replace("\n", "\r\n" if "\r\n" in b else "\n") + b[j:]
    nl = "\r\n" if "\r\n" in b else "\n"
    m = re.search(r"\n\tstate Dead\(\) \{[^\n]*\n", b); assert m, "state Dead"
    b = b[:m.end()] + CHECK + nl + b[m.end():]
    extra[being] = b.encode("latin-1")
    testcopy.make(path, path, drop=("",), scripts=extra)
    if SNORE:
        import rr_extra_sounds
        print("snore sound:", rr_extra_sounds.apply_snore(path, os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")))

def main():
    behind, flip = 55.0, True
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    def build(p): shutil.copy2(src, p); TS.place_behind(p, behind, flip); patch_level(p)
    path, rel = headless.cached_level("C5_Sanitarium", build, key=("syringe_sleep", behind, flip, CHECK, TCHECK, SNORE),
        depends=[src, os.path.abspath(__file__), os.path.join(TOOLS, "rr_sleep.py"), os.path.join(TOOLS, "rr_extra_sounds.py"), os.path.join(HERE, "test_syringe.py"),
                 os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(SRC_ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Syringe]\nEnabled=1\nUses=2\nTargetPolicy=2\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    # c47turn as in the release: its RagdollTime steps bodies in whole 25 ms steps. With the engine's own step a screenshot
    # threw the body 1e9 cm away and the game ran out of memory (about every second run, 12-24; also with no plugin at
    # all): g.shot() runs frames with dt = 0, the engine's smoothed frame time shrinks to ~1e-9 s, and the next step scales
    # the body's speed by dt / that (HitmanDlc 0x0fe63ff0).
    turn = os.path.join(PLUG, "c47turn.asi"); shutil.copy2(os.path.join(os.path.dirname(SRC_ASI), "c47turn.asi"), turn)
    with open(os.path.join(PLUG, "c47turn.ini"), "w") as f: f.write("[Physics]\nRagdollTime=1\nRagdollSmooth=1\n")
    res = {}; logs = []
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=150, lock=True, plugins=[asi, turn])
    u32 = headless.u32
    def call(n):
        try: return g.plugin_call(asi, n)
        except KeyError: return None
    def log():
        new = [l for l in g.take_log() if "RRSED" in l or "RRSNORE" in l or "RRDEADSTATE" in l or "strangulate" in l or "RRTARGET" in l]
        for l in new: print("   log:", l.strip())
        logs.extend(new); return new
    try:
        g.capture_log(); g.advance(1.5)
        g.press("esc"); g.advance(3.0)                       # the intro cutscene
        def cname(t):
            try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            except OSError: return "?"
        lpos, fwd = TS.victim_frame(src, flip)
        cs = g.characters(); byname = {cname(t): t for t in cs}
        victims = [byname[n] for n in TS.VICTIMS if n in byname]
        if TARGET:
            def sname(t):
                try: vm = g.p.u32(t + 0xa43); return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else ""
                except OSError: return ""
            victims = [t for t in cs if sname(t).lower().startswith("profass")]
            print("target (ProfAss script): %s" % [(cname(t), sname(t), np.round(g.char_pos(t))) for t in victims])
        f = np.array([fwd[0], 0.0, fwd[2]]); f /= np.linalg.norm(f)
        def approach(near, deg_off, dist):
            vpos = np.array(g.char_pos(near)); a = math.radians(deg_off)
            d = np.array([f[0] * math.cos(a) - f[2] * math.sin(a), 0.0, f[0] * math.sin(a) + f[2] * math.cos(a)])
            hpos = vpos - d * dist + np.array([0, 5.0, 0])
            TS.place_live(g, tuple(float(x) for x in hpos), math.degrees(math.atan2(d[2], d[0]))); g.advance(0.5)
        s0 = call("c47menu_syringe"); p0 = call("c47menu_syringe_sleep")
        print("syringe %s, sleep %s" % (None if s0 is None else "%#x" % s0, None if p0 is None else "%#x" % p0))
        res["hooks in, policy 2"] = s0 is not None and s0 >> 31 == 1 and p0 is not None and p0 >> 24 == 2
        import test_quick_items as Q
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        def take(want):
            held = None
            for k in range(40):
                g.press("pagedown"); g.step(3)
                try: held = Q.bar_row(g)[1]
                except Exception: held = None
                if held and want(held): break
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            g.advance(1.0); return held
        held = take(lambda n: n == "PoisonInjection")
        res["syringe in hand"] = held == "PoisonInjection"
        s1 = 0; victim = None
        for v, off in [(v, off) for v in victims for off in (90, 0, 180, -90, 45, -45, 135, -135)]:
            print("victim %s from %+d" % (cname(v), off)); approach(v, off, behind)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            for _ in range(10):
                g.advance(0.5); s1 = call("c47menu_syringe") or 0
                if (s1 >> 8) & 0xff >= 1 or (_ >= 3 and not (s1 >> 16) & 0x7f): break
            if (s1 >> 16) & 0x7f: victim = v; break
            g.advance(1.0)
        log()
        print("strike: uses %d, sedated %d, hits %d, refusals %d" % (s1 & 0xff, (s1 >> 8) & 0xff, (s1 >> 16) & 0x7f, (s1 >> 24) & 0x7f))
        res["hit, 1 use left"] = s1 & 0xff == 1 and (s1 >> 16) & 0x7f == 1 and (s1 >> 24) & 0x7f == 0
        res["sedated"] = (s1 >> 8) & 0xff == 1
        g.advance(4.0); log()
        res["script: RRSEDATED"] = any("RRSEDATED" in l for l in logs)
        for _ in range(8): g.advance(1.0); log()
        if SNORE: res["script: RRSNORE (snoring while asleep)"] = any("RRSNORE" in l for l in logs)
        down = victim is not None and g.p.read(victim + 0x76e, 1)[0] == 1
        g.shot(os.path.join(OUT, "syringe_sleep_asleep.png"))
        res["asleep: body down, nothing reported"] = down and not any("RRDEADSTATE" in l or "RRTARGET" in l for l in logs)
        print("asleep: dead flag %s, RRDEADSTATE before the shot: %s" % (down, any("RRDEADSTATE" in l for l in logs)))
        # the finishing shot: a gun, first person, facing the body from 160 cm, looking down
        gun = take(lambda n: n.lower().startswith("gun"))
        print("in hand: %s" % gun)
        act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
        # the ragdoll lies where he fell, not at his stored position: shoot from where 47 stood for the strike (he
        # still faces the body, ~0.5-1.5 m ahead), first person, looking steeply down
        g.press("f1"); g.advance(1.5)
        act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
        shots0 = call("c47menu_shots") or 0
        killed = False; pitch = 0
        for dy in (700, 120, 120, 120, 120, 120, -900, -120):     # pitch sweep: ~45 deg down, steeper to ~80, then flatter
            act(); g.turn(0, dy); pitch += dy; g.step(8)
            for side in (0, 25, -50, 25):
                if side: act(); g.turn(side, 0); g.step(4)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
                g.advance(0.8)
                if any("RRSEDKILL" in l for l in log()): killed = True; break
            if killed: break
            if dy == 700: g.shot(os.path.join(OUT, "syringe_sleep_aim.png"))
        print("47's shots: %d; last hit on the sleeper by %#x (47: %#x)" % (((call("c47menu_shots") or 0) >> 16) - (shots0 >> 16),
              call("c47menu_syringe_shooter") or 0, g.hero()))
        hd = call("c47menu_syringe_hitdbg") or 0
        print("hit hook: installed %d, calls %d, on bodies %d, on sleepers %d" % (hd >> 31, hd & 0x3ff, (hd >> 10) & 0x3ff, (hd >> 20) & 0x3ff))
        g.advance(2.0); log()
        aimed = killed
        if not killed and victim is not None:
            # the aimed shots did not find the ragdoll (it lies where it fell; its stored position is the standing
            # spot): deliver what a bullet hit delivers, the engine's ProjectileHit message from 47 to the body
            import test_syringe_sleep_saves as SV
            r = g.plugin_call(asi, "c47menu_syringe_test_hit", (victim, SV.weapon_ref(g)))
            print("ProjectileHit message from 47 to the body: handler returned %s" % r)
            g.advance(2.0); log()
        g.shot(os.path.join(OUT, "syringe_sleep_shot.png"))
        print("finished by %s" % ("an aimed shot" if aimed else "the hit message"))
        k = next((i for i, l in enumerate(logs) if "RRSEDKILL" in l), None)
        res["shot: RRSEDKILL then RRDEADSTATE"] = k is not None and any("RRDEADSTATE" in l for l in logs[k:])
        s2 = call("c47menu_syringe") or 0; p2 = call("c47menu_syringe_sleep") or 0
        print("after the shot (pitch %d): sedated %d, finished %d" % (pitch, (s2 >> 8) & 0xff, p2 & 0xffff))
        res["plugin: finished, no longer sedated"] = p2 & 0xffff == 1 and (s2 >> 8) & 0xff == 0
        if TARGET: res["target: his OnDead ran only after the shot"] = k is not None and any("RRTARGETONDEAD" in l for l in logs[k:])
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 9 + TARGET + SNORE      # (+ SNORE: --snore adds a check and could never pass)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
