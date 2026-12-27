"""Automated headless test: a loose item whose re-drop is lost during a load is made good (saves.rs witems_verify;
tasks/notes/saves-hunt-1224.md, "two dropped Berettas lost by a load").

A load makes a saved loose item the fresh level lacks by giving 47 the template and telling him to drop it. Nothing
looked whether he did: when the drop did not happen (messy C1_4 12-24: 47 drawing his gun, under fire) the item stayed
with him and the load's inventory check then took it away as surplus - gone from the world and from 47.

As test_saves_items (C1_2, real route, Easy): 47 drops his Hardballer, walks 6 m off, saves, loads. Here the load's
own drop is lost on purpose (c47menu_sv_skip 4096). Expected 9 s after the load:
  - exactly one Hardballer in the world, within 1 m of where it lay at the save, none in 47's inventory;
  - the check found it missing and sent the drop again (c47menu_sv_items_fix: missing >= 1, drops >= 1).
MUTATE: [Saves] ItemsVerify=0 = no check -> red (no Hardballer in the world).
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
from item_msg_probe import send, inv

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "ItemsVerify", "0")]
ASI = tc.ASI


def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        tc.to_mission(g); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 0)
        hb = [w for w, m in inv(g) if m == "Hardballer"]
        if not hb: raise RuntimeError("47 has no Hardballer")
        send(g, "MSG_DROPITEM", g.p.u32(hb[0] - 4)); tc.run(g, 3.5)
        tc.move(g, g.hero(), np.array(g.hero_pos()) + np.array([0.0, 10.0, 600.0])); tc.run(g, 1.0)
        w0 = world(g); hb_at = [p for m, p in w0 if m == "Hardballer"]
        print("at the save: Hardballers in the world %s; inventory %s" % ([p.round() for p in hb_at], sorted(m for _, m in inv(g))))
        checks["one Hardballer lay in the world at the save"] = len(hb_at) == 1 and "Hardballer" not in [m for _, m in inv(g)]
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; fix0 = call("c47menu_sv_items_fix")
        call("c47menu_sv_skip", 4096)                         # the load's own drop of a made item is lost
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
            tc.run(g, 0.25)
        checks["load done"] = done
        tc.run(g, 9.0)                                        # the check 1.5 s after the load, its drop ~3 s to land
        g._hero = 0
        w1 = world(g); items = sorted(m for _, m in inv(g)); dbg = call("c47menu_sv_items"); fix = call("c47menu_sv_items_fix") - fix0
        hb1 = [p for m, p in w1 if m == "Hardballer"]
        off = float(np.linalg.norm(hb1[0] - hb_at[0])) if hb1 and hb_at else None
        print("after the load: Hardballers in the world %s (%s cm from the saved spot); inventory %s" % ([p.round() for p in hb1], None if off is None else round(off), items))
        print("plugin: restore kept %d, moved %d, made %d, taken %d; check found missing %d, drops sent again %d, given again %d" % (
              dbg & 0xff, (dbg >> 8) & 0xff, (dbg >> 16) & 0xff, dbg >> 24, fix & 0xff, (fix >> 8) & 0xff, (fix >> 16) & 0xff))
        checks["the load made the Hardballer (its drop was the lost one)"] = (dbg >> 16) & 0xff >= 1
        checks["exactly one Hardballer in the world"] = len(hb1) == 1
        checks["none in 47's inventory"] = "Hardballer" not in items
        checks["it lies within 1 m of the saved spot"] = off is not None and off < 100.0
        checks["the check found it missing and sent the drop again"] = (fix & 0xff) >= 1 and ((fix >> 8) & 0xff) >= 1
    except (OSError, RuntimeError) as e:
        print("the test stopped early:", e)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 8 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
