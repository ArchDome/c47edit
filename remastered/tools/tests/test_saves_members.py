"""Automated headless test: full save v6 - the characters' script member variables and the scripts' clock survive a
save / load (c47menu saves.rs: gsc VM data block [vm+0xe0, vm+0xe4), GetTime + offset).

Real route into C1_2 (like test_saves), Easy, no sound. 20 s into the mission (patrols under way): guard A goes to
Guard.GuardAlert and 3 of its zero member words get markers (another guard's ref, -77.25f, 1234.5f) and a 4th a small
int 0x2468 (not restored: small ints may be engine handles); the engine clock
[sysi+0x37c5] is read. F6 -> Enter -> Esc (save), F6 -> Down -> Enter (load), the laptop's power button.
Expected after the load: A's markers back and A in GuardAlert; the plugin wrote members for most characters;
script time = engine time + the plugin's offset is the clock at the save (+ the seconds since, < 25 s) although the
fresh level's engine clock started again; no calm character is alerted.
`--stock`: without the plugin (expected to FAIL).
"""
import glob, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta

RUN_ALONE = True
# mutate.py: [Saves] Members=0 (saves.rs:152) -> red at "markers back" / "members restored"; TimeRebase=0
# (saves.rs:153, no GetTime reroute) -> red at "script time rebased"
MUTATE = [("ini", "c47menu", "Saves", "Members", "0"), ("ini", "c47menu", "Saves", "TimeRebase", "0")]
ASI = tc.ASI
MARK = [0x00041357, struct.unpack("<I", struct.pack("<f", -77.25))[0], struct.unpack("<I", struct.pack("<f", 1234.5))[0]]   # a ref, 2 floats
SMALL = 0x2468                                   # a small int: left as the fresh level has it (handles)

def block(g, t):
    vm = g.p.u32(t + 0xa43); b, e = g.p.u32(vm + 0xe0), g.p.u32(vm + 0xe4)
    return vm, b, e - b

def strings(g, vm):
    sl, sn = g.p.u32(vm + 0xc2), g.p.u32(vm + 0xca)
    return {g.p.u32(sl + 4 * i) for i in range(min(sn, 256))}

def engine_time(g): return struct.unpack("<d", g.p.read(g.sysinterface() + 0x37c5, 8))[0]

def main():
    stock = "--stock" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[] if stock else [ASI])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(ASI, name, a))
    checks = {}
    try:
        tc.to_mission(g)
        tc.wait_limo(g)                                      # C1_2's limo window: F5/F6 saves are refused until the passengers left the car
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 20.0)
        cs = tc.chars(g); hp = np.array(g.hero_pos())
        far = sorted(((nm, t) for nm, t in cs.items() if "Guard" in (ta.state(g, t) or "") and ".Guard" in (ta.state(g, t) or "")),
                     key=lambda kv: -np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))
        if len(far) < 2:   # e.g. a script patch that leaves the guards without AI (2026-12-02: hitman_oneliners' Guard.sdl)
            import collections
            raise RuntimeError("fewer than 2 guards in a .Guard state 20 s in; states: %s"
                               % dict(collections.Counter(ta.state(g, t) for t in cs.values())))
        na, tA = far[0]
        if not stock: ta.set_state(g, tA, "Guard.GuardAlert")
        tc.run(g, 0.5)
        vm, b, n = block(g, tA); skip = set()
        for o in strings(g, vm): skip |= {o, o + 4, o + 8, o + 12}
        zeros = [o for o in range(0x40, n, 4) if o not in skip and g.p.u32(b + o) == 0][5:9]
        MARK[0] = g.p.u32(far[1][1] - 4)                  # a ref: another guard (only refs to characters are restored)
        print("ref marker = %s's ref %#x" % (far[1][0], MARK[0]))
        for o, v in zip(zeros, MARK + [SMALL]): g.p.write(b + o, struct.pack("<I", v))
        before = {nm: ta.state(g, t) for nm, t in tc.chars(g).items()}
        t_save = engine_time(g)
        print("A = %s (%s), block %d bytes, markers at %s; engine clock %.1f s" % (na, ta.state(g, tA), n, [hex(o) for o in zeros], t_save))
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        checks["saved"] = len(glob.glob(os.path.join(ts.SAVES, "*.sav"))) >= 1
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        wall0 = time.time()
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
        cs2 = tc.chars(g); tA2 = cs2.get(na)
        vm2, b2, n2 = block(g, tA2)
        got = [g.p.u32(b2 + o) for o in zeros[:3]]; small_after = g.p.u32(b2 + zeros[3])
        want = [g.p.u32(cs2[far[1][0]] - 4)] + MARK[1:]       # the ref: that guard's ref NOW (a reload gives new generations)
        mem = call("c47menu_sv_members"); tofs = call("c47menu_sv_tofs")
        ofs = ((tofs & 0x7fffffff) ^ 0x40000000) - 0x40000000 if tofs & 0x40000000 else tofs & 0x7fffffff
        t_now = engine_time(g); script = t_now + ofs / 1000.0
        print("after the load: A %s, markers %s (want %s); members restored for %d characters, %d x16 words written, %d kept (pointers)"
              % (ta.state(g, tA2), [hex(v) for v in got], [hex(v) for v in want], mem & 0xff, (mem >> 8) & 0xffff, mem >> 24))
        print("clock: engine %.1f s, offset %.1f s (hooked %d) -> script time %.1f; at the save %.1f, wall time since the load started %.0f s"
              % (t_now, ofs / 1000.0, tofs >> 31, script, t_save, time.time() - wall0))
        alerted = [nm for nm, t in cs2.items() if before.get(nm) and not any(a in before[nm] for a in ta.ALERT) and nm != na
                   and any(a in (ta.state(g, t) or "") for a in ta.ALERT)]
        print("calm at the save, alerted now:", alerted)
        print("markers back: got==want %s, small_after %#x, state %s" % (got == want, small_after, ta.state(g, tA2)))
        checks["markers back"] = got == want and small_after != 0x2468 and (ta.state(g, tA2) or "").endswith("GuardAlert")
        checks["members restored"] = (mem & 0xff) >= 10
        checks["script time rebased"] = tofs >> 31 == 1 and t_save - 1 <= script <= t_save + 25 and t_now < t_save
        checks["calm stay calm"] = not alerted
    except (OSError, RuntimeError, IndexError) as e:
        import traceback; traceback.print_exc()
        print("the test stopped early:", e)
    finally:
        try:
            if not g.alive(): print("game gone")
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
