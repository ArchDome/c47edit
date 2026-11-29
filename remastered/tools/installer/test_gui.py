"""Test the installer window end to end without clicking: builds the real window, sets switches, runs
"Save and install" against a game folder, waits for it to finish, screenshots the window and checks the result.

python installer/test_gui.py GAME_DIR [--uninstall-after]
Uses the packaged data in build/nexus/<name>/ (features.ini there is restored afterwards).
"""
import os, sys, shutil, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import c47rr_install as inst, c47rr_gui as G
import tkinter as tk

PKG = os.path.join(C47, "build", "nexus", "C47 Remastered and Restored")
inst.ROOT = PKG; inst.DATA = os.path.join(PKG, "data"); inst.FEATURES = os.path.join(PKG, "features.ini")

def shot(root, path):
    from PIL import ImageGrab
    root.update(); x, y = root.winfo_rootx(), root.winfo_rooty()
    ImageGrab.grab((x, y, x + root.winfo_width(), y + root.winfo_height())).save(path)

def main():
    game = sys.argv[1]; keep = inst.FEATURES + ".orig"; shutil.copy2(inst.FEATURES, keep)
    try:
        G.dpi_aware(); root = tk.Tk(); app = G.App(root, inst); app.game.set(game)
        app.vars["one_hit_knives"].set(False)                  # a visible change: knives keep DamageMul 1
        root.update(); shot(root, os.path.join(HERE, "test_gui_before.png"))
        app.start(False)
        t0 = time.time()
        while app.busy and time.time() - t0 < 900: root.update(); time.sleep(0.05)
        app.pump(); root.update(); shot(root, os.path.join(HERE, "test_gui_after.png"))
        log = app.log.get("1.0", "end")
        print("install finished:", "Done - the mod is installed" in log, "| features.ini knives:",
              [l for l in open(inst.FEATURES) if l.startswith("one_hit_knives")])
        # check: knives not boosted in the installed C1_4
        import c47spk as S
        lv = S.Level(os.path.join(game, "C1_HongKong", "C1_4.zip"))
        mul = [o.get("DamageMul") for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name.startswith("CloseCombatKnife")]
        print("installed C1_4 knife DamageMul:", mul)
        if "--uninstall-after" in sys.argv:
            inst.install(game, True)
            print("uninstalled: C1_4 equals backup:",
                  open(os.path.join(game, "C1_HongKong", "C1_4.zip"), "rb").read() ==
                  open(os.path.join(game, inst.BACKUP_NAME, "C1_HongKong", "C1_4.zip"), "rb").read())
        root.destroy()
    finally:
        shutil.move(keep, inst.FEATURES)

if __name__ == "__main__":
    main()
