"""Automated headless test: HUD auto-hide (c47menu hud_hide.rs; owner's playtest 005 notes, 007).

C1_4, "giveall", c47menu with [HUD] HUDMode=1 CenterDot=1 and short holds (CombatHoldMs=1500, WeaponHoldMs=1000).
1. Calm: the health box (Health) and the weapon box (AmmoDisplay) are moved off screen, the centre dot is up.
2. 2 (the item menu opens, quick keys) -> the weapon box shows while the menu is open; a click takes a pistol.
3. A shot (left click): the shot counters count it, the health box shows (a fight) and the weapon box too.
4. 2.5 s later, nothing else happening: both boxes are off screen again.
5. CenterDot off (c47menu_hud_set): the dot is hidden (vfunc 0x214); back on: shown again.
Screenshots: tools/test-results/hud_autohide_{calm,fight,dotoff}.png.
`--stock`: no plugin (expected to FAIL: the stock HUD never hides).
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import ASI, click
from test_hold_context import wall

RUN_ALONE = True                    # wall-clock plugin timing
PLUG = os.path.join(TOOLS, "test-results", "hud_autohide_plugin")
OUT = os.path.join(TOOLS, "test-results")
headless.Game.KEYS.setdefault("2", (0x32, 3))

def bits(v):
    return {"found": v & 0xff, "health": bool(v >> 8 & 1), "weapon": bool(v >> 9 & 1), "dot": bool(v >> 10 & 1),
            "health_off": bool(v >> 11 & 1), "ammo_off": bool(v >> 12 & 1), "scans": v >> 16 & 0xff, "dot_hides": v >> 24}

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[HUD]\nHUDMode=1\nCenterDot=1\nCombatHoldMs=1500\nWeaponHoldMs=1000\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=[] if stock else [asi])
    ok = False
    try:
        wall(g, 2.0)
        if stock: raise SystemExit("stock run: no plugin to ask - FAIL")
        calm = bits(g.plugin_call(asi, "c47menu_hud")); g.shot().save(os.path.join(OUT, "hud_autohide_calm.png"))
        print("calm:", calm)
        g.press("2"); wall(g, 0.4)
        menu_open = bits(g.plugin_call(asi, "c47menu_hud")); print("menu open:", menu_open)
        click(g); wall(g, 0.8)
        s0 = g.plugin_call(asi, "c47menu_shots")
        click(g); wall(g, 0.3)
        fight = bits(g.plugin_call(asi, "c47menu_hud")); s1 = g.plugin_call(asi, "c47menu_shots")
        g.shot().save(os.path.join(OUT, "hud_autohide_fight.png"))
        print("after a shot:", fight, "shots any/47 %d/%d -> %d/%d" % (s0 & 0xffff, s0 >> 16, s1 & 0xffff, s1 >> 16))
        wall(g, 2.5)
        later = bits(g.plugin_call(asi, "c47menu_hud")); print("2.5 s later:", later)
        g.plugin_call(asi, "c47menu_hud_set", (1, 0)); wall(g, 0.5)
        dotoff = bits(g.plugin_call(asi, "c47menu_hud")); g.shot().save(os.path.join(OUT, "hud_autohide_dotoff.png"))
        g.plugin_call(asi, "c47menu_hud_set", (1, 1)); wall(g, 0.5)
        doton = bits(g.plugin_call(asi, "c47menu_hud")); print("dot off:", dotoff, "dot on:", doton)
        ok = (calm["found"] >= 6 and not calm["health"] and not calm["weapon"] and calm["health_off"] and calm["ammo_off"]
              and calm["dot"] and menu_open["weapon"] and not menu_open["ammo_off"]
              and (s1 >> 16) > (s0 >> 16) and fight["health"] and fight["weapon"] and not fight["health_off"]
              and not later["health"] and not later["weapon"] and later["health_off"] and later["ammo_off"]
              and not dotoff["dot"] and dotoff["dot_hides"] >= 1 and doton["dot"] and g.alive())
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
