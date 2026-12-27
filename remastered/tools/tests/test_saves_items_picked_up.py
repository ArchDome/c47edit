"""Automated headless test: an item 47 picks up himself right after a load stays with him (saves.rs sv_note_pick /
witems_verify, checkpoint.rs ck_items_trim; tasks/notes/a3-review2.md finding 3).

For a few seconds after a load the plugin checks that every saved loose item is in the world. One the player had just
picked up counted as lost: 47 was told to drop it again, or it was taken from him as surplus.

As test_saves_items_lost_drop (C1_2, real route, Easy): 47 drops his Hardballer, walks 6 m off, saves with the level's
R93Tactical lying in the street, loads. The load's own drop of the Hardballer is lost on purpose (c47menu_sv_skip
4096), so the check runs several rounds; as soon as the load is done 47 picks up the R93 (MSG_PICKUPITEM, the message
the game's own pickup sends). Expected 9 s after the load:
  - the pickup was noticed (c47menu_sv_picks 1);
  - one R93Tactical in 47's inventory, none in the world;
  - the check still did its work: one Hardballer in the world, none in 47's inventory.
MUTATE: c47menu_sv_skip 16384 = the pickup is not noticed -> red.
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, menu route). Exit 0 = PASS.
"""
import glob, os, shutil, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
from test_saves_items import world
from world_items_probe import wrappers
from item_msg_probe import send, inv

RUN_ALONE = True
MUTATE = [("const", "NOT_NOTICED", 16384)]
NOT_NOTICED = 0
DROP_LOST = 4096
ASI = tc.ASI


def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    names = lambda: sorted(m for _, m in inv(g))
    checks = {}
    try:
        tc.to_mission(g); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 0)
        hb = [w for w, m in inv(g) if m == "Hardballer"]
        if not hb: raise RuntimeError("47 has no Hardballer")
        send(g, "MSG_DROPITEM", g.p.u32(hb[0] - 4)); tc.run(g, 3.5)
        tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([0.0, 10.0, 600.0])); tc.run(g, 1.0)
        w0 = [m for m, _ in world(g)]
        print("at the save: world %s; inventory %s" % (sorted(w0), names()))
        checks["R93 and Hardballer lay in the world at the save"] = w0.count("R93Tactical") == 1 and w0.count("Hardballer") == 1
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; fix0 = call("c47menu_sv_items_fix")
        call("c47menu_sv_skip", DROP_LOST | NOT_NOTICED)
        g.press("f6"); tc.run(g, 1.2); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []
        for i in range(240):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60; done = False
        while time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: done = True; break
            tc.run(g, 0.1)
        checks["load done"] = done
        g._hero = 0
        r93 = [w for w in wrappers(g) if w[2] == "R93Tactical" and w[3] not in ("ROOT", "Hero")]
        if not r93: raise RuntimeError("no R93 in the world after the load")
        if "R93Tactical" in names(): raise RuntimeError("47 has an R93 before his pickup")
        send(g, "MSG_PICKUPITEM", r93[0][8]); t0 = time.time(); at = None
        while time.time() - t0 < 9:
            tc.run(g, 0.25)
            if at is None and "R93Tactical" in names(): at = time.time() - t0; print("the R93 is in 47's inventory %.1f s after the pickup began" % at)
        w1 = [m for m, _ in world(g)]; items = names(); fix = call("c47menu_sv_items_fix") - fix0
        try: picks = call("c47menu_sv_picks")
        except KeyError: picks = 0                             # a plugin from before 12-24
        print("after the load: world %s; inventory %s" % (sorted(w1), items))
        print("plugin: pickups noticed %d; check found missing %d, drops sent %d, given %d" % (picks, fix & 0xff, (fix >> 8) & 0xff, (fix >> 16) & 0xff))
        checks["47 had the R93 in hand while the check ran (< 3 s)"] = at is not None and at < 3.0
        checks["the pickup was noticed"] = picks == 1
        checks["one R93 in 47's inventory, none in the world"] = items.count("R93Tactical") == 1 and "R93Tactical" not in w1
        checks["the lost Hardballer is back in the world, not with 47"] = w1.count("Hardballer") == 1 and "Hardballer" not in items
    except (OSError, RuntimeError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 7 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
