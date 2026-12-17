"""Probe (soak lane, not a test): does a load restore a giveall inventory by itself, or does Game(cmds=["giveall"])'s
ini ConsoleCmd run again at each level start and hide that? C1_2 real route, no ConsoleCmd: console giveall at run
time, count the inventory, F5, F9, count again; then the same with the ConsoleCmd. Muted, posted input only."""
import os, sys, time
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, os.path.join(T, "tests")); sys.path.insert(0, os.path.join(T, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_playthrough_messy as M

def names(g):
    return sorted(n for _, n, _ in M.safe_inventory(g) if not M.is_pool(n))

def one(cmds):
    import shutil; shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI], cmds=cmds)
    call = lambda n, *a: g.plugin_call(tc.ASI, n, a)
    try:
        al.to_level(g, al.ROW["C1_2"], True); call("c47menu_sv_set_difficulty", 0)
        print("cmds %s: at the start %d items" % (cmds, len(names(g))))
        if not cmds:
            for k in range(3):
                g.cmd("giveall"); tc.run(g, 2.0); print("   after console giveall #%d: %d items" % (k + 1, len(names(g))))
        tc.wait_limo(g)
        a = names(g); g.press("f5"); tc.run(g, 2.0)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; t = time.time(); g.press("f9"); tc.run(g, 0.3)
        ok = al.wait_load(g, call, loads0, "C1_2", True, [0]); g._hero = 0; tc.run(g, 7.0)
        b = names(g)
        lost = list(a); [lost.remove(x) for x in b if x in lost]
        print("   F5 with %d items; load done %s in %.0f s; after it %d items; lost %s" % (len(a), ok, time.time() - t, len(b), lost))
    finally:
        g.close()

if __name__ == "__main__":
    one([])
    one(["giveall"])
