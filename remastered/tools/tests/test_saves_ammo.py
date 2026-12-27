"""Automated headless test: a load gives 47's guns back their reserve ammo, and he can fire after it (saves-solid
audit; C5_1's test_syringe_sleep_saves found every gun at 0 reserve after a load - 47 fired 0 shots).

Route: menu -> C1_4 (row 4) -> laptop -> power, Easy, god mode, keep_alive, giveall. Reserves are set to distinct
numbers (Hardballer 37, every other gun 50 + its index), one shot is fired (the baseline: posted clicks fire), F5;
then every reserve is set to 3, F9. Checks: the load finished, every gun's reserve is back to its saved number, the
Hardballer taken from the item menu fires (c47menu_shots moves), the game lives.
python tests/test_saves_ammo.py [--level C1_2]
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_quick_items as Q
import test_saves_item_menu as IM

RUN_ALONE = True
# mutate.py: SV_SKIP 64 = the load's step 2 left out (checkpoint.rs: ck_ammo + the body correction, c47menu_sv_skip)
# -> red at "every gun's reserve as saved"
MUTATE = [("const", "SV_SKIP", 64)]
SV_SKIP = 0
ASI = tc.ASI
LEVEL = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_4"
NOT_GUNS = ("Stungun", "PianoWire", "Binoculars", "PoisonInjection", "AntiDope", "Key", "LAMP", "Group", "ChildrensBook",
            "RubberDuck", "Teddybear")

def guns(g):
    """{model name: (wrapper, reserve)} of the guns 47 carries."""
    return {nm: (w, a) for w, nm, a in tc.inventory(g) if not any(nm.startswith(x) for x in NOT_GUNS)}

def fire(g, call, n=3):
    """n left clicks at the window centre (the game re-activated first, as test_syringe_sleep does); shots fired."""
    u32 = headless.u32
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    centre = ((r.bottom // 2) << 16) | (r.right // 2)
    s0 = (call("c47menu_shots") or 0) >> 16
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.5)   # raise the gun
    for _ in range(n):                                     # then hold the button (test_fire_mode_label's burst)
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(1.0); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.6)
    return ((call("c47menu_shots") or 0) >> 16) - s0

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW[LEVEL], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0)
        tc.keep_alive(g)
        gs = guns(g)
        want = {}
        for i, (nm, (w, a)) in enumerate(sorted(gs.items())):
            n = 37 if nm == "Hardballer" else 50 + i
            tc.set_reserve(g, w, n); want[nm] = n
        tc.run(g, 0.5)
        print("  guns %s" % sorted(gs))
        checks["giveall gave guns"] = len(want) >= 3 and "Hardballer" in want
        got = IM.take(g, "GunHardBaller"); tc.run(g, 1.0)
        shots = fire(g, call)
        print("  before the save: in hand %s, fired %d" % (got, shots))
        checks["47 fires before the save (baseline)"] = shots >= 1
        saved = {nm: a for nm, (w, a) in guns(g).items()}     # (the shots above came out of the clip / reserve)
        print("  reserves at the save %s" % saved)
        g.press("f5"); tc.run(g, 1.5)
        for nm, (w, a) in guns(g).items(): tc.set_reserve(g, w, 3)
        tc.run(g, 0.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        done = al.wait_load(g, call, loads0, LEVEL, True, [0])
        checks["load done"] = bool(done) and g.alive()
        if checks["load done"]:
            tc.run(g, 3.0); g._hero = 0
            after = {nm: a for nm, (w, a) in guns(g).items()}
            p = call("c47menu_ck_pools") or 0
            print("  reserves after the load %s (ck_items %#x, ammo pools made %d, still wrong %d)" % (after, call("c47menu_ck_items") or 0, p & 0xffff, p >> 16))
            # the Ammo* items themselves are not listed after a load (their pools are made again, unlisted): the guns' reserves count
            bad = {nm: (saved[nm], after.get(nm)) for nm in saved if not nm.startswith("Ammo") and after.get(nm) != saved[nm]}
            if bad: print("  WRONG reserves (saved, after): %s" % bad)
            checks["every gun's reserve as saved"] = not bad
            got = IM.take(g, "GunHardBaller"); tc.run(g, 1.0)
            shots = fire(g, call)
            print("  after the load: in hand %s, fired %d" % (got, shots))
            checks["47 fires after the load"] = shots >= 1
        checks["alive"] = g.alive()
    except Exception as e:
        import traceback; traceback.print_exc()
        print("  error: %s" % e)
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    ok = bool(checks) and all(checks.values()) and len(checks) == 6
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
