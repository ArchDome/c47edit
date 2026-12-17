"""A2: the SECOND (and third) F9 of a session restores as well as the first (C1_2, a short repro instead of the 20-minute
C1_4 walkthrough, where the second load of a session came back in a fresh-level state: outfit, items and bodies lost).

Real route into C1_2 (tc.to_mission), Easy, c47menu loaded, god mode. Items by the engine's own pickup message
(scratch/item_msg_probe), loads through the restart (test_saves_all_levels.wait_load).
  cycle 1: pick up item A (the level's R93Tactical), F5, make a change (47 walks off, one more thing picked up / dropped
           after the save), F9: A in the inventory, the after-save change undone, 47 near the save.
  cycle 2: pick up item B (a second world item), F5, change, F9: A AND B in the inventory, outfit as at the save, no
           item that was not there.
  cycle 3: (--cycles 3, default) a third F5 / F9 with the inventory unchanged: both still there.
Each cycle prints the quicksave file's write time and the plugin's save counters (sv_dbg / sv_err) so a restore that
silently did nothing shows. Report-only: it prints what differs and fails on any lost item / outfit / far 47.
  --cycles N (1..3)   Run alone (real menu route, ~5 min). NOT in run_all's glob (tests/walkthrough/)."""
import glob, os, shutil, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as A
from world_items_probe import wrappers
from item_msg_probe import send, inv

RUN_ALONE = True
ASI = tc.ASI


def dress(g):
    h = g.hero(); r = g.remote.call(tc._vf(g, h, 0x508), (), this=h)
    d = g.p.cstr(r, 80) if r else "Hero"
    return "Hero" if d in ("Hero", "Hitman", "") else d


def items(g):
    return sorted(m for _, m in inv(g))


def lying(g):
    """[(model, ref)] of items lying in the level (not 47's, not a character's)."""
    chars = set(tc.chars(g)); out = []
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if pname in ("ROOT", "Hero") or pname in chars or not model: continue
        out.append((model, ref))
    return out


def qdiag(call, tag):
    fs = sorted((os.path.basename(f), time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(f)))) for f in
                glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True))
    print("   [%-14s] sv_dbg %#x sv_state %#x sv_err %d | quicksave %s | now %s" % (
        tag, call("c47menu_sv_dbg"), call("c47menu_sv_state"), call("c47menu_sv_err"), fs, time.strftime("%H:%M:%S")))
    print("      items: ck %#x (saved | added<<8 | removed<<16 | level items taken<<24), world %#x (kept | moved<<8 | made<<16 | taken<<24)" % (call("c47menu_ck_items"), call("c47menu_sv_items")))


def pick(g, model_not_in):
    """Pick up one lying item whose model is not in `model_not_in`; returns its model (None if nothing got picked up)."""
    before = items(g)
    for model, ref in lying(g):
        if model in model_not_in: continue
        send(g, "MSG_PICKUPITEM", ref); tc.run(g, 1.5); g._hero = 0
        if len(items(g)) > len(before): return model
    return None


def main():
    cycles = int(sys.argv[sys.argv.index("--cycles") + 1]) if "--cycles" in sys.argv else 3
    level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
    want_outfit = "--outfit" in sys.argv; want_body = "--body" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}; manual = [0]; picked = []
    try:
        laptop = A.has_laptop(level)
        A.to_level(g, A.ROW[level], laptop)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):                                  # the briefing laptop still up: power it
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 6.0)
        print("   level %s, variant: outfit=%s body=%s" % (level, want_outfit, want_body))
        print("   world items at the start:", sorted(set(m for m, _ in lying(g))))
        print("   inventory at the start:", items(g), "outfit", dress(g))
        base = items(g)
        if want_body:                                       # a body: the character nearest 47 is killed (Die native), as test_saves_all_levels
            cs = {nm: t for nm, t in tc.chars(g).items() if A.skeleton(g, t) and A.dead(g, t) is False}
            hp0 = np.array(g.hero_pos())
            near = sorted((nm for nm in cs if A.pos(g, cs[nm]) is not None), key=lambda nm: np.linalg.norm(A.pos(g, cs[nm]) - hp0))
            victim = near[0]; A.kill(g, cs[victim]); tc.run(g, 3.0)
            checks["body made"] = A.dead(g, cs[victim]) is True; bodies_before = {victim: A.pos(g, cs[victim])}
            print("   killed %s (a body at %s)" % (victim, np.round(bodies_before[victim])))
        if want_outfit:                                     # an outfit: the walk driver's forced dress (hero vfunc 0x504, Red Dragon)
            path = g.p.modules()["hitmandlc.dlc"] + (0x0fee4f04 - 0x0fcc0000)
            h = g.hero(); g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (g.remote.alloc(b"RedDragonMember\0"), path), this=h); tc.run(g, 1.5)
            checks["outfit changed"] = dress(g) not in ("Hero", "Hitman"); print("   47 dressed as %s" % dress(g))
        print("   inventory before the cycles:", items(g), "outfit", dress(g))
        for cyc in range(1, cycles + 1):
            print("== cycle %d" % cyc)
            if cyc == 1:
                m = pick(g, set(picked))
                if m is None: print("   (no lying item in %s: cycle 1 is a plain F5 / F9)" % level)
                else: picked.append(m); print("   picked up %s" % m)
            elif cyc == 2:                                  # C1_2 has one lying item only: item B = a change the other way, the Hardballer dropped
                hb = [w for w, mm in inv(g) if mm == "Hardballer"]
                if not hb: raise RuntimeError("cycle 2: no Hardballer to drop")
                send(g, "MSG_DROPITEM", g.p.u32(hb[0] - 4)); tc.run(g, 3.5); g._hero = 0
                print("   dropped the Hardballer; inventory now %s" % items(g))
            want = items(g); outfit = dress(g); save_pos = np.array(g.hero_pos())
            qdiag(call, "c%d before F5" % cyc)
            g.press("f5"); tc.run(g, 1.5)
            qdiag(call, "c%d after F5" % cyc)
            checks["c%d saved" % cyc] = len(glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True)) >= 1
            # a change after the save that the load must undo: 47 walks off and drops the Hardballer
            if cyc == 2:                                    # after the save: the Hardballer is picked up again (the load must take it away)
                for model, ref in lying(g):
                    if model == "Hardballer": send(g, "MSG_PICKUPITEM", ref); tc.run(g, 1.5); g._hero = 0; break
                print("   after the save: inventory %s" % items(g))
            else:
                hb = [w for w, mm in inv(g) if mm == "Hardballer"]
                if hb and "Hardballer" in want:
                    send(g, "MSG_DROPITEM", g.p.u32(hb[0] - 4)); tc.run(g, 2.0)
            tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([0.0, 10.0, 600.0])); tc.run(g, 1.0)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            checks["c%d load done" % cyc] = A.wait_load(g, call, loads0, level, laptop, manual)
            checks["c%d game alive" % cyc] = g.alive()
            if not checks["c%d game alive" % cyc]: raise RuntimeError("the game died in the load")
            tc.run(g, 4.0); g._hero = 0
            qdiag(call, "c%d after load" % cyc)
            got = items(g); d = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos)); out = dress(g)
            print("   after the load: inventory %s (saved %s), outfit %s (saved %s), 47 %.0f cm from the save" % (got, want, out, outfit, d))
            for mdl in picked[:cyc]: checks["c%d picked item %s back" % (cyc, mdl)] = mdl in got
            checks["c%d inventory as saved" % cyc] = got == want
            checks["c%d outfit as saved" % cyc] = out == outfit
            checks["c%d 47 where he was" % cyc] = d < 100
            if want_body:
                nowc = tc.chars(g); t = nowc.get(victim)
                ok_b = t is not None and A.dead(g, t) is True and A.pos(g, t) is not None and float(np.linalg.norm(A.pos(g, t) - bodies_before[victim])) < 150
                print("   body %s after the load: %s" % (victim, "dead, in place" if ok_b else "MISSING / alive / moved"))
                checks["c%d body kept" % cyc] = ok_b
    except (OSError, RuntimeError, TimeoutError, IndexError) as e:
        import traceback; traceback.print_exc()
        print("   stopped early:", e, "- game alive:", g.alive()); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("   %-36s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
