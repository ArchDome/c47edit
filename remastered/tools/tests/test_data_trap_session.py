"""Automated headless test: a normal session with the write trap on (c47menu data_trap.rs; test_data_trap.py has the deliberate writes).

Game 1, a normal session (real menu route, C1_2): briefing laptop, mission, save, load, death,
  Enter (the save again, or the laptop), then F11 twice = the mission restarted with its briefing laptop. The writes caught are listed; none may touch a known spot and the game lives.
Game 2, real time: the laptop opened and closed inside the mission (tools/re/laptop.py), the same checks.
MUTATE DataTrap=0 -> red at "trap on all along".   exit 0 = pass
"""
import glob, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_data_trap import Log, plugin, prot, trap, until

RUN_ALONE = True                                        # menu route, laptop
MUTATE = [("ini", "c47menu", "Menu", "DataTrap", "0")]

def session(res):
    import test_checkpoint as tc, test_saves as ts
    from test_death_wait import kill
    from test_death_reload import key
    asi = plugin("session", "PlaytestDebug=1\nDataTrap=1\nGameOverScreen=0\n"); log = Log()
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    scenes = []
    def at(what):
        time.sleep(0.6); print("%-28s trap %s protection %s" % (what, trap(g, asi), [hex(x) for x in prot(g)]), flush=True)
    def logged(): new = [l.split(")", 1)[-1].strip() for l in g.take_log()]; scenes.extend(new); return new
    try:
        g.capture_log(); tc.to_mission(g); tc.run(g, 2.0); call("c47menu_sv_set_difficulty", 0); tc.run(g, 2.0); tc.wait_limo(g); at("in the mission"); on = trap(g, asi)[0] == 3
        g.press("f6"); tc.run(g, 1.5); g.press("enter"); tc.run(g, 1.0)
        files = glob.glob(os.path.join(ts.SAVES, "**", "*_01.sav"), recursive=True); at("saved"); res["1 saved"] = len(files) == 1
        for _ in range(4):
            if call("c47menu_sv_state") & 3 == 0: break
            g.press("esc"); tc.run(g, 1.5)
        def back_in(loads0):
            """After a load: until the level is pushed and its laptop is up, the briefing powered, the replay finished."""
            seen = []
            for _ in range(320):
                tc.run(g, 0.25); seen += [l for l in logged() if "cene" in l]
                if any("Prescene push C1_HongKong" in l for l in seen) and any(l.endswith("C1_2_Laptop") for l in seen[-3:]): break
            tc.power_briefing(g); end = time.time() + 60
            while time.time() < end and not (loads() > loads0 and call("c47menu_sv_state") >> 28 == 0): tc.run(g, 0.25)
            tc.run(g, 2.0); return seen
        loads = lambda: (call("c47menu_sv_dbg") >> 8) & 0xff
        n = loads(); g.press("f6"); tc.run(g, 1.5); g.press("arrowdown"); tc.run(g, 0.4); logged(); g.press("enter"); back_in(n)
        at("loaded"); res["1 loaded"] = loads() > n
        kill(g)
        for _ in range(30):
            g.advance(1.0)
            if call("c47menu_death") >> 8 & 1: break
        at("dead"); res["1 died"] = call("c47menu_death") >> 8 & 1 == 1; logged()
        n = loads(); g.press("enter"); seen = back_in(n)
        at("after the death"); print("   scenes", seen[-6:], "loads", loads() - n); res["1 mission again after the death"] = any("Prescene push C1_HongKong" in l for l in seen)
        logged(); key(g, 0x7a, 0x57); g.advance(1.0); key(g, 0x7a, 0x57); seen = []                 # F11 x2 (as test_quick_restart)
        for _ in range(240):
            g.advance(0.25); time.sleep(0.25); seen += [l for l in logged() if "cene" in l]
            if any("Prescene push" in l for l in seen) and any(l.endswith("C1_2_Laptop") for l in seen[-2:]): break
        g.advance(2.0); at("restarted"); print("   scenes", seen[-6:]); res["1 restarted"] = any("Prescene push C1_HongKong" in l for l in seen) and any(l.endswith("C1_2_Laptop") for l in seen)
        t = trap(g, asi); lines = log.trap(); print("writes caught in the session: %d" % t[1]); [print("   ", *l) for l in lines]
        dlc = g.p.modules()["hitmandlc.dlc"]
        res["1 trap on all along"] = on and t[0] == 3 and prot(g) == [2, 2]
        res["1 no known spot written"] = not any("KNOWN SPOT" in d for _, d in lines) and g.p.read(dlc + 0x23c4a4, 20).hex() == "2020207201000000050000000400000004000000" and g.p.read(dlc + 0x22074c, 6) == b"rItem\0"
        res["1 game alive"] = g.alive()
    finally:
        g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)

def mission_laptop(res):
    import laptop
    laptop.prepare("C1_HongKong/C1_2.zip"); asi = plugin("laptop", "PlaytestDebug=1\nDataTrap=1\n"); log = Log()
    g = headless.Game("C1_HongKong/C1_2.zip", lock=False, cmds=["god 1", "invisible 1"], plugins=[asi])
    try:
        time.sleep(4); laptop.allow(g); until(lambda: trap(g, asi)[0] == 3); on = prot(g) == [2, 2]
        up = lambda: g.plugin_call(asi, "c47menu_laptop_up") & 1
        g.press("i"); res["2 laptop opened"] = until(up, 10); time.sleep(5)
        for _ in range(4):
            g.press("enter"); time.sleep(1.5)
        for _ in range(6):
            if not up(): break
            g.press("esc"); time.sleep(2.5)
        res["2 laptop closed"] = not up(); time.sleep(2); t = trap(g, asi); lines = log.trap()
        print("mission laptop: trap %s" % t); [print("   ", *l) for l in lines]
        res["2 trap on, no known spot, alive"] = on and t[0] == 3 and prot(g) == [2, 2] and not any("KNOWN SPOT" in d for _, d in lines) and g.alive()
    finally: g.close()

def main():
    res = {}; session(res); mission_laptop(res)
    for k, v in res.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 11
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
