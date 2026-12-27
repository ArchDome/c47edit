"""Automated headless test: no full object-table scans for the menu pointer while no menu is up (QUEUE Q7).

c47menu's pointer() (menu.rs) answers "is a menu up, and where is its pointer?" for ~20 features, several times a
frame. While no pointer was shown (any mission) it re-scanned the whole object table (0x40000 slots, 30-60K objects)
every 300 ms: one late frame each time (tasks/notes/perf-c4-1.md). Now, after one full miss, it looks only at the
ZWindows roots' own pointer handles (+0xd2) and a time-sliced sweep of the table (menu.rs "no menu up").

Lockstep, c47menu alone (no ini: defaults), C1_2 reached through the menus (test_checkpoint.to_mission: a level started
straight away has no pause menu). Frames run with real time passing (the 300 ms gate is GetTickCount).
  mission:  ~6 s of play with no menu: full scans (c47menu_ptr_scans bits 0-15) at most MAX_SCANS, while the sweep
            slices run (bits 16-27 grow: the cheap path is the one answering).
  Esc menu: the pause menu's MousePointer (found here by a Python table scan; a second Esc if the first is not
            taken) is the one pointer() hands out (c47menu_ptr_cache) within 2 s of showing.
  closed:   Esc again, ~6 s more play: full scans again at most MAX_SCANS for this part (one is the miss right after the
            menu closes).
Sabotage ([Menu] PointerSweep=0): the old full scan every 300 ms -> ~20 scans per part -> FAIL.
exit 0 = pass
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

RUN_ALONE = True      # real menu route (menu input) + wall-clock plugin logic, as test_checkpoint
MUTATE = [("ini", "c47menu", "Menu", "PointerSweep", "0")]   # menu.rs PTR_SWEEP_ON: the full scan every 300 ms
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PREF = 0x0fcc0000
MAX_SCANS = 2
PLAY_S = 6.0

def shown_pointer(g):
    """The shown MousePointer object (Python scan of the object table), or 0."""
    p = g.p; vt = p.modules()["hitmandlc.dlc"] + 0x0feb3ce0 - PREF
    tab = struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
    for o in tab:
        if not o or o == 0xffffffff: continue
        try:
            if p.u32(o) == vt and p.u32(o + 0x3c) & 0x100000 and p.cstr(p.u32(o + 0x34), 16).startswith("MousePointer"):
                return o
        except OSError: pass
    return 0

def main():
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[ASI])
    res = {}
    try:
        tc.to_mission(g)
        scans = lambda: g.plugin_call(ASI, "c47menu_ptr_scans", ())
        cache = lambda: g.plugin_call(ASI, "c47menu_ptr_cache", ())
        def play(secs):
            t0 = time.time(); end = t0 + secs
            while time.time() < end: g.advance(0.1); time.sleep(0.03)
            return time.time() - t0
        play(3.0)                                                   # the level settles; pointer()'s first full miss
        up0 = shown_pointer(g)
        s0 = scans(); wall = play(PLAY_S); s1 = scans()
        full, sweeps = (s1 & 0xffff) - (s0 & 0xffff), ((s1 >> 16) - (s0 >> 16)) & 0xfff
        print("mission: no pointer shown %s; %.1f s wall: full scans %d, sweep slices %d" % (up0 == 0, wall, full, sweeps))
        res["mission: no menu up"] = up0 == 0
        res["mission: full scans <= %d" % MAX_SCANS] = full <= MAX_SCANS
        def esc_until(up):
            """Esc, then frames until the pause menu's pointer is (not) shown: up to 4 s, a second Esc if not (the
            first one is sometimes not taken, 2026-12-22 run). The pointer object (or 1 = gone), and the Escs used."""
            for k in (1, 2):
                g.press("esc"); t0 = time.time()
                while time.time() - t0 < 4.0:
                    g.advance(0.1); time.sleep(0.03)
                    o = shown_pointer(g)
                    if bool(o) == up: return (o or 1), k
            return 0, 2
        ptr, escs = esc_until(True)
        got = 0; t0 = time.time()
        while ptr and time.time() - t0 < 2.0:                     # pointer() hands out THIS pointer (frames run)
            if cache() == ptr: got = time.time() - t0 or 0.001; break
            g.advance(0.1); time.sleep(0.03)
        s2 = scans()
        print("Esc menu (%d Esc): pointer %#x, pointer() handed it out %s (%.2f s after it showed); full scans meanwhile %d, "
              "root hits %d" % (escs, ptr, bool(got), got, (s2 & 0xffff) - (s1 & 0xffff), (s2 >> 28) - (s1 >> 28)))
        res["Esc menu: pointer() finds the menu pointer"] = bool(ptr) and bool(got)
        gone, escs = esc_until(False)
        print("menu closed: %s (%d Esc)" % (bool(gone), escs))
        res["menu closed"] = bool(gone)
        s3 = scans(); wall = play(PLAY_S); s4 = scans()
        full = (s4 & 0xffff) - (s2 & 0xffff)
        print("closed: %.1f s wall: full scans %d since the menu closed" % (wall, full))
        res["closed: full scans <= %d" % MAX_SCANS] = full <= MAX_SCANS
    finally:
        g.close()
    for k, v in res.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
