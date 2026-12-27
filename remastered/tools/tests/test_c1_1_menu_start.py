"""Automated headless test: C1_1 (Kowloon Triads in Gang War) starts through the real menu route and lives 30 s.

Regression 2026-12-03: Ok on C1_1 in the level list killed the game (hitmandlc+0xf76e0, the briefing laptop's chief
negotiator skin setup), also without plugins, while C1_4 started fine. Cause: the laptop's transplanted M16A2 preview
(rr_laptop_hires) had no room for its lightmap UV slots, and the engine's default lightmap UVs overwrote the
negotiator's skin data (c47mesh.uv2_slots; static check: test_lightmap_uv_slots.py).
Route: boot -> menu -> profile -> level list -> row 1 (C1_1) -> Ok -> the briefing laptop -> power (Esc) -> 30 s of
game time in the mission. Checks: the game lives, the C1_1 scene was pushed, no menu is up, 47 is in the level.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves_all_levels as al

RUN_ALONE = True
ASI = tc.ASI

def main():
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    checks = {}
    try:
        try:
            al.to_level(g, al.ROW["C1_1"], True)
            checks["the game lives through Ok and the laptop"] = g.alive()
        except OSError as e:
            checks["the game lives through Ok and the laptop"] = False
            raise RuntimeError("the game died starting C1_1 (%s)" % e)
        sc = [l.rstrip().lower() for l in g.take_log() if "push scene" in l.lower()]
        checks["the C1_1 scene was pushed"] = any(l.endswith("\\c1_1") for l in sc)
        for i in range(6):                                # the briefing laptop still up (a menu pointer): power it
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.briefing_power(); tc.run(g, 5.0)
        checks["in the mission (no menu up)"] = not (call("c47menu_sv_state") >> 1) & 1
        p0 = np.array(g.hero_pos(), dtype=float)
        tc.run(g, 30.0)
        checks["the game lives 30 s in the mission"] = g.alive()
        p1 = np.array(g.hero_pos(), dtype=float)
        checks["47 is in the level"] = bool(np.all(np.isfinite(p1)) and np.linalg.norm(p1) > 1.0)
        print("  47 at %s (was %s)" % (np.round(p1, 1), np.round(p0, 1)))
    except Exception as e:
        print("  error: %s" % e)
    finally:
        g.close()
    ok = bool(checks) and all(checks.values()) and len(checks) >= 5
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
