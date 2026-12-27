"""Automated headless test: full save step 2 - guards' alertness survives a save / load (c47menu saves.rs).

Real route into C1_2 (like test_saves), difficulty Easy (no save limit), no sound (the load's restart needs that).
  1. two guards far from 47 are put into alert states through their own script VM (c47menu_sv_set_state on the
     game thread = gsc.dll's switchState): A -> Guard.GuardAlert (weapon out, stays), B -> Guard.Alert.StandDown;
     every other character's state is recorded. F6 -> Enter (save) -> Esc.
  2. F6 -> Down -> Enter (load); the briefing laptop's power button starts the mission; the plugin replays the save.
  3. Expected after the load: A in GuardAlert again, B in an Alert state (StandDown = tense for 5 s, then routine),
     the plugin restored >= 2 states, and NO character that was in its routine at the save is alerted / attacking
     during the first 6 s after the load (playtest 005's "guards alerted after F9").
`--stock`: without the plugin (expected to FAIL: no save screen, no state restore).
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts                           # F6 key, save folder

RUN_ALONE = True      # real menu route + wall-clock plugin logic
# mutate.py: SV_SKIP 2 = the load leaves the characters' states + members out (saves.rs sv_place_living,
# c47menu_sv_skip) -> red at "A alert again" / "states restored"; saves off -> F6 opens nothing -> red at "saved"
MUTATE = [("const", "SV_SKIP", 2), ("feature_off", "saves")]
SV_SKIP = 0
ASI = tc.ASI
ALERT = ("Alert", "Attack", "Hunt")

def state(g, t):
    try:
        vm = g.p.u32(t + 0xa43)
        return g.p.cstr(g.p.u32(vm + 0xb9), 96) if vm else None
    except OSError: return None

def set_state(g, t, name):
    """c47menu_sv_set_state(t, name) on the game thread."""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    fn = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_sv_set_state\0")))
    nm = g.remote.alloc(name.encode() + b"\0")
    code = (b"\x68" + struct.pack("<I", nm) + b"\x68" + struct.pack("<I", t) + b"\xb8" + struct.pack("<I", fn)
            + b"\xff\xd0" + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}; logall = []
    try:
        tc.to_mission(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 2.0)
        print("limo window over after %.0f s" % tc.wait_limo(g))
        hp = np.array(g.hero_pos()); cs = tc.chars(g)
        guards = sorted([(nm, t) for nm, t in cs.items() if (state(g, t) or "").startswith("Guard.")
                         and np.linalg.norm(np.array(g.char_pos(t)) - hp) > 2000],
                        key=lambda kv: -np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))
        print("guards far from 47 in a Guard state:", [(nm, state(g, t)) for nm, t in guards[:6]])
        if len(guards) < 2: raise RuntimeError("not enough guards; states: %s" % sorted({state(g, t) for t in cs.values()}, key=str))
        (na, ta), (nb, tb) = guards[0], guards[1]
        if not stock:
            set_state(g, ta, "Guard.GuardAlert"); set_state(g, tb, "Guard.Alert.StandDown")
        tc.run(g, 0.5)
        at_save = {nm: state(g, t) for nm, t in tc.chars(g).items()}
        print("at the save: %s = %s, %s = %s" % (na, at_save.get(na), nb, at_save.get(nb)))
        calm = [nm for nm, s in at_save.items() if s and not any(k in s for k in ALERT)]
        print("%d characters in their routine at the save" % len(calm))
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        saved = len(glob.glob(os.path.join(ts.SAVES, "*.sav")))
        print("saves refused as busy: %d; character states now: %s" % (call("c47menu_sv_blocked"), sorted({s for s in (state(g, t) for t in tc.chars(g).values()) if s and any(k in s for k in ("Dialog","CutS","Cuts","Leave"))})))
        checks["saved"] = saved >= 1
        # load
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; st0 = call("c47menu_sv_states")
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        g.press("f6"); tc.run(g, 1.2); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []; logall.clear()
        for i in range(240):
            tc.run(g, 0.25); new = g.take_log(); logall.extend(new); seen += [l for l in new if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        cs = tc.chars(g)
        sa, sb = state(g, cs[na]) if na in cs else None, state(g, cs[nb]) if nb in cs else None
        restored = call("c47menu_sv_states") - st0
        print("after the load: %s = %s, %s = %s; plugin restored %d states (replay steps put off until 47's scene: %#x; load error %d, phase %d)"
              % (na, sa, nb, sb, restored, call("c47menu_ck_defer"), call("c47menu_sv_err"), call("c47menu_sv_state") >> 28))
        checks["A alert again"] = bool(sa and sa.endswith("GuardAlert"))
        checks["B alert again"] = bool(sb and ".Alert." in sb)
        checks["states restored"] = restored >= 2
        woke = {}
        t0 = time.time()
        while time.time() - t0 < 6:
            for nm in calm:
                s = state(g, cs[nm]) if nm in cs else None
                if s and any(k in s for k in ALERT): woke.setdefault(nm, (round(time.time() - t0, 1), s))
            tc.run(g, 0.5)
        print("characters calm at the save but alerted within 6 s of the load:", woke or "none")
        checks["calm stay calm"] = not stock and not woke
    except (OSError, RuntimeError) as e:
        print("the test stopped early:", e)
        import traceback; traceback.print_exc(); print("game alive:", g.alive()); print("last game log lines:", *logall[-25:], sep="\n  ")
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-18s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 5 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
