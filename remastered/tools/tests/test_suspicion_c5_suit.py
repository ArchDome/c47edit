"""Automated headless test: in C5_1 47 in his own suit gives no suspicion (suspicion.rs rate() / reacts_here, playtest 038:
"wearing my suit my suspicion bar increases and can fill all the way, but no aggro").

C5_1 (private copy), god 1, c47menu with Suspicion=1 Normal, Noise on. 47 stays in his own suit (Hero) and is put 1.5 m
from a guard (SP_* / Police), trying four sides until the engine's sight hook fires for him (c47menu_sus[0] rises = a guard
is looking at him). Then 6 s standing and 6 s "running" (teleports of 90 cm to and fro every 0.1 s = 900 cm/s, above
[Detection] RunSpeed), sampling every 0.1 s:
  - the sight hook did fire (the test is meaningful),
  - the top fill (c47menu_sus[4], x1000) never exceeds 20 and no watcher is full (c47menu_sus[3] stays 0),
  - the meter's arrows drawn (c47menu_meter[6]) stay 0 and no guard script state turns hostile (Attack / Chase / Shoot /
    Alarm / Hunt / Escort / Warn / Hostile in the state name).
Usage: python test_suspicion_c5_suit.py        (no arguments)
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_suspicion import place, sym

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
if os.environ.get("C47_SUS_ASI"): ASI = os.environ["C47_SUS_ASI"]
HOSTILE = ("attack", "chase", "shoot", "alarm", "hunt", "escort", "warn", "hostile", "fight")
# tests/mutate.py. The playtest 038 fix itself (suspicion.rs rate(): no zone = no rise in the own outfit; reacts_here) has
# no ini switch. [Spotting] HostileSuits=Hero (spotting.rs:102) makes 47's own suit a hostile outfit, so a guard who sees
# him fills the meter: it proves the fill / arrows checks can see a rise, not that the 038 fix is on. A code mutation
# of rate()'s `fz` would be the real proof.
MUTATE = [("ini", "c47menu", "Spotting", "HostileSuits", "Hero")]

def plugin_dir():
    d = os.path.join(TOOLS, "test-results", "suspicion_c5_suit"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nSuspicion=1\nDifficulty=1\nDifficultyFromProfile=0\n[Noise]\nEnabled=1\n")
    return os.path.join(d, "c47menu.asi")

def run():
    asi = plugin_dir()
    ch = "C5_Asylum" if os.path.exists(os.path.join(headless.GAME, "C5_Asylum", "C5_1.zip")) else None
    if not ch:
        for d in os.listdir(headless.GAME):
            if d.startswith("C5_") and os.path.exists(os.path.join(headless.GAME, d, "C5_1.zip")): ch = d
    if not ch: print("  C5_1.zip not found   <- FAIL"); return False
    path, rel = headless.private_level(ch)
    shutil.copy2(os.path.join(headless.GAME, ch, "C5_1.zip"), path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
        try:
            sus = sym(g, asi, "c47menu_sus"); met = sym(g, asi, "c47menu_meter"); st = sym(g, asi, "c47menu_disarm_state")
            rd = lambda a, n, f: struct.unpack("<%d%s" % (n, f), g.p.read(a, 4 * n))
            buf = g.remote.alloc(bytes(64))
            def name(t): return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            def state(t):
                n = g.remote.call(st, (t, buf, 64)); return g.p.cstr(buf, 63) if n else ""
            g.advance(4.0)
            guards = [t for t in g.characters() if name(t).startswith(("SP_", "Police")) and name(t) != "Hero"]
            print("  guards: %d (%s)" % (len(guards), ", ".join(sorted(name(t) for t in guards))[:160]))
            base = {t: state(t) for t in guards}
            found = None
            for t in guards:
                gp = g.char_pos(t)
                for k in range(4):
                    a = k * math.pi / 2
                    pos = (gp[0] + 150 * math.cos(a), gp[1], gp[2] + 150 * math.sin(a))
                    n0 = rd(sus, 16, "I")[0]
                    place(g, pos, math.degrees(a) + 180.0); g.advance(1.5)
                    if rd(sus, 16, "I")[0] > n0: found = (t, pos, math.degrees(a) + 180.0); break
                if found: break
            if not found: print("  no guard's sight hook fired for 47 at 1.5 m   <- FAIL"); return False
            t, pos, deg = found
            print("  watching guard %s, sight hook fired" % name(t))
            top = 0; full = 0; arrows = 0; calls0 = rd(sus, 16, "I")[0]
            for phase, secs in (("stand", 6.0), ("run", 6.0)):
                t0 = g.time(); i = 0
                while g.time() - t0 < secs:
                    if phase == "run":                      # 900 cm/s to and fro at the spot where the guard saw him; every 1.5 s out of sight
                        i += 1                                # for a moment, so the return is a new sight event (the hook fires once per look)
                        if i % 15 == 0: place(g, (pos[0] + 4000, pos[1], pos[2]), deg); g.advance(0.4); i += 1
                        d = 90.0 if i % 2 else -90.0
                        place(g, (pos[0] + d * math.cos(math.radians(deg + 90)), pos[1], pos[2] + d * math.sin(math.radians(deg + 90))), deg)
                    g.advance(0.1)
                    s = rd(sus, 16, "I"); m = rd(met, 8, "i")
                    top = max(top, s[4]); full = max(full, s[3]); arrows = max(arrows, m[6])
                print("  %-5s: top fill x1000 %d, full-count %d, arrows %d, sight calls so far %d" % (phase, top, full, arrows, rd(sus, 16, "I")[0] - calls0))
            bad = [(name(x), base[x], state(x)) for x in guards if state(x) != base[x] and any(h in state(x).lower() for h in HOSTILE)]
            good = top <= 20 and full == 0 and arrows == 0 and not bad
            print("  hostile state changes: %s" % (bad or "none"))
            print("PASS" if good else "FAIL"); return good
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

if __name__ == "__main__":
    sys.exit(0 if run() else 1)
