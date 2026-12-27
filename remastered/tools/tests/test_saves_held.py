"""Automated headless test (saves-solid milestone: held item): after a quickload 47 holds what he held at the quicksave
- a gun, the fibre wire, or nothing (holstered) - and still holds it 8 s later.

Route: menu -> C1_4 (row 4) -> laptop -> power, Easy, god mode, invisible, giveall, keep_alive. The item bar's rows
are read once (PageDown steps it; test_quick_items.bar_row). Three rounds, each: take the round's item from the bar
(a click), F5, take ANOTHER item (so the load has to change it back), F9 (al.wait_load), then 47's hand is read at
+3 s and +8 s (hero+0x4c -> its model's name; c47menu_ck_held: 1 in hand already, 2 put away, 3 taken out, 4 not
found).
  round 1: an SMG / rifle (the first Sub* / Rifle* row), switched to the Hardballer before the load
  round 2: the fibre wire (CloseCombatPianoWire), switched to the Hardballer
  round 3: nothing (InvNothing = holster), switched to the Hardballer
Pass: every round's load finished and the hand matches the save at +3 s and +8 s; the game lives.  RUN_ALONE (~8 min)."""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_quick_items as Q

RUN_ALONE = True
# mutate.py: saves off -> red at "quicksave written" / "load done". Setup-level only: held_restore (saves.rs:1010) has
# no switch and no SV_SKIP bit
MUTATE = [("feature_off", "saves")]
ASI = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI

def rows(g):
    """The item bar's rows in order (one lap of PageDown)."""
    out = []
    g.press("pagedown"); g.step(3)
    for _ in range(60):
        r = Q.bar_row(g)[1]
        if r is None: g.press("pagedown"); g.step(3); continue
        if out and r == out[0]: break
        out.append(r); g.press("pagedown"); g.step(3)
    g.advance(3.0)                                       # (no Esc: it would open the pause menu) the bar closes on its own
    return out

def saves():
    return {f: os.path.getmtime(f) for f in glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)}

def take(g, row):
    g.press("pagedown"); g.step(3)
    for _ in range(60):
        if Q.bar_row(g)[1] == row: break
        g.press("pagedown"); g.step(3)
    else: return None
    Q.click(g); g.advance(1.5)
    return Q.in_hand(g, g.hero())

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        tc.run(g, 3.0); tc.keep_alive(g)
        rs = rows(g)
        print("  item bar rows: %s" % rs)
        long_gun = next((r for r in rs if r.startswith(("Sub", "Rifle"))), None)
        rounds = [(long_gun, "GunHardBaller"), ("CloseCombatPianoWire", "GunHardBaller"), ("InvNothing", "GunHardBaller")]
        for k, (item, other) in enumerate(rounds, 1):
            tag = "round %d (%s)" % (k, item)
            if item is None or item not in rs: checks["%s: on the bar" % tag] = False; continue
            held = take(g, item); tc.run(g, 1.0); held = Q.in_hand(g, g.hero())
            try: inv0 = sorted(nm for _, nm, _ in tc.inventory(g))
            except Exception: inv0 = []
            g.advance(3.0)                                   # the bar closes on its own (F5 / F9 while it is up: seen unanswered)
            wrote = False
            for tries in range(5):
                old = saves(); g.press("f5"); tc.run(g, 1.5); new = saves()
                wrote = any(f not in old or new[f] > old[f] for f in new)
                if wrote: break
                print("  F5 not saved (try %d): sv_f5 %d, sv_msg %#x, blocked %d" % (tries + 1, call("c47menu_sv_f5"), call("c47menu_sv_msg"), call("c47menu_sv_blocked")))
                tc.run(g, 2.0)
            checks["%s: quicksave written" % tag] = wrote
            switched = take(g, other); g.advance(3.0)
            print("  %s: in hand at the save %r, switched to %r" % (tag, held, switched))
            checks["%s: set-up (held, then switched)" % tag] = held is not None and switched not in (None, held)
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, call, loads0, "C1_4", True, [0]) and g.alive()
            checks["%s: load done" % tag] = done
            if not done: break
            g._hero = 0; tc.run(g, 3.0)
            h3 = Q.in_hand(g, g.hero()); tc.run(g, 5.0); h8 = Q.in_hand(g, g.hero())
            print("  %s: after the load in hand %r (+3 s), %r (+8 s); ck_held %s" % (tag, h3, h8, call("c47menu_ck_held")))
            checks["%s: same item in hand after the load (+3 s and +8 s)" % tag] = h3 == held and h8 == held
            if not (h3 == held and h8 == held):
                try:
                    inv1 = sorted(nm for _, nm, _ in tc.inventory(g))
                    print("    inventory at the save %s" % inv0)
                    print("    inventory now         %s" % inv1)
                    print("    missing %s, extra %s; ck_items %#x, sv_items %#x" % (sorted(set(inv0) - set(inv1)), sorted(set(inv1) - set(inv0)),
                          call("c47menu_ck_items") or 0, call("c47menu_sv_items") or 0))
                except Exception as e: print("    inventory: %r" % e)
        checks["alive"] = g.alive()
    except Exception as e:
        import traceback; traceback.print_exc()
        print("  error: %s" % e)
    finally:
        g.close()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    ok = bool(checks) and all(checks.values()) and len(checks) == 13
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
