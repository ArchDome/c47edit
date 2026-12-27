"""Automated headless test: every F5 makes a NEW save, F9 loads the newest (Q51, owner 12-22: "making a quick save
should not overwrite the last one ... a new save game is created"; tasks/notes/saves-menu.md).

Real route to C1_2 (test_checkpoint.to_mission), Easy, past the limo window. Three states, an F5 after each:
  A: 47 moved +3 m x, health 90;
  B: 47 moved +1.5 m x, health 70, an Uzi given;
  C: 47 back at the start spot, health 50.
(All on the line start -> +3 m x: -3 m x is a 20 m drop in C1_2, 47 died there in the first run.)
Checks:
  - three .sav files (+ .bmp), three different slots, each tagged a quicksave (Head.used bit 16) - the old way wrote
    one slot (99) three times;
  - F9 from a state D (moved again, health 30) loads the NEWEST (C): 47 within 50 cm of C, health 50;
  - each older save loads back its own state through the F6 screen (rows newest first under "+ New save": row 3 = A,
    row 2 = B): A = spot A, health 90, no Uzi; B = spot B, health 70, the Uzi.
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder, real route). Exit 0 = PASS.
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al

RUN_ALONE = True
# mutate.py: QuickNewSlot=0 = the old F5 (one quicksave slot, overwritten) -> one file, F9 = C only -> red
MUTATE = [("ini", "c47menu", "Saves", "QuickNewSlot", "0")]
ASI = tc.ASI
headless.Game.KEYS["f6"] = (0x75, 0x40)
QUICK_TAG = 0x10000
BOTTLE = "SubUzi"                                # an item C1_2 has (test_checkpoint gives it there)

def heads():
    """[(file, slot, used, level)] of every save file (Head: magic ver level diff used slot ...)."""
    out = []
    for f in sorted(ts.save_files()):
        b = open(f, "rb").read(24)
        if len(b) < 24: continue
        magic, ver, level, diff, used, slot = struct.unpack("<6I", b)
        out.append((os.path.basename(f), slot, used, level))
    return out

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    def call(n, *a):
        try: return g.plugin_call(ASI, n, a) or 0
        except TimeoutError: return 0
    checks = {}; P0 = []
    def hp(): return struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
    def has_bottle(): return any("uzi" in nm.lower() for _, nm, _ in tc.inventory(g))
    def state(tag, off, health, bottle=False):
        h = g.hero()
        tc.move(g, h, P0[0] + np.array(off)); g.p.write(h + 0x3024, struct.pack("<i", health))
        if bottle: tc.give(g, BOTTLE)
        tc.run(g, 1.5)
        s = (np.array(g.hero_pos()), hp(), has_bottle())
        print("state %s: 47 at %s, health %d, bottle %s" % (tag, s[0].round(), s[1], s[2]))
        return s
    def f5(tag):
        n0 = call("c47menu_sv_dbg") & 0xff
        g.press("f5")
        for _ in range(20):
            tc.run(g, 0.25)
            if (call("c47menu_sv_dbg") & 0xff) > n0: break
        ok = (call("c47menu_sv_dbg") & 0xff) == n0 + 1
        print("F5 after %s: %s (message %d)" % (tag, "saved" if ok else "NOT SAVED", call("c47menu_sv_msg") & 0xff))
        return ok
    def after_load(tag, want, loads0):
        ok = al.wait_load(g, call, loads0, "C1_2", True, [0])
        tc.run(g, 1.0); g._hero = 0
        p, hv, bt = np.array(g.hero_pos()), hp(), has_bottle()
        d = float(np.linalg.norm(p - want[0]))
        print("after %s: load done %s; 47 %.0f cm from the saved spot, health %d (want %d), bottle %s (want %s)"
              % (tag, ok, d, hv, want[1], bt, want[2]))
        return ok and d < 50 and hv == want[1] and bt == want[2]
    try:
        tc.to_mission(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 3.0); tc.wait_limo(g)
        P0.append(np.array(g.hero_pos()))
        A = state("A", [300.0, 10.0, 0.0], 90); checks["F5 A"] = f5("A")
        B = state("B", [150.0, 10.0, 0.0], 70, bottle=True); checks["F5 B"] = f5("B")
        C = state("C", [0.0, 10.0, 0.0], 50); checks["F5 C"] = f5("C")
        hs = heads()
        for f, slot, used, lv in hs: print("  %s slot %d used %#x level %#x" % (f, slot, used, lv))
        bmps = ts.save_files("bmp")
        checks["three saves, three slots"] = len(hs) == 3 and len({s for _, s, _, _ in hs}) == 3 and len(bmps) == 3
        checks["each tagged a quicksave"] = len(hs) == 3 and all(u & QUICK_TAG for _, _, u, _ in hs)
        if len(hs) != 3:                                 # (the old overwrite: one file - nothing to load back; fail fast)
            print("not three saves: the loads are skipped")
            for k in ("F9 loads the newest (C)", "save A loads its own state", "save B loads its own state"): checks[k] = False
            raise StopIteration
        state("D", [225.0, 10.0, 0.0], 30)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["F9 loads the newest (C)"] = after_load("F9", C, loads0)
        for tag, row, want in (("A", 3, A), ("B", 2, B)):
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.press("f6"); tc.run(g, 1.5)
            st = call("c47menu_sv_state"); print("F6 screen: state %#x, rows %d" % (st, (st >> 16) & 0xff))
            for _ in range(row): g.press("arrowdown"); tc.run(g, 0.3)
            g.take_log(); g.press("enter"); tc.run(g, 0.3)
            checks["save %s loads its own state" % tag] = after_load("save " + tag, want, loads0)
        checks["no file overwritten or added by the loads"] = len(heads()) == 3
        checks["game alive at the end"] = g.alive()
    except StopIteration: pass
    except (OSError, RuntimeError, TimeoutError):
        import traceback; traceback.print_exc(); checks["ran to the end"] = False
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
