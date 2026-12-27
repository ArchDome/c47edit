"""Automated headless test: C1_4, F5 / F9 in the middle of a guard's trespass warning (rr_trespass.py, scene int RR_WarnStep).

A load enters the guard's state RREscortApproach from its top, and the top counted the warning: F5 during the final warning loaded
into the shooting, 5 s into the level (found 2026-12-26 beside the brothel's Madam). The same warning must go on instead.

Real route into C1_4, own profile, no sound. 47 in his suit, god on, is PUT into the Madam's room (forbidden) and out of it again;
the guard comes by himself. One game, eleven loads:
  walk   F5 while he walks up with the first warning (counted, not spoken)   -> still warning 1, and he does speak it
  first  F5 while he speaks it                                               -> still warning 1; 47 leaves: "you left", no attack
  final  47 comes back; F5 while he speaks the final warning                 -> still warning 2; 47 leaves 8 s later: no attack
  stay   the same save once more, 47 stays                                   -> attacked, but only after the full 20 s
  again  the walk and the final save, three more loads each: for some seconds after a load no guard is named as the escort, and one who sees
         47 then counted the same warning again - only in some of the loads (2026-12-26)
Red on the build before the fix (C47_GAME=<old install>): 1 > 2 and 2 > 3.   exit 0 = pass
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import test_basement_shift as BS, test_checkpoint as tc, test_saves_alert as ta, test_saves_c1_4 as sc, walklib
from test_saves_escort_smith import Run

RUN_ALONE = True
MUTATE = [("feature_off", "saves")]
OUT = (3148.0, 719.0, 2498.0)                       # the corridor: not forbidden
FAR = [(x, 719.0, z) for x in (2300.0, 2200.0, 2100.0, 2000.0, 1924.0) for z in (2500.0, 2380.0)]      # in her room


def main():
    BS.plugin(); r = Run(); g = r.g; res = {}
    warn = lambda: r.val("RR_TrespassWarnings")
    def man(): return r.who("RR_Escorter") or ("nobody", "-")
    def attack(): return warn() >= 3 or "RRTrespassHostile" in r.hud or any((ta.state(g, t) or "").endswith(".AttackTarget") for t in tc.chars(g).values())
    def look(tag):
        n, s = man(); d = r.w.dist(r.w.cpos(n)) if n != "nobody" else -1
        print("   %-34s t %5.1f: warnings %d, step %d, %s in %s, %.0f cm away, speaking %s, forbidden %d, HUD %s" % (
            tag, g.time(), warn(), r.val("RR_WarnStep"), n, s, d, bool(r.val("RR_SubOwner")), r.val("HitmanNotAllowedHere"), r.hud), flush=True)
    speaks = lambda k: warn() == k and man()[1] == "RREscortApproach" and r.val("RR_SubOwner") != 0
    def load(tag, k, again=False, quick=False):
        """F5 + F9 (or the last save once more); the number of the warning 4 s later"""
        look(tag + (": at F9" if again else ": at F5"))
        if again:
            n = (r.call("c47menu_sv_dbg") >> 8) & 0xff; g.press("f9"); ok = sc.wait_load(g, r.call, n, tag)
            if ok: g._hero = 0; g.advance(1.0); g.cmd("god 1"); r.b.find(); r.log.clear(); r.hud.clear(); g.take_text()
        else: ok = r.reload(tag)
        res[tag + ": loaded"] = ok
        if not ok: raise AssertionError(tag + ": the load did not finish")
        look(tag + ": loaded")
        if quick: return
        r.wait(4.0); look(tag + ": 4 s on")
        res["%s: still warning %d" % (tag, k)] = warn() == k
        res[tag + ": no attack on loading"] = not attack()
    def leaves(tag):
        r.w.place(OUT); left = r.wait(30, lambda: "RRLeftArea" in r.hud); r.wait(3.0); look(tag + ": 47 has left")
        res[tag + ": 47 left in time, no attack"] = left and not attack()
    def gap(p):
        """cm from p to the nearest guard on this floor"""
        at = [g.char_pos(t) for n, t in tc.chars(g).items() if "Bodyguard" in n or "RedDragon" in n]
        return min([math.dist(a, p) for a in at if abs(a[1] - p[1]) < 200] or [9999.0])
    def enter():
        """47 on the spot in her room farthest from every guard, once that is over 4.5 m; no test walk after it (walklib's place), time counts here"""
        best = lambda: max(FAR, key=gap)
        if not r.wait(150, lambda: gap(best()) > 450): print("   (a guard stays near the room)")
        p = best(); h = g.hero(); m = g.remote.alloc(g.p.read(h + 0x8c4, 36) + bytes(16)); q = g.remote.alloc(struct.pack("<3f", *p) + bytes(4))
        print("   47 is put at %s, nearest guard %.0f cm" % (p, gap(p))); g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (m, q), this=h); g.step(2)
    try:
        r.level(); r.w.place(OUT); enter()
        assert r.wait(60, lambda: man()[1] == "RREscortApproach" and warn() == 1, step=0.05), "no guard came to warn 47"
        walking = r.w.dist(r.w.cpos(man()[0])) > 300; res["walk: he was still on his way"] = walking and not r.val("RR_SubOwner")
        load("walk", 1)
        for i in range(3): load("walk again %d" % (i + 1), 1, again=True)
        load("walk, last", 1, again=True, quick=True)             # the same save: this time F5 as soon as he speaks
        res["walk: he speaks the first warning"] = r.wait(20, lambda: speaks(1))
        load("first", 1); r.wait(30, lambda: man()[1] == "RREscortFollow"); r.wait(3.0); leaves("first")
        r.wait(12.0); r.hud.clear(); enter()               # more than 10 s outside: the next one is the final warning
        res["final: he speaks the final warning"] = r.wait(90, lambda: speaks(2))
        load("final", 2); r.wait(30, lambda: man()[1] == "RREscortFollow"); r.wait(8.0); leaves("final")
        for i in range(3): load("final again %d" % (i + 1), 2, again=True)
        load("stay", 2, again=True)
        came = r.wait(30, lambda: man()[1] == "RREscortFollow"); t0 = g.time(); shot = r.wait(60, attack); t = g.time() - t0; look("stay: %.1f s after he was done" % t)
        res["stay: attacked after the full 20 s (%.1f)" % t] = came and shot and 19.0 <= t <= 30.0
    except (walklib.Fail, AssertionError) as e: res["ran to the end (%s)" % e] = False
    finally: g.close()
    for k, v in res.items(): print("%s %s" % ("ok  " if v else "FAIL", k))
    ok = bool(res) and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__": main()
