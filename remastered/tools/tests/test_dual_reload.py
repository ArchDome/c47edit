"""Automated headless test: dual pistols - one reload refills BOTH guns (c47menu dual_reload.rs, [Menu] DualReloadBoth).

C1_4 + giveall: Uzi first (clears dual mode), Holster, HOLD Tab (the DualKey) + quick key 2 twice = two pistols in
hand (Hardballer right, a second pistol left; the stock preset gives GunHardBaller + GunBeretta92Silenced / GunDerringer2:
whatever the menu offers). Each gun's clip count is a dword at item +0xed (hero vfunc 0x78c right, 0x788 left).
Fire 3 clicks (both guns fire: both clips drop 3), reload key: the reload plays TWICE (right gun, then left gun; the left clip
refills when the second one ends); both clips back to full size, second takes about as long as the first. Then only the right
clip is lowered: ONE reload (left already full). Screenshots in test-results/dual_reload/. Before the fix only the right refilled. `--stock`: DualReloadBoth=0 (expected FAIL).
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
SHOTS = os.path.join(TOOLS, "test-results", "dual_reload")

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
        os.makedirs(SHOTS, exist_ok=True)
        def run_reload(tag, shots):
            """press reload, poll every 0.1 s; returns (t right full, t left full, t both full or None)"""
            if shots: g.shot(os.path.join(SHOTS, tag + "_1_before.png"))
            g.press("reload"); t = 0.0; tr = tl = None; mid = first = False
            while t < 14.0:
                g.advance(0.1); t += 0.1
                r, l = clip(g, R), clip(g, L)
                if shots and not first and t >= 0.6: g.shot(os.path.join(SHOTS, tag + "_2_first_reload.png")); first = True
                if r == full[0] and tr is None: tr = t
                if l == full[1] and tl is None: tl = t
                if shots and not mid and tr is not None and tl is None and t >= tr + 0.5:
                    g.shot(os.path.join(SHOTS, tag + "_3_second_reload.png")); mid = True
                if tr is not None and tl is not None: break
            if shots: g.advance(1.0); g.shot(os.path.join(SHOTS, tag + "_4_after.png"))
            return tr, tl, t
        # A: both guns low (3 real shots)
        tA = run_reload("A_both_low", True); g.advance(1.5)
        after = (clip(g, R), clip(g, L))
        dbg = 0 if stock else g.plugin_call(asi, "c47menu_dual_reload")
        print("A both low: clips full %s, after 3 clicks %s, after reload %s; (t right, t left, t end) %s; plugin dbg %#x" % (full, shot, after, tA, dbg))
        # B: only the right gun low (memory write): one reload
        g.p.write(R + 0xed, struct.pack("<i", max(1, full[0] - 3))); g.advance(0.5)
        lowB = (clip(g, R), clip(g, L))
        tB = run_reload("B_right_low", True); g.advance(1.5)
        afterB = (clip(g, R), clip(g, L))
        print("B right low only: before %s after %s; (t right, t left, t end) %s" % (lowB, afterB, tB))
        ok = shot[0] < full[0] and shot[1] < full[1] and after == full and afterB == full
        if not stock and ok:
            # stock reload length = the right gun's; second reload must take about as long again
            d1, d2 = tA[0], (tA[1] or 99) - tA[0]
            ok = tA[1] is not None and 0.6 * d1 <= d2 <= 1.5 * d1 and tB[1] is not None and tB[1] <= tB[0] + 0.15
            print("first reload %.1f s, second %.1f s (about equal expected); B single reload: left full at %s, right at %s" % (d1, d2, tB[1], tB[0]))
        print("both guns shot, both full again" if ok else "FAIL: expectations not met")
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
