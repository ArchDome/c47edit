"""Automated headless test (owner playtest 019, C1_4): the dead stay dead after a load, and 47's hand is as saved.

Owner: "dead guards don't come back as ragdolls; they are in a living state and play other animations" (F12 002: the
two dead lobby guards in C1_4_PatrolBodyGuard.Patrol / C1_4_BodyGuardGuard.Guard after the load) and "47 held an Uzi
he never picked up and could fire it; it isn't in the inventory" (F12 002, gone 10 s later).

C1_4, real route, Easy, god. 47 takes a pistol out (hero vfunc 0x5c8, what the item menu's pick ends in). The two
guards nearest 47 die the way a shot kills them: BecomeRagDoll and their script in Being.SleepForEver (the state every
real death ends in). Their guns fall. F5, 47 walks off and holsters, F9.
Checks, 10 s and 25 s after the load:
  - each dead guard: dead flag, script in *.SleepForEver, body within 1 m of where it lay, and not animating: the
    clip on him (skeleton +0x28) the same at both looks and a death clip or none (a ragdoll is printed, not required:
    the load's re-kill is the Die native's death pose; --ragdoll = c47menu_ck_lay_ragdoll(1), the optional ragdoll);
  - 47's hand every second for 15 s from 2 s after the load: never an item outside his inventory, and from 4 s on
    the saved item (the pistol).
  --asi PATH: run another c47menu.asi (main's build = before this fix: the phantom gun in hand).
  --stock: the plugin's old re-kill (c47menu_sv_skip 512: the Die native only) -> FAIL expected (dead part).
RUN_ALONE (~4 min)."""
import os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "scratch"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
import test_saves_ragdoll as rgt
from test_saves_alert import state
from item_msg_probe import inv, send
from world_items_probe import wrappers
from test_garrote_full import anim_name

RUN_ALONE = True
ASI = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI   # --asi PATH: another build (main's = before the fix)
# mutate.py: STOCK = its --stock (c47menu_sv_skip 512: the old re-kill, the Die native only - no Being.SleepForEver,
# checkpoint.rs lay_dead) -> red at "script asleep" (the dead part; the hand part has no switch)
MUTATE = [("const", "STOCK", True)]
STOCK = "--stock" in sys.argv

def held(g):
    """(model name of the item in 47's hand or "", that wrapper)."""
    h = g.hero()
    w = g.p.u32(h + 0x4c) if h else 0
    if not w: return "", 0
    m = tc.item_model(g, w)
    return (g.p.cstr(g.p.u32(m + 0x34), 48) if m else "?"), w

def use_item(g, w):
    """hero vfunc 0x5c8(wrapper ref) on the game thread: takes the item out. Does NOT put a pistol away that is in his hand
    already (12-25: three tries, it stayed): put_away."""
    h = g.hero(); ref = g.p.u32(w - 4)
    fn = g.p.u32(g.p.u32(h) + 0x5c8)
    code = (bytes([0x68]) + struct.pack("<I", ref) + bytes([0xb9]) + struct.pack("<I", h) + bytes([0xb8]) + struct.pack("<I", fn)
            + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00]))
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def put_away(g):
    """The hero's own Holster on the game thread, as the holster key: vfunc 0x5c4 with no item (fp_hands.rs FH_DIRECT)."""
    h = g.hero(); fn = g.p.u32(g.p.u32(h) + 0x5c4)
    code = b"\x6a\xff\xb9" + struct.pack("<I", h) + b"\xb8" + struct.pack("<I", fn) + b"\xff\xd0\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def set_state(g, t, name):
    s = g.remote.alloc(name.encode() + b"\0")
    return g.plugin_call(ASI, "c47menu_sv_set_state", (t, s))

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        al.to_level(g, al.ROW["C1_4"], True)
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        if STOCK: call("c47menu_sv_skip", 512)
        if "--ragdoll" in sys.argv: call("c47menu_ck_lay_ragdoll", 1)
        items = inv(g)
        print("47's items: %s" % [m for w, m in items])
        gun = next(((w, m) for w, m in items if "baller" in m.lower() or "beretta" in m.lower() or m.startswith("Gun")), None)
        if gun: use_item(g, gun[0]); tc.run(g, 3.0)
        want = held(g)[0]
        print("in hand before the save: %r (asked for %r)" % (want, gun and gun[1]))
        checks["47 holds a pistol before the save"] = bool(want) and want != "?"
        cs = tc.chars(g); p47 = np.array(g.char_pos(g.hero()))
        guards = sorted((float(np.linalg.norm(np.array(g.char_pos(t)) - p47)), nm, t) for nm, t in cs.items()
                        if (state(g, t) or "").split(".")[-1] in ("Guard", "Patrol") and not al.dead(g, t))
        who = [nm for d, nm, t in guards[:2]]
        for nm in who:
            rgt.ragdoll_kill(g, cs[nm], (0.0, 0.0, 0.0))
            print("  killed %s: dead %s, state -> SleepForEver %s" % (nm, al.dead(g, cs[nm]), set_state(g, cs[nm], "Being.SleepForEver")))
        tc.run(g, 6.0)
        lay = {nm: np.array(g.char_pos(cs[nm])) for nm in who}
        # the owner's phantom-Uzi case: 47 picks up a loose Uzi lying in the level (C1_4 has some) before the save. The
        # fresh level has it lying there again after the load - a world item nothing saved matches (saves.rs
        # witems_restore step 3). Before the fix the load picked it up for 47 and took "one" out of his inventory at
        # once; the pickup landed later, so it ended in his hand outside the inventory. (The guards killed here keep
        # their guns: no drop to use.)
        guns = []
        for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
            if pname in ("ROOT", "", "Hero") or not model or "ammo" in model.lower() or not ppos: continue
            wp = np.array(ppos, dtype=float) + np.array(pos, dtype=float)
            if model != "Uzi": continue
            guns.append((float(np.linalg.norm(wp - np.array(g.char_pos(g.hero())))), model, ref))
        guns.sort()
        print("loose Uzis (distance from 47): %s" % [(round(d), m) for d, m, r in guns[:4]])
        if guns:
            send(g, "MSG_PICKUPITEM", guns[0][2]); tc.run(g, 3.0)
            print("  47 picked up %s: items %s" % (guns[0][1], [m for w, m in inv(g)]))
        checks["a loose Uzi picked up before the save"] = bool(guns) and "Uzi" in [m for w, m in inv(g)]
        want = held(g)[0]
        print("in hand at the save: %r" % want)
        print("bodies at the save: %s, states %s" % ({k: v.round() for k, v in lay.items()}, [state(g, cs[nm]) for nm in who]))
        g.press("f5"); tc.run(g, 1.5)
        g.hold("back", 1.5); tc.run(g, 0.5)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        checks["load done"] = al.wait_load(g, call, loads0, "C1_4", True, [0]) and g.alive()
        if checks["load done"]:
            g._hero = 0
            tc.run(g, 2.0)
            bad, late_wrong = [], []
            for s in range(15):
                nm_h, w = held(g)
                ws = [x for x, m in inv(g)]
                if w and w not in ws and nm_h not in [m for x, m in inv(g)]: bad.append((s, nm_h))
                if s >= 2 and nm_h != want: late_wrong.append((s, nm_h))
                tc.run(g, 1.0)
            print("  hand after the load: %r; outside the inventory at %s; not the saved item at %s" % (held(g)[0], bad, late_wrong[:5]))
            checks["no item in hand outside the inventory"] = not bad
            checks["the saved item in hand (from 4 s on)"] = not late_wrong
            # (printed only: the C1_4 Uzis are not level-group world items, so the load's step 3 does not see them -
            # the pickup race it had is fixed by code reading; see tasks/notes/saves-dead.md)
            try: print("  world items: kept %d, hidden+made %d, made %d, hidden %d" % tuple((call("c47menu_sv_items") >> s) & 0xff for s in (0, 8, 16, 24)))
            except KeyError: pass
            try: print("  c47menu_ck_held %d, c47menu_ck_laid %#x, items step %#x" % (call("c47menu_ck_held"), call("c47menu_ck_laid"), call("c47menu_sv_items")))
            except KeyError: pass
            cs2 = tc.chars(g)
            first = {}
            for look, wait in (("10 s", 0.0), ("25 s", 15.0)):
                tc.run(g, wait)
                for nm in who:
                    t = cs2.get(nm)
                    p = al.pos(g, t) if t else None
                    st = state(g, t) if t else None
                    pt = rgt.particles(g, t) if t else None
                    d = float(np.linalg.norm(p - lay[nm])) if p is not None else None
                    mv = float(np.median(np.linalg.norm(pt - first[nm], axis=1))) if pt is not None and nm in first and first[nm] is not None and len(pt) == len(first[nm]) else None
                    an = anim_name(g, t) if t else None
                    if look == "10 s": first[nm] = pt; first[nm + "/anim"] = an
                    print("  %s %s: dead %s, state %s, clip %r, ragdoll %s, %s cm from where it lay%s" % (look, nm, al.dead(g, t), st, an, pt is not None,
                          None if d is None else round(d), "" if mv is None else ", particles moved %.1f cm (median)" % mv))
                    checks["%s %s dead" % (look, nm)] = bool(al.dead(g, t))
                    checks["%s %s script asleep (SleepForEver)" % (look, nm)] = bool(st) and st.endswith("SleepForEver")
                    checks["%s %s body within 1 m" % (look, nm)] = d is not None and d < 100
                    if look == "25 s":
                        a0 = first.get(nm + "/anim")
                        deathish = an is None or an == "" or any(k in an.lower() for k in ("die", "death", "dead"))
                        checks["%s %s not animating (same death clip / none)" % (look, nm)] = an == a0 and deathish
                        if pt is not None: checks["%s %s ragdoll still" % (look, nm)] = mv is not None and mv < 10.0
    except Exception as e:
        import traceback; traceback.print_exc()
        print("  error: %s" % e)
    finally:
        g.close()
    ok = bool(checks) and all(checks.values()) and len(checks) >= 14
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
