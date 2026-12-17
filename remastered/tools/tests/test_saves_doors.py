"""Automated headless test: full save step 3 - doors survive a save / load (c47menu saves.rs, doors).

Real route into C1_2 (like test_saves), Easy, no sound. C1_2 has 3 doors (Door2_01, DDoor12a_01, DDoor12a_00; the
plugin finds them by their Doors.cpp vtables, export c47menu_sv_door(i)). Before the save: door 1 is opened (its
vfunc 0x30 on the game thread, what the engine's ForceOpen71 does) and door 2 is locked (+0x1d). F6 -> Enter ->
Esc, then F6 -> Down -> Enter (load), the briefing laptop's power button.
Expected after the load: door 1 open again (status +0x7d 0 / 1), door 2 locked, door 0 still closed and unlocked,
the plugin reports >= 1 door opened and >= 1 lock set.
`--stock`: without the plugin (expected to FAIL).
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts

RUN_ALONE = True      # real menu route + wall-clock plugin logic
ASI = tc.ASI

def door_state(g, d):
    geo = g.p.u32(d + 0x91)
    return g.p.cstr(g.p.u32(geo + 0x34), 48), g.p.u32(d + 0x7d), g.p.read(d + 0x1d, 1)[0]

def open_door(g, d):
    geo = g.p.u32(d + 0x91)
    code = (b"\xb9" + struct.pack("<I", d) + b"\x68" + struct.pack("<I", geo) + b"\x8b\x01" + b"\xff\x50\x30" + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def doors(g, call):
    out = []
    for i in range(16):
        d = call("c47menu_sv_door", i)
        if not d: break
        out.append(d)
    return out

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g)
        tc.wait_limo(g)                                      # C1_2's limo window: F5/F6 saves are refused until the passengers left the car
        call("c47menu_sv_set_difficulty", 0)
        ds = doors(g, call)
        print("doors:", [door_state(g, d) for d in ds])
        if len(ds) < 3: raise RuntimeError("expected 3 doors in C1_2, the plugin found %d" % len(ds))
        open_door(g, ds[1]); g.p.write(ds[2] + 0x1d, b"\x01"); tc.run(g, 3.0)
        before = [door_state(g, d) for d in ds]
        print("at the save:", before)
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.press("f6"); tc.run(g, 1.2); g.press("arrowdown"); tc.run(g, 0.4)
        g.take_log(); g.press("enter")
        seen = []
        for i in range(240):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)
        end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.25)
        tc.run(g, 3.0)
        ds2 = doors(g, call)
        after = [door_state(g, d) for d in ds2]
        dbg = call("c47menu_sv_doors")
        print("after the load:", after, "; plugin doors %#x (found %d, opened %d, closed %d, locks %d)"
              % (dbg, dbg & 0xff, (dbg >> 8) & 0xff, (dbg >> 16) & 0xff, dbg >> 24))
        by = {}
        for nm, st, lk in after: by.setdefault(nm, []).append((st, lk))
        def get(i):
            nm = before[i][0]; k = [b[0] for b in before[:i]].count(nm)
            return by.get(nm, [(None, None)] * (k + 1))[k]
        st1, _ = get(1); _, lk2 = get(2); st0, lk0 = get(0)
        checks["door 1 open"] = st1 is not None and st1 <= 1
        checks["door 2 locked"] = lk2 == 1
        checks["door 0 as it was"] = st0 is not None and st0 >= 2 and lk0 == 0
        checks["plugin restored"] = (dbg >> 8) & 0xff >= 1 and dbg >> 24 >= 1
    except (OSError, RuntimeError) as e:
        print("the test stopped early:", e)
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
