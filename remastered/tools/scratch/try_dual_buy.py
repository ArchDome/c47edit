"""Scratch (a2-buymenu): the laptop shop's 2x box (c47menu dual_buy.rs, [Menu] DualBuy=1; TEST built with
dual_pistols = yes). Real menu -> C1_2 Equipment: the boxes are made, click the Hardballer's 2x (money screens before
/ after), Enter -> mission: the hidden GunHardBaller2 must be handed over; then the owner's dual wield (hold Tab,
click GunHardBaller and GunHardBaller2) -> 47's two hands (vfunc 0x78c right, 0x788 left). Hitman.sav restored.
Screens -> test-results/dual_buy_*.png"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_laptop_previews import centre, objects
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)

def main():
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrtest"; shutil.copy2(sav, bak)
    try:
        asi = os.path.join(headless.GAME, "scripts", "c47menu.asi")
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
        try:
            g.capture_log()
            g.menu_start_level("C1_2", laptop_pages=4); g.advance(2)
            st = lambda: (g.plugin_call(asi, "c47menu_dual_buy"), g.plugin_call(asi, "c47menu_dual_bits"))
            print("after page: dual_buy %#x bits %#x" % st())
            def shot(tag): g.menu_point(320, 330); g.advance(0.5); g.shot(os.path.join(OUT, "dual_buy_%s.png" % tag))
            shot("0_page")
            boxes = [centre(g, p) for p, nm in objects(g) if nm == "RR2x"]
            rows = sorted((centre(g, p)[1], nm[12:]) for p, nm in objects(g) if nm.startswith("Checkbutton_"))
            print("boxes", boxes); print("rows", rows)
            hb = [c for c in rows if "Hardballer" in c[1]]
            if not boxes or not hb: print("no box / no Hardballer row"); return
            bx = min(boxes, key=lambda b: abs(b[1] - hb[0][0]))
            g.menu_click(*bx); g.advance(1.0)
            print("after 2x click: dual_buy %#x bits %#x" % st()); shot("1_2x_on")
            g.take_log(); g.press("enter"); g.advance(12)
            print("in mission: dual_buy %#x bits %#x" % st())
            seen = []
            for _ in range(14):
                g.press("pagedown"); g.step(4)
                try: seen.append(Q.bar_row(g)[1])
                except Exception: seen.append(None)
            print("bar cycle:", seen)
            hero = g.hero()
            def to(want):
                for _ in range(40):
                    g.press("pagedown"); g.step(3)
                    try: got = Q.bar_row(g)[1]
                    except Exception: got = None
                    if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
                return False
            for k, (one, two) in enumerate((("GunHardBaller", "GunHardBaller2"), ("GunHardBaller2", "GunHardBaller"),
                                             ("GunDeserteagle", "GunHardBaller2"))):
                if k: to("GunBeretta92Silenced"); Q.click(g); g.advance(0.8)     # a single other gun first
                g.press("holster"); g.advance(1.0)
                g.key_down("map"); g.step(3)
                a = to(one); Q.click(g); g.advance(0.4)
                b = to(two); Q.click(g); g.advance(0.4)
                g.key_up("map"); g.step(3); g.advance(1.5); g.shot(os.path.join(OUT, "dual_buy_2_mission_%d.png" % k))
                vt = g.p.u32(hero); hands = []
                for vf in (0x78c, 0x788, 0x794):
                    r = g.remote.call(g.p.u32(vt + vf), (), this=hero)
                    try: nm = g.p.cstr(g.p.u32(g.p.u32(r + 0x70) + 0x34), 40) if r > 0x10000 else ""
                    except Exception: nm = "?"
                    hands.append("%#x %s" % (r, nm))
                print("%s + %s: found %s/%s; right / left / two-gun: %s" % (one, two, a, b, hands))
            print("alive:", g.alive())
        finally:
            g.close()
    finally:
        os.replace(bak, sav)

if __name__ == "__main__":
    main()
