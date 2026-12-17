"""Probe (A2, part C of test_graphics_resolution): the game started like part C (real ASI loader with sound, h1w +
c47gfx from the install's scripts/), then c47gfx_state: bit 256 = h1w_loaded() (h1w.asi mapped AND its h47.ini path
found). Also the module order: is h1w.asi mapped, and does it load after c47gfx.asi?"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import gfx_common as G
from pe_util import Bin

def main():
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", sound=True)
    try:
        G.boot(g)
        if not hasattr(headless.Game, "_k32"):
            kb = Bin(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64", "kernel32.dll"))
            headless.Game._k32 = {n: kb.exports[n] - kb.base for n in ("LoadLibraryA", "GetProcAddress")}
        mods = g.p.modules()
        print("c47gfx.asi", hex(mods.get("c47gfx.asi", 0)), "h1w.asi", hex(mods.get("h1w.asi", 0)),
              "hitmandlc", hex(mods.get("hitmandlc.dlc", 0)), "enginedata", hex(mods.get("enginedata.dll", 0)))
        g.plugin_handles["gfx"] = mods["c47gfx.asi"]
        st = g.plugin_call("gfx", "c47gfx_state")
        print("c47gfx_state %#x  h1w_loaded %s" % (st, bool(st & 256)))
        for nm in ("c47menu", "c47turn"):
            if nm + ".asi" in mods:
                g.plugin_handles[nm] = mods[nm + ".asi"]
                print("%s_state %d" % (nm, g.plugin_call(nm, nm + "_state")))
        try: print("screen_tries", g.plugin_call("gfx", "c47gfx_screen_tries"))
        except KeyError: pass
        try:
            d = [g.plugin_call("gfx", "c47gfx_hookdbg", (i,)) for i in range(5)]
            print("hookdbg: slot at install %#x expected %#x c47menu mapped %d hooks %#x lasterr %d" % tuple(d))
        except KeyError: pass
        dlc = mods["hitmandlc.dlc"]; vt = dlc + 0x0feb5b88 - 0x0fcc0000
        rng = sorted((b, n) for n, b in mods.items())
        def where(a):
            best = max(((b, n) for b, n in rng if b <= a), default=None)
            return "%s+%#x" % (best[1], a - best[0]) if best else hex(a)
        for off, orig in ((0xe0, 0x0fd29eb0), (0xdc, 0x0fd2ac30), (0xd4, 0x0fd29c30), (0xd8, 0x0fd2b830), (0x90, 0x0fd2b420)):
            cur = g.p.u32(vt + off)
            print("StateConfigDisplay vt+%#x = %s (stock %s)" % (off, where(cur), "yes" if cur == dlc + orig - 0x0fcc0000 else "NO"))
        import test_menu_keys, time
        si = g.sysinterface()
        print("sysi +19/+1d %dx%d  +21/+25 %dx%d" % (g.p.u32(si + 0x19), g.p.u32(si + 0x1d), g.p.u32(si + 0x21), g.p.u32(si + 0x25)))
        def dump(tag, obj):
            modes = G.mode_table(g)
            for k in range(3):
                st = G.screen_state(g, obj); i = st["index"]
                print("%s +%ds: screen w/h %dx%d index %d -> %s (%d modes; 1280x720 at %s)" % (tag, k, st["w"], st["h"], i,
                      modes[i] if 0 <= i < len(modes) else None, len(modes), modes.index((1280, 720)) if (1280, 720) in modes else None))
                g.advance(1.0); time.sleep(1.0)
        obj = None
        for _ in range(4):
            test_menu_keys.keys(g, "arrowright,arrowright,arrowright,enter,w1.5,arrowdown,arrowdown,enter,w1.5")
            obj = G.find_screen(g)
            if obj: break
            test_menu_keys.keys(g, "esc,w2")
        if obj: dump("keys", obj)
        test_menu_keys.keys(g, "esc,w2,esc,w2")
        obj2 = G.open_graphics(g)
        print("click-opened", bool(obj2), "same object", obj2 == obj)
        if obj2: dump("click", obj2)
    finally:
        g.close()

if __name__ == "__main__":
    main()
