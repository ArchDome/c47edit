"""Automated headless test: C5_1's faster elevator door (test_c5_1_elevator_door) is set again after a load and after
every restart (elevator.rs c5_doors; tasks/notes/fable-weapons-1224.md 4).

The plugin looked for the door once per 47 and knew him by his address. Measured 12-24: after three loads and three
restarts (F11 twice) the last three 47s had one address, and the new doors of the last two kept the stock 0.78 s.
Real route (level list -> briefing laptop -> C5_1). The slide time of the car's door (LiftA) must be 0.35 at the start,
after 1 load (F5, F9) and after each restart: 3, or more (at most 8) until 47 got one address twice in a row. Each line prints 47's address: the fault needs the SAME one twice in
a row (a matter of luck), so a run in which that never happened proves nothing and fails as "not tried".
MUTATE env C47MENU_DOOR_KEEP=1 = the old way.
python tests/test_c5_1_elevator_restart.py
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc, test_saves as ts
from test_quick_restart import f10 as f11
from test_c5_1_elevator_door import VC, VDOOR

RUN_ALONE = True      # real menu route, the saves folder, wall-clock key presses by the plugin
MUTATE = [("env", "C47MENU_DOOR_KEEP", "1")]
PLUG = os.path.join(TOOLS, "test-results", "c5_1_doors_plugins")

def door_times(g):
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; out = []
    nm = lambda p: g.p.read(g.p.u32(p + 0x34), 40).split(b"\0")[0]
    for (p,) in struct.iter_unpack("<I", g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)):
        if p in (0, 0xffffffff): continue
        try:
            if g.p.u32(p) != VC + rb: continue
            d = g.p.u32(p + 8)
            if g.p.u32(d) != VDOOR + rb: continue
            room = g.p.u32(g.p.u32(d + 8) + 0x44)
            if nm(room) == b"LiftA" and nm(g.p.u32(room + 0x44)).startswith(b"C5-1"):
                out.append(round(struct.unpack("<f", g.p.read(d + 0xc, 4))[0], 2))
        except OSError: pass
    return out

def main():
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(tc.ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\n[Saves]\nEnabled=1\n")
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    rows = []
    g = headless.Game(None, timeout=240, lock=True, own_profile=True, plugins=[asi], cmds=["god 1", "invisible 1"])
    g.KEYS["f5"] = (0x74, 0x3F); g.KEYS["f9"] = (0x78, 0x43)
    loads = lambda: (g.plugin_call(asi, "c47menu_sv_dbg") >> 8) & 0xff
    def look(tag):
        t = time.time()
        while time.time() - t < 7: g.advance(1)                  # the plugin looks every 2 s of REAL time
        g._hero = 0; rows.append((tag, g.hero(), door_times(g))); print("%-10s 47 %#x, door slide time(s) %s" % rows[-1], flush=True)
    # The plugin clicks the laptop's power button with 30 ms of REAL time between down and up; in lockstep both can fall
    # into one frame and the click is lost (12-25: blind Escs ended in a menu, where F11 is ignored on purpose). So: Esc,
    # real time, look; again until no menu is up. Only then the Esc for the intro.
    menu = lambda: (g.plugin_call(asi, "c47menu_sv_state") >> 1 | g.plugin_call(asi, "c47menu_laptop_up")) & 1
    def close_menu():
        for n in range(12):
            if not menu():
                tc.run(g, 0.7)
                if not menu(): return True
            g.press("esc"); tc.run(g, 1.5)
        return not menu()
    def into_mission():
        if not close_menu(): raise SystemExit("FAIL: the laptop does not close")
        g.advance(6.0); g.press("esc"); g.advance(3.0); g._hero = 0
        if not close_menu(): raise SystemExit("FAIL: a menu stays up in the mission")
        for c in ("god 1", "invisible 1"): g.cmd(c)
    loaded = False; alive = False
    try:
        g.capture_log(); g.menu_start_level("C5_1"); into_mission(); look("start")
        for _ in range(10):                                      # (the intro's scenes refuse a save for a while)
            g.press("f5"); tc.run(g, 2.0)
            if glob.glob(os.path.join(ts.SAVES, "*.sav")): break
            tc.run(g, 4.0)
        n = loads(); g.press("f9"); end = time.time() + 90
        while time.time() < end and not loaded:
            tc.run(g, 0.5); loaded = loads() > n and (g.plugin_call(asi, "c47menu_sv_state") >> 28) & 0xf == 0
        look("load")
        for i in range(8):
            if i >= 3 and any(a[1] == b[1] for a, b in zip(rows, rows[1:])): break
            g.take_log(); f11(g); g.advance(1.0); f11(g); seen = []
            for _ in range(480):
                g.advance(0.25); time.sleep(0.25); seen += [l.strip() for l in g.take_log() if "cene" in l]
                if any("Prescene push" in s for s in seen) and any(s.endswith("C5_1_Laptop") for s in seen[-2:]): break
            else: print("restart %d: no briefing laptop, scenes %s" % (i + 1, seen[-4:])); break
            g.advance(2.0); into_mission(); look("restart %d" % (i + 1))
        alive = g.alive()
    finally:
        g.close()
    same = sum(a[1] == b[1] for a, b in zip(rows, rows[1:]))
    fast = [bool(d) and all(t == 0.35 for t in d) for _, _, d in rows]
    print("load done %s; new copies in which 47 kept his address: %d%s; door 0.35: %s" % (loaded, same, "" if same else " (NOT TRIED)", fast))
    ok = loaded and alive and len(rows) >= 5 and all(fast) and same > 0
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
