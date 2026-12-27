"""Automated headless test: the list of sedated people starts empty after a mission restart (c47menu sedative.rs
sd_frame; tasks/notes/fable-weapons-1224.md 2).

The list was emptied only at the next syringe use, so after a restart the old names stayed and rating.rs took that many
kills of the new run off the count ("sedated, not killed").
C5_1 by the real route (level list -> briefing laptop -> mission), c47menu with its own ini:
1. the TV-room patient sedated with the syringe: 1 sedated, 0 kills; still 1 after the pause menu was opened and closed.
2. F11 twice (restart.rs, no save load), the laptop's power button: a new 47, and the syringe is not touched again:
   0 sedated.
3. another person is killed (c47menu_syringe_test_hit without the syringe's flag = the stock death): the rating counts
   exactly 1 kill. With the old list: 0.
A load must KEEP the names: that is test_syringe_sleep_saves.
MUTATE env C47_SED_KEEP_LIST=1 = the old behaviour (sd_frame does not empty the list) -> 2 and 3 fail.
python tests/test_syringe_restart.py
"""
import math, os, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_syringe as TS, test_checkpoint as tc, test_quick_items as Q
from test_quick_restart import f10 as f11

RUN_ALONE = True      # real menu route + wall-clock key presses by the plugin
MUTATE = [("env", "C47_SED_KEEP_LIST", "1")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_restart_plugins")

def main():
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(TS.SRC_ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRating=1\n[Syringe]\nEnabled=1\nUses=2\nTargetPolicy=2\n")
    res = {}
    g = headless.Game(None, timeout=240, lock=True, own_profile=True, plugins=[asi], cmds=["god 1", "invisible 1", "giveall"])
    u32 = headless.u32
    call = lambda n, *a: g.plugin_call(asi, n, a)
    sedated = lambda: (call("c47menu_syringe") >> 8) & 0xff
    kills = lambda: sum(call("c47menu_rating_get", i) for i in (4, 5, 6))       # guards, civilians, targets
    def cname(t):
        try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: return "?"
    dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
    def weapon_group():
        """The ref of this copy's group of the same class and name (type 5; an object's ref lies at -4)."""
        for (o,) in struct.iter_unpack("<I", g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)):
            if o in (0, 0xffffffff): continue
            try:
                if g.p.u32(o) == group_vt and g.p.u32(o + 0xd9) == 5 and g.p.cstr(g.p.u32(o + 0x34), 40) == group_name: return g.p.u32(o - 4)
            except OSError: pass
        return 0
    def into_mission():
        g.press("esc"); g.advance(8.0)                                          # the laptop's power button
        g.press("esc"); g.advance(3.0)                                          # the intro cutscene
        g._hero = 0
        for c in ("god 1", "invisible 1", "giveall"): g.cmd(c); g.advance(0.3)
    try:
        g.capture_log(); g.menu_start_level("C5_1"); into_mission()
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(80):
            if k == 40: g.cmd("giveall"); g.advance(0.5)                        # (the intro may have eaten the first)
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held == "PoisonInjection": break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.0)
        print("in hand: %s" % held)
        # a weapon group of type 5 he carries (syringe or piano wire; item +0xb9 = its ref), as test_stungun finds it
        grp = next((o for o in (g.obj(g.p.u32(w + 0xb9)) for w, _, _ in tc.inventory(g)) if o and g.p.u32(o + 0xd9) == 5), 0)
        if not grp: print("FAIL: no syringe or wire among the things he carries"); sys.exit(1)
        group_vt, group_name = g.p.u32(grp), g.p.cstr(g.p.u32(grp + 0x34), 40)
        print("the kill's weapon group: %s, type %d; found again by the scan: %s" % (group_name, g.p.u32(grp + 0xd9), g.obj(weapon_group()) == grp))
        v = next(t for t in g.characters() if cname(t) == TS.VICTIMS[0])
        for off in (90, 0, 180, -90, 45, -45, 135, -135):
            p = np.array(g.char_pos(v)); a = math.radians(off); d = np.array([math.cos(a), 0.0, math.sin(a)])
            TS.place_live(g, tuple(float(x) for x in p - d * 55.0 + np.array([0, 5.0, 0])), off); g.advance(0.5)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
            for _ in range(10):
                g.advance(0.5)
                if sedated(): break
            print("   strike from %+d: syringe %#x" % (off, call("c47menu_syringe")))
            if sedated(): break
        g.advance(3.0)
        h1, s1, k1 = g.hero(), sedated(), kills()
        print("before the restart: 47 %#x, sedated %d, kills %d, %s down %s" % (h1, s1, k1, cname(v), dead(v)))
        res["sedated: 1 on the list, 0 kills"] = s1 == 1 and k1 == 0 and dead(v)
        g.press("esc"); g.advance(2.0); g.shot(os.path.join(OUT, "syringe_restart_menu.png"))
        g.press("esc"); g.advance(2.0)
        print("after the pause menu: sedated %d" % sedated()); res["the pause menu keeps the list"] = sedated() == 1
        g.take_log(); seen = []
        f11(g); g.advance(1.0); f11(g)
        for _ in range(480):
            g.advance(0.25); time.sleep(0.25); seen += [l.strip() for l in g.take_log() if "cene" in l]
            if any("Prescene push" in s and "C5_1" in s for s in seen) and any(s.endswith("C5_1_Laptop") for s in seen[-2:]): break
        g.advance(2.0)
        res["restarted"] = any("Prescene push" in s and "C5_1" in s for s in seen)
        print("restart: scenes %s" % [s[-50:] for s in seen][-4:])
        into_mission(); g.advance(2.0)
        h2, s2, k2 = g.hero(), sedated(), kills()
        print("after the restart: 47 %#x (same address: %s), sedated %d, kills %d" % (h2, h1 == h2, s2, k2))
        res["after the restart: nobody sedated"] = s2 == 0 and k2 == 0
        g.shot(os.path.join(OUT, "syringe_restart.png"))
        # (giveall gives nothing in the second copy: the hit carries this copy's group of that name)
        nm, ref = group_name, weapon_group()
        t = next(t for t in g.characters() if cname(t) == TS.VICTIMS[1] and not dead(t))
        ret = call("c47menu_syringe_test_hit", t, ref); g.advance(4.0)
        s3, k3 = sedated(), kills()
        print("killed %s with %s (handler %#x): down %s, kills counted %d, sedated %d" % (cname(t), nm, ret & 0xffffffff, dead(t), k3, s3))
        res["one kill after the restart counts as one kill"] = dead(t) and k3 == 1 and s3 == 0
        res["the game runs"] = g.alive()
    finally:
        g.close()
    for k, x in res.items(): print("  %-48s %s" % (k, "ok" if x else "FAILED"))
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
