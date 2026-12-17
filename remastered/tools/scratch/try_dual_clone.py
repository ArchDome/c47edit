"""Scratch spike (a2-buymenu, "buy two of each pistol"): does the engine's dual wield (item menu MultipleSelection =
Ctrl / the mod's Tab) take a pistol + a CLONE of the same pistol? Two copies of one item merge in the inventory
(FIXES 2026-11-29), so a second copy has to be its own item. C1_4: GunHardBaller cloned as "GunSilverballer" (the
slot-7 DLL patch of try_silverballer_shop.py, test install restored afterwards), giveall, select the Hardballer,
then hold Ctrl and select the clone.  Screens -> test-results/dual_clone_*.png"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from try_silverballer_shop import patch_dll
from try_silverballer_mission import build, shutil_copy
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results")
u32 = headless.u32

def main():
    dll = os.path.join(headless.GAME, "HitmanDlc.dlc"); bak = dll + ".rrbak"
    path, rel = headless.private_level("C1_HongKong")
    data = patch_dll(dll); shutil_copy(dll, bak)
    try:
        open(dll, "wb").write(data)
        build(path, "--noclone" not in sys.argv)
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=120,
                          plugins=[] if "--noplug" in sys.argv else [Q.ASI])
        try:
            g.advance(1.5)
            hero = g.hero()
            def pick(want, ctrl=False):
                if ctrl: g.key_down("ctrl"); g.step(2)
                got = None
                for _ in range(40):
                    g.press("pagedown"); g.step(3)
                    try: got = Q.bar_row(g)[1]
                    except Exception: got = None
                    if got and got.lower() == want.lower(): break
                g.shot(os.path.join(OUT, "dual_clone_menu_%s.png" % want))
                Q.click(g); g.advance(0.5)
                if ctrl: g.key_up("ctrl"); g.step(2)
                print("picked %s (bar: %s), in hand %s" % (want, got, Q.in_hand(g, hero)))
            try: print("rows:", [r[1] for r in Q.menu(g)[1]])
            except Exception as ex: print("rows: -", ex)
            seen = []
            for _ in range(30):
                g.press("pagedown"); g.step(3)
                try: seen.append(Q.bar_row(g)[1])
                except Exception: seen.append(None)
            print("bar cycle:", seen)
            pick("GunHardBaller")
            g.advance(1.5); g.shot(os.path.join(OUT, "dual_clone_1_one.png"))
            pick("GunSilverballer", ctrl=True)
            g.advance(1.5); g.shot(os.path.join(OUT, "dual_clone_2_two.png"))
            c = ((240 << 16) | 320)
            for _ in range(2):
                u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.4)
            g.shot(os.path.join(OUT, "dual_clone_3_fired.png"))
            print("alive:", g.alive())
        finally:
            g.close()
    finally:
        os.replace(bak, dll)
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

if __name__ == "__main__":
    main()
