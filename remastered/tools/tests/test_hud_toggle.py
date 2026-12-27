"""Automated headless test: F4 hides / shows the whole HUD (owner, playtest 015; c47menu hud_hide.rs HUD_OFF,
[HUD] HUDToggleKey=115).

C1_4 (god, invisible), c47menu with Rating + the SA circle on:
1. 3 s calm: nothing moved off screen, HUD not off.
2. F4: the whole HUD (NEWWeaponDisplay) is moved off screen and the centre dot hidden; the HUD corner of the frame
   changes (the stock HUD's pixels are gone).
3. F4 again: everything back (NEWWeaponDisplay in place, dot shown) and the HUD corner looks like step 1 again.
Screenshots: tools/test-results/hud_toggle_{on,off,back}.png.   `--stock` = without the plugin (expected FAIL).
"""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_hold_context import wall

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MUTATE = [("ini", "c47menu", "HUD", "HUDToggleKey", "0")]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True                    # wall-clock plugin timing
PLUG = os.path.join(TOOLS, "test-results", "hud_toggle_plugin")
OUT = os.path.join(TOOLS, "test-results")
headless.Game.KEYS.update({"f4": (0x73, 0x3E)})

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nRating=1\nRatingCircle=1\n[HUD]\nCenterDot=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [asi])
    ok = False
    try:
        wall(g, 3.0)
        if stock: raise SystemExit("stock run: no plugin to ask - FAIL")
        def hud(): v = g.plugin_call(asi, "c47menu_hud"); return {"found": v & 0xff}
        def off(): v = g.plugin_call(asi, "c47menu_hud_off", (2,)); return {"off": bool(v & 1), "moved": bool(v & 2)}
        def dot(): v = g.plugin_call(asi, "c47menu_hud_dot"); return bool(v & 0x60)
        def circle(): return g.plugin_call(asi, "c47menu_rating_get", (0,))   # SA circle frames drawn (rating.rs)
        def corner(name):                                  # the top band: health box left, item + ammo right
            img = g.shot(); img.save(os.path.join(OUT, "hud_toggle_%s.png" % name))
            a = np.asarray(img.convert("L"), dtype=int); h, w = a.shape
            return a[: h * 60 // 480, :]
        on = (hud(), off(), dot()); c_on = corner("on"); ci0 = circle(); wall(g, 0.5); ci1 = circle()
        print("start: %s %s dot %s" % on)
        g.press("f4")
        for _ in range(12):                                   # up to 3 s (ship load): hidden and the dot gone
            wall(g, 0.25)
            if off()["moved"] and not dot(): break
        wall(g, 0.25)
        hid = (hud(), off(), dot()); c_off = corner("off"); ci2 = circle(); wall(g, 0.5); ci3 = circle()
        print("after F4: %s %s dot %s" % hid)
        g.press("f4")
        for _ in range(12):
            wall(g, 0.25)
            if not off()["moved"] and dot(): break
        wall(g, 0.25)
        back = (hud(), off(), dot()); c_back = corner("back"); ci4 = circle(); wall(g, 0.5); ci5 = circle()
        print("SA circle frames: shown %d, F4 %d, back %d" % (ci1 - ci0, ci3 - ci2, ci5 - ci4))
        print("after F4 again: %s %s dot %s" % back)
        d_off = int((abs(c_off - c_on) > 40).sum()); d_back = int((abs(c_back - c_on) > 40).sum())
        print("HUD corner pixels changed: hidden %d, back %d" % (d_off, d_back))
        scale = c_on.size / (60 * 640)
        ok = (g.alive() and not on[1]["off"] and not on[1]["moved"]
              and hid[1]["off"] and hid[1]["moved"] and not hid[2]
              and not back[1]["off"] and not back[1]["moved"] and back[2]
              and d_off > 1200 * scale and d_back < d_off // 4
              and ci1 > ci0 and ci3 == ci2 and ci5 > ci4)                 # the SA circle goes with the HUD (owner, 016)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
