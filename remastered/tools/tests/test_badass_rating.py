"""Automated headless test: the Badass Assassin rating and its gunplay stats (plugins/c47menu badass.rs + rating.rs;
rules in tasks/SPEC_RATING.md section 6). Muted, off-screen; no clicks or Esc (the harness can't post them): shots
and hits go through plugin test exports into the REAL hit path (the engine's ProjectileHit message with hit info ->
the hit builder 0x0fdfe170 -> sedative.rs sd_hit -> badass.rs ba_hit, which asks the character's own zone function).

C1_2 started the real way (like test_rating_saves), c47menu with Rating=1:
  1. two guards (not mission targets) killed by 47's headshots: one shot (the shot hook's counter) + a hit at head
     height per try until he dies -> shots == hits, 0 misses, headshot kills 2, Badass held.
  2. one hit taken (47's health lowered by 10): hits taken 1, slips 1 of 1, Badass still held (one slip allowed).
  3. the pause-menu block forced on (the harness can't open the Esc menu): screenshot test-results/badass_pause.png.
  4. F5, then a shot at nothing: 1 miss -> slips 2, Badass lost (title is not Badass).
  5. F9: the stats come back from the save (miss gone: slips 1, Badass held; headshot kills 2, hits taken 1).
  6. mission end (c47menu_rating_end_test): the end screen's title is Badass Assassin (or Silent Assassin if both
     kills were targets); screenshot test-results/badass_end.png.
Also printed: the zone the engine gave for each hit (6 = head, 5 = torso).
`--stock`: no plugin -> expected FAIL.   exit 0 = pass
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

MUTATE = [("ini", "c47menu", "Menu", "Rating", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "badass_plugin")
HEAD_CM = (172, 168, 176, 164, 180)          # head heights tried (cm above the feet)
G = dict(shots=0, hits=1, misses=2, acc=3, heads=4, hs_kills=5, body_kills=6, hurt=7, dmg=8, slips=9, badass=10,
         play_ms=11, kills=12, title=13)

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingScreen=1\nRatingCircle=1\nWaitAfterDeath=1\n", "[Rating]": "BadassSlips=1\nBadassMinKills=1\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    asi = make_plugin()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    get = lambda k: call("c47menu_badass_get", G[k]) if not stock else -1
    snap = lambda: {k: get(k) for k in G}
    test = lambda op, a=0, b=0, c=0: call("c47menu_badass_test", op, a, b, c)
    res = {}
    head = {"cm": HEAD_CM[0], "next": 1}
    def headshot_kill(tl, name):
        """One shot + one hit per try until he is dead; a try whose zone was not the head moves to the next height."""
        wref = call("c47menu_disarm_gunref", tl)
        for i in range(12):
            test(1); tc.run(g, 0.1)                                   # the shot
            test(2, tl, wref, head["cm"]); tc.run(g, 0.6)
            dead = bool(g.p.read(tl + 0x76e, 1)[0]); zone = test(5, 2)
            print("  %s try %d at %d cm: zone %d, dead %s, %s" % (name, i, head["cm"], zone, dead, {k: get(k) for k in ("shots", "hits", "heads", "hs_kills")}))
            if dead: break
            if zone != 6 and head["next"] < len(HEAD_CM): head["cm"] = HEAD_CM[head["next"]]; head["next"] += 1
        tc.run(g, 1.0)
    try:
        tc.to_mission(g); tc.run(g, 3.0)
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 2.0)     # Normal: F5 allowed (Professional has no saves)
        tc.wait_limo(g)
        s0 = snap(); print("start:", s0)
        res["start clean"] = s0["shots"] == 0 and s0["slips"] == 0 and s0["kills"] == 0
        p0 = np.array(g.hero_pos())
        cs = sorted([(n, t) for n, t in tc.chars(g).items() if not g.p.read(t + 0x76e, 1)[0]
                     and not n.lower().startswith(("bluelotus", "limodriver"))],
                    key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - p0))
        print("victims:", [n for n, _ in cs[:2]])
        for n, t in cs[:2]: headshot_kill(t, n)
        s1 = snap(); print("after 2 headshot kills:", s1)
        res["two headshot kills, no slip, Badass"] = (s1["hs_kills"] == 2 and s1["kills"] == 2 and s1["misses"] == 0
                                                     and s1["shots"] == s1["hits"] and s1["slips"] == 0 and s1["badass"] == 1)
        test(3, 10); tc.run(g, 0.5)
        s2 = snap(); print("after a hit taken:", s2)
        res["one hit taken = one slip, still Badass"] = s2["hurt"] == 1 and s2["slips"] == 1 and s2["badass"] == 1
        test(4, 1); tc.run(g, 0.5)
        g.shot(os.path.join(OUT, "badass_pause.png")); test(4, 0)
        saves0 = call("c47menu_sv_dbg") & 0xff
        for _ in range(4):
            g.press("f5"); tc.run(g, 2.0)
            if (call("c47menu_sv_dbg") & 0xff) > saves0: break
        print("after F5: sv_dbg %#x state %#x" % (call("c47menu_sv_dbg"), call("c47menu_sv_state")))
        res["F5 saved"] = (call("c47menu_sv_dbg") & 0xff) > saves0
        test(1); tc.run(g, 1.0)
        s3 = snap(); print("after a miss:", s3)
        res["second slip (a miss) loses Badass"] = s3["misses"] == 1 and s3["slips"] == 2 and s3["badass"] == 0 and s3["title"] != 5
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        seen = []
        for i in range(320):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 3.0); g._hero = 0
        s4 = snap(); print("after F9:", s4)
        res["F9 brings the save's stats back"] = (s4["hs_kills"] == 2 and s4["hurt"] == 1 and s4["misses"] == 0
                                                 and s4["shots"] == s2["shots"] and s4["slips"] == 1 and s4["badass"] == 1)
        res["play time counted (ms)"] = s4["play_ms"] > 1000
        try:
            r = call("c47menu_rating_end_test"); tc.run(g, 2.0)
            t = call("c47menu_rating_title")
            print("end test: LevelControl %#x, title %d slips %d badass %d" % (r, t & 0xff, (t >> 8) & 0xff, (t >> 16) & 1))
            g.shot(os.path.join(OUT, "badass_end.png"))
        except OSError as e:          # the game died at the mission end (seen with [Menu] Rating=0: tests/mutate.py) - a FAIL
            print("end test: the game died (%s)" % str(e)[:80]); t = 0
        res["end screen: Badass Assassin"] = (t & 0xff) in (5, 0) and (t >> 16) & 1 == 1
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-42s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
