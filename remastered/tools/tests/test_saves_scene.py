"""Automated headless test: full save step 5 - scene values (the scripts' Com.Set/GetSceneInt / Float = mission state)
survive a save / load (c47menu saves.rs, scene values).

Real route into C1_2 (like test_saves), Easy, no sound. Once the plugin has taken its baseline of the scene store (2 s after a new 47 is in play) the test sets RR_TestInt = 1234 and RR_TestFloat = 2.5 through the store's
own setters (vfunc 0x68 / 0x64, what gsc's SetSceneInt / SetSceneFloat call). F6 -> Enter -> Esc, then F6 -> Down
-> Enter (load), the briefing laptop's power button.
Expected after the load: both values back (the fresh level has neither), the plugin saved only a few values (what
changed since the start, not the engine's own entries) and set them.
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
SV_SKIP = 0           # c47menu_sv_skip mask for the loads (16 = scene values not restored); 0 = the normal run
MUTATE = [("feature_off", "saves"), ("const", "SV_SKIP", 16)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def store(g):
    p = g.p; mgr = p.u32(g.sysinterface() + 0x59)
    return g.remote.call(p.u32(p.u32(mgr) + 0x30), (), this=mgr)

def get(g, name, flt=False):
    st = store(g); out = g.remote.alloc(bytes(8))
    g.remote.call(g.p.u32(g.p.u32(st) + (0x98 if flt else 0x9c)), (g.remote.alloc(name.encode() + b"\0"), out), this=st)
    raw = g.p.read(out, 4)
    return struct.unpack("<f" if flt else "<i", raw)[0]

def set_(g, name, v, flt=False):
    st = store(g); nm = g.remote.alloc(name.encode() + b"\0")
    bits = struct.unpack("<I", struct.pack("<f" if flt else "<i", v))[0]
    g.remote.call(g.p.u32(g.p.u32(st) + (0x64 if flt else 0x68)), (nm, bits, 3 if flt else 2), this=st)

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
        if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
        end = time.time() + 15                           # the plugin's baseline (2 s after a new 47 is in play)
        while not stock and time.time() < end and call("c47menu_sv_scene") & 0xfff == 0: tc.run(g, 0.5)
        tc.run(g, 1.0)
        print("before: RR_TestInt %d, RR_TestFloat %g; plugin scene %#x (baseline %d values)"
              % (get(g, "RR_TestInt"), get(g, "RR_TestFloat", True), call("c47menu_sv_scene"), call("c47menu_sv_scene") & 0xfff))
        set_(g, "RR_TestInt", 1234); set_(g, "RR_TestFloat", 2.5, True); tc.run(g, 0.5)
        print("set: RR_TestInt %d, RR_TestFloat %g" % (get(g, "RR_TestInt"), get(g, "RR_TestFloat", True)))
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        dbg = call("c47menu_sv_scene"); saved_n = (dbg >> 12) & 0xfff
        print("saved: plugin scene %#x (%d values saved)" % (dbg, saved_n))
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
        tc.run(g, 1.0)
        vi, vf = get(g, "RR_TestInt"), get(g, "RR_TestFloat", True); dbg = call("c47menu_sv_scene")
        print("after the load: RR_TestInt %d, RR_TestFloat %g; plugin scene %#x (set %d)" % (vi, vf, dbg, dbg >> 24))
        checks["int back"] = vi == 1234
        checks["float back"] = abs(vf - 2.5) < 1e-6
        checks["only changes saved"] = 2 <= saved_n <= 20
        checks["plugin set them"] = (dbg >> 24) >= 2
    except (OSError, RuntimeError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e)
    finally:
        try:
            ev = [e for e in (getattr(g, "_crash", None) or []) if isinstance(e, dict)]
            if not g.alive(): print("game gone; last debug events:", ev[-4:])
        except Exception as e: print("crash info:", e)
        try: g.close()
        except Exception as e: print("close:", e)
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-20s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 5 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
