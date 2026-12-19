"""Automated headless test: dual pistols - one reload refills BOTH guns (c47menu dual_reload.rs, [Menu] DualReloadBoth).

C1_4 + giveall: Uzi first (clears dual mode), Holster, HOLD Tab (the DualKey) + quick key 2 twice = two pistols in
hand (Hardballer right, a second pistol left; the stock preset gives GunHardBaller + GunBeretta92Silenced / GunDerringer2:
whatever the menu offers). Each gun's clip count is a dword at item +0xed (hero vfunc 0x78c right, 0x788 left).
Fire 3 clicks (both guns fire: both clips drop 3), reload key, wait: both clips must be back to their full size
(read before the shots). Before the fix only the right hand's clip refilled. `--stock`: DualReloadBoth=0 (expected FAIL).
Needs the c47menu plugin built (mod/assets/plugins).   exit 0 = pass"""
import os, sys, shutil, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_quick_items as Q
import test_dual_quickkeys as D
RUN_ALONE = True
u32 = headless.u32
PLUG = os.path.join(TOOLS, "test-results", "dual_reload_plugin")

def clip(g, it): return struct.unpack_from("<i", g.p.read(it, 0x100), 0xed)[0]

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(Q.ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nDualReloadBoth=%d\n" % (0 if stock else 1))
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi])
    ok = False
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        def to(want):
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        to("SubUzi"); Q.click(g); g.advance(0.8)
        g.press("holster"); Q.settle(g, 1.0)
        g.key_down("map"); g.step(3)
        names = []
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0); names.append(Q.bar_row(g)[1]); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        print("picked", names, "hands", D.hands(g, hero))
        if not R or not L or R == L: print("FAIL: not dual-wielding"); sys.exit(1)
        full = (clip(g, R), clip(g, L))
        c = (240 << 16) | 320
        for _ in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
        shot = (clip(g, R), clip(g, L))
        g.press("reload"); g.advance(5.0)
        after = (clip(g, R), clip(g, L))
        dbg = 0 if stock else g.plugin_call(asi, "c47menu_dual_reload")
        print("clips (right, left): full %s, after 3 clicks %s, after reload %s; plugin dbg %#x" % (full, shot, after, dbg))
        ok = shot[0] < full[0] and shot[1] < full[1] and after == full
        print("both guns shot and are full again" if ok else "FAIL: both clips must be full after one reload")
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
