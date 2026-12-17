"""Scratch (a2-buymenu): can the sawed-off and the Uzi be dual wielded the owner's way? (Coordinator 16:16)
C1_4 of the TEST install, with a hidden second copy of GunSawnOffShotgun and SubUzi cloned in (like rr_second_pistols),
giveall + the two clones. In the item menu hold Tab and click the first copy, then the second; report the hand slots
(vfunc 0x78c right, 0x788 left, 0x794 two-gun flag) and screens (before/after one shot) -> test-results/dual2h_*.png"""
import os, sys, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import c47spk as S
import rr_new_pistols as N
import test_quick_items as Q

OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)
u32 = headless.u32
CLONES = (("GunSawnOffShotgun", "GunSawnOffShotgun2"), ("SubUzi", "SubUzi2"))
PAIRS = CLONES + (("GunSawnOffShotgun", "GunHardBaller"), ("SubUzi", "GunHardBaller"))

def build(src, out):
    lv = S.Level(src)
    for a, b in CLONES:
        g = N.item_group(lv, a)
        c = lv.clone_subtree(g, b)
        for e in c.dbl.entries:
            if isinstance(e[2], str) and e[2].lower() == a.lower(): e[2] = b
        lv.dirty.add(c)
    for a, b in CLONES: N.clone_button(lv, a, b)
    lv.dirty.add(lv.objects[0])
    lv.save(out)

def main():
    asi = os.path.join(headless.GAME, "scripts", "c47menu.asi")
    path, rel = headless.private_level("C1_HongKong")
    build(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], lock=True, timeout=150, plugins=[asi])
    try:
        g.advance(1.5)
        hero = g.hero()
        names = []
        for _ in range(60):
            g.press("pagedown"); g.step(3)
            try: names.append(Q.bar_row(g)[1])
            except Exception: names.append(None)
        print("bar rows seen:", sorted(set(n for n in names if n)))
        def to(want):
            for _ in range(60):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower() == want.lower(): return True
            return False
        for a, b in PAIRS:
            tag = "%s+%s" % (a, b)
            to("GunBeretta92"); Q.click(g); g.advance(0.8)
            g.press("holster"); g.advance(1.0)
            g.key_down("map"); g.step(3)
            ok_a = to(a); Q.click(g); g.advance(0.4)
            ok_b = to(b); Q.click(g); g.advance(0.4)
            g.key_up("map"); g.step(3)
            g.advance(1.5); g.shot(os.path.join(OUT, "dual2h_%s.png" % tag))
            c = (240 << 16) | 320
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(0.6)
            g.shot(os.path.join(OUT, "dual2h_%s_fired.png" % tag))
            print("%s: found %s/%s, in hand %s" % (tag, ok_a, ok_b, Q.in_hand(g, hero)))
            vt = g.p.u32(hero)
            for vf in (0x788, 0x78c, 0x794):
                try:
                    r = g.remote.call(g.p.u32(vt + vf), (), this=hero)
                    try: nm = g.p.cstr(g.p.u32(g.p.u32(r + 0x70) + 0x34), 40) if r > 0x10000 else ""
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
