"""Automated headless test: keys bound by their left / right form fire, and the eaten Ctrl still sizes the HUD
(Antigravity review 2026-12-01: options.rs stores L/R Shift/Ctrl/Alt (0xa0-0xa5), the key hooks compared only the
plain key and ignored WM_SYSKEYDOWN; keys.rs eats Ctrl while a DualKey is set, and c47hud's Ctrl + '=' never fired).

C1_2 (test load), c47menu + c47hud with their own inis: DragKey=163 (R Ctrl), BulletTimeKey=164 (L Alt), DualKey Tab,
QuickRestartKey=161 (R Shift).
1. R Ctrl (VK_CONTROL + the extended bit) -> a drag key press (c47menu_keys[0]).
2. L Ctrl -> no drag press; held: c47menu_keys[3] = 1; '=' meanwhile -> c47hud's scale changes; released: 0.
3. L Alt (WM_SYSKEYDOWN VK_MENU) -> bullet time (the time scale 1.0 -> 0.1), again -> 1.0.
4. R Shift (scan 0x36) once -> the restart toast is armed (c47menu_restart's armed bit); L Shift does not arm it.
"""
import contextlib
import os, sys, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "DragKey", "0"), ("ini", "c47menu", "Menu", "QuickRestartKey", "0")]   # key 0 = row not shown, Hitman.cfg not applied (native_keys.rs:522); NativeKeys=0 would keep the same keys from the ini
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "lr_modkeys_plugins")
u32 = headless.u32

def post(g, msg, vk, scan, ext=False, up=False):
    lp = 1 | (scan << 16) | ((1 << 24) if ext else 0) | ((3 << 30) if up else 0)
    u32.PostMessageW(g.hwnd, msg + (1 if up else 0), vk, lp); g.step(3)

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nDragKey=163\nBulletTimeKey=164\nDualKey=9\nQuickRestartKey=161\nJumpKey=0\n")   # no jump: it takes L Alt first (window.rs jp_msg)
    with open(os.path.join(PLUG, "c47hud.ini"), "w") as f: f.write("[HUD]\nScale=auto\n")
    asi, hud = os.path.join(PLUG, "c47menu.asi"), os.path.join(PLUG, "c47hud.asi")
    cfgk = contextlib.ExitStack()    # the plugin takes its keys from Hitman.cfg (native keys): bind there, restored at the end
    cfgk.enter_context(headless.cfg_keys({"RRDragBody": 0xa3, "RRBulletTime": 0xa4, "RRDualWield": 9, "RRRestart": 0xa1}))
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi, hud])
    res = {}
    try:
        g.advance(1.5)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        keys = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_keys\0")))
        kv = lambda i: g.p.u32(keys + 4 * i)
        si = g.sysinterface(); ts = lambda: struct.unpack("<f", g.p.read(si + 0x398d, 4))[0]
        d0 = kv(0)
        post(g, 0x0100, 0x11, 0x1d, ext=True); post(g, 0x0100, 0x11, 0x1d, ext=True, up=True)
        res["R Ctrl drags"] = kv(0) == d0 + 1
        s0 = g.plugin_call(hud, "c47hud_scale_x100")
        post(g, 0x0100, 0x11, 0x1d); held = kv(3)
        post(g, 0x0100, 0xbb, 0x0d); post(g, 0x0100, 0xbb, 0x0d, up=True); g.step(10)
        s1 = g.plugin_call(hud, "c47hud_scale_x100")
        post(g, 0x0100, 0x11, 0x1d, up=True)
        print("L Ctrl: drag %d -> %d, held flag %d -> %d, HUD scale %d -> %d" % (d0, kv(0), held, kv(3), s0, s1))
        res["L Ctrl no drag"] = kv(0) == d0 + 1
        res["Ctrl + = sizes the HUD"] = held == 1 and kv(3) == 0 and s1 != s0
        post(g, 0x0104, 0x12, 0x38); post(g, 0x0104, 0x12, 0x38, up=True); t1 = ts()
        post(g, 0x0104, 0x12, 0x38); post(g, 0x0104, 0x12, 0x38, up=True); t2 = ts()
        print("L Alt: time scale %.2f -> %.2f, bullet time presses %d" % (t1, t2, kv(1)))
        res["L Alt bullet time"] = abs(t1 - 0.1) < 0.01 and abs(t2 - 1.0) < 0.01
        r0 = g.plugin_call(asi, "c47menu_rs_armed")
        post(g, 0x0100, 0x10, 0x2a); post(g, 0x0100, 0x10, 0x2a, up=True); r1 = g.plugin_call(asi, "c47menu_rs_armed")
        post(g, 0x0100, 0x10, 0x36); post(g, 0x0100, 0x10, 0x36, up=True); r2 = g.plugin_call(asi, "c47menu_rs_armed")
        print("restart state: %#x, L Shift %#x, R Shift %#x" % (r0, r1, r2))
        res["R Shift arms restart, L Shift not"] = r0 == 0 and r1 == 0 and r2 == 1
        res["alive"] = g.alive()
    finally:
        g.close(); cfgk.close()
    print(res)
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
