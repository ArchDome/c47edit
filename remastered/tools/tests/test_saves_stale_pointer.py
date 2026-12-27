r"""A remembered menu pointer that is no longer one must not hold an F9 back (12-26, review of the dead F9s in
test_door_search_loads, laptop run: F9 from round 10 on did nothing, F11 and K fine).

input.rs menu_up_worker trusts the remembered pointer (menu.rs PTR_CACHE) on its vtable and SHOWN bit alone; menu.rs
pointer() also wants its name and a root, and keeps the cache when that fails. A freed laptop pointer that still looks so
read "no menu" for the key (the F9 taken, SV_PEND set) and "menu up" for the saves worker: the load never started and 8 s
later "That save could not be loaded" (sv_err 1). menu.rs pointer_real_worker asks the cache's yes once more in the
object table.

C1_4 from the menu, Easy. F5. Then a stale pointer made by hand (game memory: the MousePointer vtable, SHOWN, no name)
remembered with c47menu_ptr_set, and F9: the load must be carried out (and the worker's look counted, c47menu_ptr_freed).
Then a menu really open: the pause menu up, F9 must say "Close the menu to load" and not load; closed again, F9 loads.
MUTATE: [Saves] WorkerPointerLook=0 = as before -> "F9 over a stale pointer loads" red (sv_err 1).
Muted, hidden desktop, posted keys only. RUN_ALONE (saves folder).  python tests/test_saves_stale_pointer.py
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc, test_saves_c1_4 as sc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "WorkerPointerLook", "0")]
ASI = os.environ.get("C47_ASI", tc.ASI)
VT_POINTER, SHOWN, PREF_BASE = 0x0feb3ce0, 0x00100000, 0x0fcc0000          # menu.rs, lib.rs
MENU_LOAD = 34                                                             # saves.rs MSG_MENU_LOAD

def main():
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        for _ in range(5):                                  # a remote call can time out while a load holds the loader lock
            try: return g.plugin_call(ASI, n, a)
            except TimeoutError: g.step(3)
        return g.plugin_call(ASI, n, a)
    loads = lambda: (call("c47menu_sv_dbg") >> 8) & 0xff
    menu = lambda: call("c47menu_sv_state") >> 1 & 1
    def pause(want):
        n = 0
        while menu() != want and n < 4: g.press("esc"); tc.run(g, 1.5); n += 1
        return menu() == want
    res = {}
    def check(name, ok, info=""): res[name] = bool(ok); print("%-55s %s  %s" % (name, "ok" if ok else "FAIL", info), flush=True)
    try:
        sc.to_level(g); tc.wait_ready(g, False); call("c47menu_sv_set_difficulty", 0); g.cmd("god 1"); g.cmd("invisible 1"); tc.run(g, 3)
        g.press("f5"); tc.run(g, 2.0)
        check("F5 saved", call("c47menu_sv_f5") == 6, "sv_f5 %d" % call("c47menu_sv_f5"))   # 6 = written (saves.rs SV_F5)
        # ---- the stale pointer: right vtable, SHOWN, no name (+0x34 = 0): pointer() sees no menu, the old worker look one
        fake = g.remote.alloc(bytes(0x100))
        vt = VT_POINTER - PREF_BASE + g.p.modules()["hitmandlc.dlc"]
        g.p.write(fake, struct.pack("<I", vt)); g.p.write(fake + 0x3c, struct.pack("<I", SHOWN))
        call("c47menu_ptr_set", fake); tc.run(g, 0.5)
        live = call("c47menu_ptr_live")
        check("the stale pointer is remembered, no menu up", call("c47menu_ptr_cache") == fake and live == 0 and menu() == 0, "ptr_live %d" % live)
        fr0 = call("c47menu_ptr_freed"); err0 = call("c47menu_sv_err"); l0 = loads(); n0 = call("c47menu_sv_f9_n") & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.5)
        taken = (call("c47menu_sv_f9_n") & 0xff) > n0
        ok = sc.wait_load(g, call, l0, "stale")
        err = call("c47menu_sv_err")
        check("F9 over a stale pointer loads", taken and ok and loads() > l0 and err != 1,
              "F9 taken %s, load done %s, sv_err %d -> %d" % (taken, ok, err0, err))
        check("the worker found the pointer stale", call("c47menu_ptr_freed") > fr0, "ptr_freed %d -> %d" % (fr0, call("c47menu_ptr_freed")))
        tc.run(g, 2.0); g._hero = 0; tc.wait_ready(g, False); g.cmd("god 1"); g.cmd("invisible 1"); tc.run(g, 3)
        # ---- a menu really open: F9 still waits (says so) and does not load
        up = pause(1); l1 = loads(); g.press("f9"); tc.run(g, 0.5); m = call("c47menu_sv_msg") & 0xff; tc.run(g, 4.0)
        check("menu open: F9 'Close the menu to load', no load", up and m == MENU_LOAD and loads() == l1 and menu() == 1,
              "menu %d, message %d, loads %d -> %d" % (up, m, l1, loads()))
        pause(0); tc.wait_ready(g, False); tc.run(g, 2.5)
        l2 = loads(); g.take_log(); g.press("f9"); ok = sc.wait_load(g, call, l2, "after the menu")
        check("menu closed: F9 loads", ok and loads() > l2, "load done %s" % ok)
    finally:
        g.close()
    bad = [k for k, v in res.items() if not v]
    print("FAIL: %s" % bad if bad else "PASS"); sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
