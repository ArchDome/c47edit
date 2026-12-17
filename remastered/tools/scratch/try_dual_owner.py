"""Scratch (a2-buymenu): dual wield the owner's way - in the item menu HOLD Tab (the mod's DualKey) and, while it is
held, click two pistols; both should be equipped. C1_4 of an install built with new_silverballers = yes, giveall.
Pairs: Hardballer + the new Silverballer, then stock pairs. Each: holster, Tab down, pick A, pick B, Tab up, screen
(before and after one shot). Screens -> test-results/dual_owner_*.png
--keys: pick both with the quick key "2" (Tab held) instead of PageDown stepping, twice in a row. DUAL_ASI = a c47menu
build to inject instead of the install's."""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
u32 = headless.u32
SECOND = [("GunHardBaller", "GunHardBaller2"), ("GunSilverballer", "GunSilverballer2"), ("GunSilverballerSD", "GunSilverballerSD2"),
          ("GunBeretta92", "GunBeretta92_2"), ("GunBeretta92Silenced", "GunBeretta92_Silenced2"),
          ("GunDeserteagle", "GunDeserteagle2"), ("GunDerringer", "GunDerringer2")]     # --second: rr_second_pistols
PAIRS = [("GunBeretta92", "GunBeretta92Silenced"), ("GunHardBaller", "GunSilverballer"), ("GunHardBaller", "GunDeserteagle"), ("GunSilverballer", "GunHardBaller")]

def main():
    asi = os.environ.get("DUAL_ASI") or os.path.join(headless.GAME, "scripts", "c47menu.asi")   # no sound = no ASI loader: inject the install's (DUAL_ASI: another build)
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=150, plugins=[asi])
    try:
        g.advance(1.5)
        hero = g.hero()
        keys = g.p.modules()  # noqa (keeps the module list warm)
        def to(want):
            got = None
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        for a, b in (SECOND if "--second" in sys.argv else [("keys", "keys")] * 2 if "--keys" in sys.argv else PAIRS):
            tag = "%s+%s" % (a[3:], b[3:])
            to("SubUzi"); Q.click(g); g.advance(0.8)                      # a single other gun first: clears dual mode
            g.press("holster"); Q.settle(g, 1.0)   # the plugin runs in wall-clock time
            g.key_down("map"); g.step(3)                              # Tab held through both clicks
            if "--keys" in sys.argv:                                    # quick key "2" twice (menu order, 0d4efe3)
                got = []
                for _ in range(2):
                    g.press("2"); Q.settle(g, 2.0); got.append(Q.bar_row(g)[1]); Q.click(g); g.advance(0.4)
                ok_a, ok_b = got
            else:
                ok_a = to(a); Q.click(g); g.advance(0.4)
                ok_b = to(b); Q.click(g); g.advance(0.4)
            g.key_up("map"); g.step(3); g.shot(os.path.join(OUT, "dual_owner_%s_up.png" % tag))
            g.advance(1.5); g.shot(os.path.join(OUT, "dual_owner_%s.png" % tag))
            c = (240 << 16) | 320
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
            g.shot(os.path.join(OUT, "dual_owner_%s_fired.png" % tag))
            print("%s: found %s/%s, in hand %s" % (tag, ok_a, ok_b, Q.in_hand(g, hero)))
            for off in range(0x40, 0x60, 4):                              # hand slots near +0x4c (right hand)
                it = g.p.u32(hero + off)
                try: nm = g.p.cstr(g.p.u32(g.p.u32(it + 0x70) + 0x34), 40) if it else "-"
                except Exception: nm = "?"
                print("   hero+%#x = %#x %s" % (off, it, nm))
            vt = g.p.u32(hero)                                            # NPC two-gun code (FIXES Dual-wield): 0x78c /
            for vf in (0x788, 0x78c, 0x790, 0x794):                       # 0x790 hand items?, 0x794 two-gun flag?
                try:
                    r = g.remote.call(g.p.u32(vt + vf), (), this=hero)
                    try: nm = g.p.cstr(g.p.u32(g.p.u32(r + 0x70) + 0x34), 40) if r > 0x10000 else ""   # its mesh
                    except Exception: nm = "?"
                    print("   vfunc %#x -> %#x %s" % (vf, r, nm))
                except Exception as e: print("   vfunc %#x: %s" % (vf, e))
        print("alive:", g.alive())
    finally:
        g.close()
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)

if __name__ == "__main__":
    main()
