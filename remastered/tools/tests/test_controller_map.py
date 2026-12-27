"""Automated headless test: the controller's gameplay buttons come from c47menu.ini [ControllerMap] (re-controller.md
stage 1; pad_game.rs CTRLS / PADG_MAP replace the old hard-coded table).

c47menu copied to a test folder with its own ini: [ControllerMap] Reload=Y, Holster=X, Fire=RB, NextItem=None; every
other control keeps its default (= the old table). C1_2, fake pad (c47menu_fake_pad / c47menu_fake_pad2):
1. the map read: c47menu_padmap(i) = Fire RB, Sneak LT, Action A (default), Reload Y, Holster X, NextItem none,
   Quick2 none, Drag LS, TakeClothes none, Run RB, Crouch LT full, lean D-pad left / right (owner's defaults).
2. in the mission, the logical controls held at the last poll (c47menu_fake_pad2's return, PADG_HELD):
   Y held -> Reload (0x100), not Holster; X held -> Holster (0x200); RB held -> Fire (0x40); RT held -> no Fire;
   LT half (150) -> Sneak (0x20); LT full (255) -> Crouch (0x100_0000) and no Sneak.
`--stock`: the main checkout's c47menu.asi (no [ControllerMap]: no export, the old table) - expected to FAIL.
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = True      # wall-clock polling by the plugin
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]   # the map is still read (options page), the held controls are not
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "controller_map_plugins")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STOCK_SRC = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
A, B, X, Y, LB, RB, DUP = 0x1000, 0x2000, 0x4000, 0x8000, 0x100, 0x200, 0x1
LT, RT = 0x10000, 0x20000
PG_SNEAK, PG_FIRE, PG_RELOAD, PG_HOLSTER, PG_CROUCH = 0x20, 0x40, 0x100, 0x200, 0x100_0000
LT_FULL, DLEFT, DRIGHT = 0x40000, 0x4, 0x8

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_SRC if stock else SRC, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Controller]\nEnabled=1\nGameplay=1\nRumble=0\n"
                "[ControllerMap]\nReload=Y\nHolster=X\nFire=RB\nNextItem=None\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    res = {}
    def run(secs, frames=0):
        end = time.time() + secs; n = 0
        while time.time() < end or n < frames: g.step(1); n += 1; time.sleep(0.02)
    def held_with(buttons=0, lt=0, rt=0):
        """Hold buttons / triggers for a moment; the logical controls held at the last poll (while still held)."""
        g.plugin_call(asi, "c47menu_fake_pad2", (0, 0, lt, rt))
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
        run(0.15, 4)
        h = g.plugin_call(asi, "c47menu_fake_pad2", (0, 0, lt, rt))
        g.plugin_call(asi, "c47menu_fake_pad2", (0, 0, 0, 0)); g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0))
        run(0.5, 15)
        return h
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        try:
            m = [g.plugin_call(asi, "c47menu_padmap", (i,)) for i in range(25)]
        except KeyError:
            m = None
        print("padmap:", None if m is None else ["%#x" % v for v in m])
        res["map read from the ini"] = m is not None and (m[0], m[1], m[2], m[3], m[4], m[7], m[9], m[15], m[16], m[19], m[20], m[21], m[22]) \
            == (RB, LT, A, Y, X, 0, 0, 0x40, 0, RB, LT_FULL, DLEFT, DRIGHT)
        hy = held_with(Y); hx = held_with(X); hrb = held_with(RB); hrt = held_with(rt=255); hlt = held_with(lt=150); hltf = held_with(lt=255)
        print("held: Y %#x, X %#x, RB %#x, RT %#x, LT %#x" % (hy, hx, hrb, hrt, hlt))
        res["Y = Reload"] = hy & PG_RELOAD != 0 and hy & PG_HOLSTER == 0
        res["X = Holster"] = hx & PG_HOLSTER != 0 and hx & PG_RELOAD == 0
        res["RB = Fire"] = hrb & PG_FIRE != 0
        res["RT no longer fires"] = hrt & PG_FIRE == 0
        res["LT half = Sneak, full = Crouch"] = hlt & PG_SNEAK != 0 and hltf & PG_CROUCH != 0 and hltf & PG_SNEAK == 0
        g.plugin_call(asi, "c47menu_fake_pad", (0xffffffff, 0, 0))
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 7
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
