"""Automated headless test: noise by stance + heard sounds feeding suspicion (c47menu noise.rs; feature `noise_stance`,
default off; tasks/notes/noise.md).

Own c47menu.ini: [Menu] Suspicion=1 Difficulty=1, [Noise] Enabled=1 with test radii (FootSneak 150, FootWalk 600,
FootRun 1500, Strangle / SilentShot 500,700,900).
  1. hook installed (c47menu_noise [6] = 1, c47menu_noise_rule bit 31).
  2. the rule (c47menu_noise_rule, no staging needed): 47's footstep at 8 m: run heard, walk not, sneak not; at 1 m
     sneak heard; standing never; another character's footstep = stock (2); a silenced shot at 6 m: heard on
     Professional (9 m), not on Easy (5 m); a strangle at 6.5 m on Normal (7 m): heard; a silenced shot on Normal at
     5 m heard, 10 m not; 47's loud shot (default Shot 20 / 25 / 30 m) at 22 m heard on Normal, 27 m not (Pro: heard);
     another character's shot = stock.
  3. live (real route into C1_2, then 47 runs 4 s, walks 4 s, sneaks 4 s): the stub is called (c47menu_noise [0] > 0)
     and, if guards are in range, 47's footsteps were delivered while running ([1]) - informational, it depends on
     where the guards stand; the suspicion rises count ([3]) is printed.
`--stock`: the main checkout's c47menu.asi - expected to FAIL only while main has no noise module (main merged it 2026-12-02).
VERIFY IN GAME by hand (noise.md): whether 47 emits footstep records while sneaking at all.
"""
import os, shutil, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Noise", "Enabled", "0")]    # noise.rs ns_init: no rules, no stub (NS_ON 0); edited in the private PLUG ini
PLUG = os.path.join(TOOLS, "test-results", "noise_plugin")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
INI = ("[Menu]\nSuspicion=1\nSuspicionMeter=1\nDifficulty=1\n"
       "[Noise]\nEnabled=1\nFootCrouch=100\nFootSneak=150\nFootWalk=600\nFootRun=1500\nStrangle=500,700,900\n"
       "SilentShot=500,700,900\nHeardFootstep=80\nHeardShot=1000\nHeardImpact=300\nHeardStrangle=600\nHeardSilentShot=500\n"
       "FootstepGapMs=500\n")
FOOT, STRANGLE, SILENT = 4, 8, 9

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_ASI if stock else tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    asi = os.path.join(PLUG, "c47menu.asi")
    # sound=True: the AI hears only through Sound.dll (its event dispatcher sends Msg_Actor_EventNotify; noise.md).
    # Sound.dll also brings the ASI loader, which would load the install's scripts\c47menu.asi too (BEFORE this copy,
    # which then found the game patched and stayed off): headless skips it (skip_scripts_asi), this copy is the only one.
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi], sound=True)
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    def dbg():                                     # the exported array (GetProcAddress, as test_suspicion's sym)
        if stock: return None
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_noise\0")))
        return struct.unpack("<12I", g.p.read(base, 48)) if base else None
    checks = {}
    try:
        tc.run(g, 1.0)
        r = call("c47menu_noise_rule", FOOT, 800, 1, 4, 1)
        d = dbg()
        print("rule export %r; dbg %r" % (r, d))
        checks["hook installed"] = r is not None and r >> 31 == 1 and d is not None and d[6] == 1
        if r is not None:
            v = lambda *a: call("c47menu_noise_rule", *a) & 0xff
            cases = {
                "run at 8 m heard":            (v(FOOT, 800, 1, 4, 1), 1),
                "walk at 8 m not":             (v(FOOT, 800, 1, 3, 1), 0),
                "walk at 5 m heard":           (v(FOOT, 500, 1, 3, 1), 1),
                "sneak at 8 m not":            (v(FOOT, 800, 1, 2, 1), 0),
                "sneak at 1 m heard":          (v(FOOT, 100, 1, 2, 1), 1),
                "crouch at 1.2 m not":         (v(FOOT, 120, 1, 1, 1), 0),
                "standing never":              (v(FOOT, 10, 1, 0, 1), 0),
                "NPC footstep = stock":        (v(FOOT, 800, 0, 0, 1), 2),
                "silent shot 6 m Pro heard":   (v(SILENT, 600, 1, 0, 2), 1),
                "silent shot 6 m Easy not":    (v(SILENT, 600, 1, 0, 0), 0),
                "strangle 6.5 m Normal heard": (v(STRANGLE, 650, 0, 0, 1), 1),
                "door = stock":                (v(5, 300, 1, 3, 1), 2),
                "silent shot 5 m Normal heard": (v(SILENT, 500, 1, 0, 1), 1),
                "silent shot 10 m Normal not": (v(SILENT, 1000, 1, 0, 1), 0),
                "47's shot 22 m Normal heard": (v(1, 2200, 1, 0, 1), 1),
                "47's shot 27 m Normal not":   (v(1, 2700, 1, 0, 1), 0),
                "47's shot 27 m Pro heard":    (v(1, 2700, 1, 0, 2), 1),
                "NPC shot = stock":            (v(1, 2700, 0, 0, 1), 2),
            }
            for k, (got, want) in cases.items():
                print("  %-30s got %d want %d" % (k, got, want)); checks["rule: " + k] = got == want
        # live: route into C1_2, then run / walk / sneak a few seconds each
        tc.to_mission(g); tc.run(g, 2.0)
        import numpy as np
        p0 = np.array(g.hero_pos())
        near = sorted(float(np.linalg.norm(np.array(g.char_pos(t)) - p0)) for t in g.characters())
        print("live: 47 at %s, nearest characters %s cm" % (np.round(p0), [round(d) for d in near[:4]]))
        before = dbg()
        def by_someone():
            """sounds only reach NPCs in range (C1_2's start is 25 m from anyone): 47 goes 3 m from the nearest one"""
            h = np.array(g.hero_pos())
            cs = [np.array(g.char_pos(t)) for t in g.characters()]
            c = min((c for c in cs if np.linalg.norm(c - h) > 50), key=lambda c: np.linalg.norm(c - h))
            tc.move(g, g.hero(), tuple(float(x) for x in c + np.array([300.0, 5.0, 0]))); tc.run(g, 0.3)
            print("live: 47 now %.0f cm from the nearest character" % np.linalg.norm(np.array(g.hero_pos()) - c))
        for keys, secs in ((("forward", "run"), 4.0), (("forward",), 4.0)):     # headless.Game.KEYS names
            by_someone()
            for k in keys: g.key_down(k)
            tc.run(g, secs)
            for k in keys: g.key_up(k)
        by_someone()
        g.press("sneak"); g.hold("forward", 4.0); g.press("sneak")                 # sneak toggle (Hitman.cfg default)
        after = dbg()
        print("live: 47 moved %.0f cm" % np.linalg.norm(np.array(g.hero_pos()) - p0))
        print("live: before %r\n      after  %r" % (before, after))
        if after: print("  stub calls %d, 47 footsteps delivered %d / dropped %d, suspicion rises %d, last stance %d"
                        % (after[0], after[1], after[2], after[3], after[7]))
        checks["stub called in the mission"] = bool(after) and after[0] > (before[0] if before else 0)
    finally:
        g.close()
    for k, v in checks.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
