"""Automated headless test: saves through a REAL play of C1_4 (re/walk_c1_4.py: real input, no cheats).

For each step N of the walk (flyer ... soup): N is played, F5, step N+1 is played, F9 -> after the load every check
of step N must hold again (walk_c1_4.checks): the jade not back in the safe / in 47's pockets once handed over, the
safe still open (FindSafeLocation done), the poison in the inventory, the waiter dead and his clothes on 47, the soup
poisoned (SoupBowl in hand), who sits at dinner... Then step N+1 is played again from the loaded state and the loop goes
on, so every save is made from a state the game reached by playing, never by writing it.
At every save the WHOLE world is also compared (the owner's save gate, playtests 008/009): world() right after F5 and
right after F9 must match - 47's health and armour, inventory, the item in his hand, his outfit, every dead body
(who, and where it lies, within BODY_CM), and the actors' routines: everyone who walked more than MOVE_CM in the
MOVE_S seconds after the save must walk again in the MOVE_S seconds after the load (playtest 009: the brothel patrol
guard and the Madame stood frozen on their paths after a load).
  --until STEP   stop after that step's save/load (default: the whole walk)
  --from STEP    start from re/headless_runs/walk_c1_4/<STEP>.sav (made by walk_c1_4.py --keep-saves)
Real menu route, Easy (unlimited saves), c47menu loaded. RUN_ALONE (long, wall-clock plugin logic around loads).
NOT YET RUN (2026-12-03): needs walk_c1_4.py calibrated first (tasks/notes/walkthrough-c1_4.md, "Open").
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import walk_c1_4 as W

RUN_ALONE = True
BODY_CM = 60.0          # a body may settle this much (ragdoll) between the save and the load
MOVE_CM = 80.0          # walked this far in MOVE_S = on a route
MOVE_S = 4.0


def world(w):
    """47 + every character: what a save must keep (compared after each load)."""
    g = w.g; h = g.hero()
    out = {"health": g.p.read(h + 0x3024, 4), "armour": g.p.read(h + 0x3028, 4), "inventory": sorted(w.inventory()),
           "in hand": w.held(), "outfit": w.dress(), "bodies": {}, "pos": {}}
    for t in g.characters():
        try: name = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: continue
        if name == "Hero": continue
        key = name if name not in out["pos"] and name not in out["bodies"] else "%s@%x" % (name, t)
        p = W.np.array(g.char_pos(t))
        if w.dead("@%x" % t): out["bodies"][key] = p
        else: out["pos"][key] = p
    return out


def walkers(w, before):
    """Names of the living characters who walked more than MOVE_CM in the next MOVE_S seconds."""
    w.run(MOVE_S); now = world(w)["pos"]
    return {k for k, p in before["pos"].items() if k in now and W.np.linalg.norm((now[k] - p)[[0, 2]]) > MOVE_CM}


def compare(s, a, b, moved_a, moved_b, results):
    """Save-time world a vs load-time world b (step s)."""
    for k in ("health", "armour", "inventory", "in hand", "outfit"):
        v = a[k] == b[k]
        results["%s: world %s" % (s, k)] = v
        if not v: print("   %s: %s %r after the load, %r at the save" % (s, k, b[k], a[k]))
    lost = [k for k in a["bodies"] if k not in b["bodies"]]
    moved = [k for k in a["bodies"] if k in b["bodies"] and W.np.linalg.norm((a["bodies"][k] - b["bodies"][k])[[0, 2]]) > BODY_CM]
    extra = [k for k in b["bodies"] if k not in a["bodies"]]
    results["%s: world bodies kept (%d)" % (s, len(a["bodies"]))] = not lost and not moved and not extra
    if lost or moved or extra: print("   %s: bodies lost %s, moved %s, new %s" % (s, lost, moved, extra))
    frozen = sorted(moved_a - moved_b)
    results["%s: world routines (%d walking at the save)" % (s, len(moved_a))] = not frozen
    if frozen: print("   %s: walking at the save, standing after the load: %s" % (s, frozen))


def main():
    a = sys.argv
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    until = opt("--until"); frm = opt("--from")
    g, call = W.start_game()
    w = W.Walk(g, call)
    results = {}; ok = True
    try:
        if frm:
            W.save(w, call)
            import glob, shutil
            for f in W.quicksave_files():
                src = os.path.join(W.OUT, frm + os.path.splitext(f)[1])
                if os.path.exists(src): shutil.copy2(src, f)
            W.load(w, call)
        steps = W.STEPS[W.STEPS.index(frm) + 1 if frm else 1:]
        for i, s in enumerate(steps):
            getattr(w, "s_" + s)()
            before = W.checks(w, s)
            nxt = steps[i + 1] if i + 1 < len(steps) else None
            W.save(w, call)
            at_save = world(w); moved_save = walkers(w, at_save)
            if nxt:
                try: getattr(w, "s_" + nxt)()
                except W.Fail as e: print("   (%s after the save failed: %s - loading anyway)" % (nxt, e))
            W.load(w, call)
            at_load = world(w)
            after = W.checks(w, s)
            for k, v in after.items():
                key = "%s: %s" % (s, k)
                results[key] = v or not before.get(k, False)          # a check that failed before the save is no load bug
                if before.get(k) and not v: print("   LOST after the load: %s" % key)
            compare(s, at_save, at_load, moved_save, walkers(w, at_load), results)
            results["%s: game alive" % s] = g.alive()
            if s == until or not nxt: break
    except W.Fail as e:
        print("walk failed:", e); ok = False
    finally:
        g.close()
    for k, v in results.items(): print("   %-60s %s" % (k, "ok" if v else "FAIL"))
    passed = ok and results and all(results.values())
    print("PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
