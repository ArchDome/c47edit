"""Automated headless test: the mouse wheel reaches the game while the context menu is open (c47menu items.rs
ctx_menu_open; playtest 004: "the wheel is broken in the context menu").

The WheelItems branch of the window hook took every wheel notch in a mission (to step the item menu), so the open
context menu (CUI +0xc = CrossHairSelection, byte +4 = open) never got one. Lockstep, C1_2, c47menu injected:
  1. menu closed: a notch -> taken by WheelItems (the game's wheel accumulator ZSysInterface+0xa9d is untouched)
  2. the CrossHairSelection's open byte set (the routing is what is tested, not the menu's own drawing): a notch ->
     the game's accumulator moves by the notch (120) and WheelItems queued nothing.
`--stock`: the plugin from before the fix is not kept, so --stock = no plugin: step 1 then reaches the game (FAIL).
"""
import ctypes, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "WheelItems", "0"), ("no_plugin", "c47menu")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
u32 = ctypes.windll.user32

def acc(g): return struct.unpack("<f", g.p.read(g.sysinterface() + 0xa9d, 4))[0]

def notch(g):
    u32.PostMessageW(g.hwnd, 0x020A, (120 << 16), 0); g.step(1)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.step(10)
        have = not stock and ASI in g.plugin_handles      # no c47menu (a sabotage): judge it, don't die in plugin_call
        if not stock and not have: print("c47menu is not loaded")
        cui = g.plugin_call(ASI, "c47menu_ctx") & 0x7fffffff if have else 0
        a0 = acc(g); notch(g); a1 = acc(g)
        print("menu closed: accumulator %+.0f -> %+.0f" % (a0, a1))
        if have and not cui: print("no CUI pointer from c47menu_ctx: the open-menu step can't run")
        if have and cui:
            cs = g.p.u32(cui + 0xc); old = g.p.read(cs + 4, 1)
            g.p.write(cs + 4, b"\x01")
            b0 = acc(g); notch(g); b1 = acc(g)
            st = g.plugin_call(ASI, "c47menu_ctx")
            g.p.write(cs + 4, old)
            print("CUI %#x, CrossHairSelection %#x; menu 'open': accumulator %+.0f -> %+.0f, plugin sees it open: %s" % (
                cui, cs, b0, b1, bool(st >> 31)))
            ok = a1 == a0 and abs(abs(b1 - b0) - 120) < 1 and g.alive()
        else:
            ok = False
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
