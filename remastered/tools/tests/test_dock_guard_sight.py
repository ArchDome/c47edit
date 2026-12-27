"""Automated headless test: the guard on Lee Hong's dock does not notice 47 in the lobby above him (C1_4, feature mansion_patrols).

Played 2026-12-26: a 47 who stood in the lift (its shaft is open to the dock) and then in the lobby was attacked by him at once, through the floor: the
engine's "nothing between them" from the lift still counted. Coming from elsewhere he was never seen. Now his script (rr_mansion_patrols.py floor_above) refuses a 47 more than 2 m above his feet, and the
suspicion meter (c47menu suspicion.rs) does not fill for him. 47 in his own suit, god 1, put on the spot; the men are only read.
  lobby    three spots in his view, second 41 of the round, 8 s: nobody reacts, and the meter is never his (somebody walks up to 47 there and sees him: that
           one may fill it; c47menu_sus [8] = how far the watcher is who drives it)
  lift     the same spots, but he waited in the lift before (the case that was wrong)
  dock     47 on the deck in his view: he attacks
  down     47 seen from below in the lobby first, then on the deck beside him: he attacks
Each with the suspicion meter (the installed c47menu.ini) and without it (Suspicion=0).
python tests/test_dock_guard_sight.py [lobby] [lift] [dock] [down] [--sus=0|1]     (--old-sight: the script and the old plugin before the cure -> FAIL)     exit 0 = pass.
"""
import os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import numpy as np
import headless, mansion_route as MR, mansion_walk as MW, mansion_watch as W, test_mansion_patrols as TT
from test_suspicion import place, sym

RUN_ALONE = True
MUTATE = [("arg", "--old-sight")]
LOBBY = [(-774.0, 105.0, 12190.0), (-700.0, 105.0, 12180.0), (-640.0, 105.0, 12030.0)]
LIFT = (-1100.0, 105.0, 12200.0)
PASSER = {"HallwayPtrl"}          # keeps his stock walk, not on the 80 s clock: passing z 11640 to 11860 in the hallway he has a clear line to the lobby spots, 15 m, same
                                  # floor, and never one to the lift. He may see a 47 who stands there for 8 s (played once, after 7.9 s); the dock guard may not.
CASES = {"lobby": [[(41.0, p)] for p in LOBBY], "lift": [[(5.0, LIFT), (41.0, p)] for p in LOBBY], "dock": [[(33.0, (-1100.0, -570.0, 12000.0))]],
         "down": [[(41.0, LOBBY[0]), (44.0, (-1010.0, -570.0, 11680.0))]]}


def plug(sus):
    d = os.path.join(TOOLS, "test-results", "dock_sight_plugins_%d" % os.getpid()); os.makedirs(d, exist_ok=True); asi = os.path.join(d, "c47menu.asi")
    shutil.copy2(os.path.join(headless.SHARED_PLUGINS, "c47menu.asi"), asi)
    ini = os.path.join(headless.GAME, "scripts", "c47menu.ini"); t = open(ini, encoding="latin-1").read()
    t, n = re.subn(r"(?m)^Suspicion=\d", "Suspicion=%d" % sus, t); assert n == 1, "no Suspicion= in %s" % ini
    with open(asi[:-4] + ".ini", "w", encoding="latin-1") as f: f.write(t)
    return asi


def run(rel, sus, spots):
    """(who reacted, seconds after the last placing, looks at the meter while he was the one who drove it)"""
    asi = plug(sus); g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=600, plugins=[asi])
    try:
        g.advance(3.0); w = W.Watch(g); g.press("holster"); sus_p = sym(g, asi, "c47menu_sus"); his = 0
        def drives(bridge):                                      # a rate, and the distance of the one who has it is his
            u = struct.unpack("<16I", g.p.read(sus_p, 64)); return sus and u[7] > 0 and abs(u[8] - np.linalg.norm(np.array(g.hero_pos()) - bridge)) < 60
        for k, (at, p) in enumerate(spots):
            while g.time() < at: g.advance(0.1)
            place(g, np.array(p), 0.0); t0 = g.time(); last = k == len(spots) - 1
            while g.time() - t0 < (8.0 if last else spots[k + 1][0] - at):
                g.advance(0.1); men = w.snap()["g"]; bad = {n: v[4] for n, v in men.items() if v[4] not in MW.CALM}; his += bool(drives(np.array(men["bridge"][:3])))
                if bad: return bad, round(g.time() - t0, 1) if last else -1.0, his
        return {}, None, his
    finally: g.close()


def main():
    want = [a for a in sys.argv[1:] if a in CASES] or list(CASES); good = True; path, rel = TT.level()
    try:
        for sus in [int(a[6:]) for a in sys.argv if a.startswith("--sus=")] or (1, 0):
            for c in want:
                for spots in CASES[c]:
                    bad, t, drawn = run(rel, sus, spots)
                    ok = (set(bad) <= PASSER and drawn == 0) if c in ("lobby", "lift") else "bridge" in bad and t is not None and t >= 0
                    good &= ok; print("%-4s %-5s Suspicion=%d, 47 at (second, spot) %s: %s%s, the meter his in %d looks" % (
                        "ok" if ok else "FAIL", c, sus, spots, bad or "nobody reacts", "" if t is None else " after %.1f s" % t, drawn), flush=True)
    finally:
        if os.path.exists(path): os.remove(path)
        shutil.rmtree(os.path.join(TOOLS, "test-results", "dock_sight_plugins_%d" % os.getpid()), ignore_errors=True)
    print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)


if __name__ == "__main__": main()
