"""Automated headless test: a power request (Esc) left over from a laptop that has closed does not close the next one.

laptop.rs laptop_power: with no power button to click it asks the laptop's per-frame code to switch off. Asked just after a
laptop had closed (a load's repeated briefing press, or the player's Esc), the request stood until the next laptop and closed
it on its first frame: C5_1, F9 then F11 twice skipped the briefing (12-25, tasks/notes/laptop-stale-power.md).
Real menu route into C1_2. In the mission a request is left (c47menu_lap_req 1); within 2 s it must be gone and counted as
dropped once; then F11 twice, and 2 s of game time after the briefing's scene came the briefing must still be up (a menu
pointer is there: c47menu_sv_state bit 1).
MUTATE env C47_LAP_KEEP=1 = requests are never dropped (c47menu_lap_req 2): both checks must fail.
python tests/test_laptop_stale_power.py
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
from test_quick_restart import f10 as f11

RUN_ALONE = True      # real menu route
MUTATE = [("env", "C47_LAP_KEEP", "1")]

def main():
    ok = {}
    g = headless.Game(None, timeout=200, lock=True, own_profile=True, plugins=[tc.ASI], cmds=["god 1", "invisible 1"])
    try:
        g.capture_log(); g.menu_start_level("C1_2")
        g.briefing_power(); g.advance(8.0)
        for c in ("god 1", "invisible 1"): g.cmd(c)
        menu = lambda: g.plugin_call(tc.ASI, "c47menu_sv_state") >> 1 & 1
        if menu(): g.press("esc"); g.advance(2.0)
        ok["in the mission, no menu up"] = not menu()
        if os.environ.get("C47_LAP_KEEP") == "1": g.plugin_call(tc.ASI, "c47menu_lap_req", (2,))
        n0 = g.plugin_call(tc.ASI, "c47menu_lap_req", (0,)) >> 1
        end = time.time() + 2.0; r = g.plugin_call(tc.ASI, "c47menu_lap_req", (1,))
        while time.time() < end: g.advance(0.2); r = g.plugin_call(tc.ASI, "c47menu_lap_req", (0,))
        ok["the request is dropped"] = r & 1 == 0 and (r >> 1) == n0 + 1
        g.take_log(); f11(g); g.advance(1.0); f11(g); seen = []; up = False
        for _ in range(240):
            g.advance(0.25); time.sleep(0.25); seen += [l.strip() for l in g.take_log() if "Push Scene" in l]
            if any(s.lower().endswith("laptop") for s in seen): up = True; break
        ok["F11 restarted to a briefing"] = up
        if not up: print("scenes:", seen[-4:])
        g.advance(2.0)
        ok["the briefing stays up"] = bool(up and menu())
        ok["alive"] = g.alive()
    finally:
        g.close()
    for k, v in ok.items(): print("%-32s %s" % (k, "ok" if v else "FAIL"))
    good = len(ok) == 5 and all(ok.values())
    print("PASS" if good else "FAIL"); sys.exit(0 if good else 1)

if __name__ == "__main__": main()
