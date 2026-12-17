"""Probe (fp-re): hand slots of a menu-taken weapon before / after Q (C1_4 giveall, quick key 3 = SMG).
Slot B = hero+0x250 (+0x75e bit 0x100, vfunc 0x78c), slot A = hero+0x24c (bit 0x200, vfunc 0x788); type = info +0xd9."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import settle, in_hand, click
from fp_queue_probe import q
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS.update({"3": (0x33, 0x04), "4": (0x34, 0x05), "5": (0x35, 0x06), "6": (0x36, 0x07)})

def slots(g, h):
    u = g.p.u32
    return "B %x A %x 75e %08x hand %s" % (u(h + 0x250), u(h + 0x24c), u(h + 0x75e), in_hand(g, h))

def main():
    key = sys.argv[1] if len(sys.argv) > 1 else "3"
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(1.5); h = g.hero()
        g.press(key); settle(g, 2.0); click(g); g.advance(1.5)
        print("taken:", slots(g, h), q(g, h))
        for rep in range(2):
            g.press("holster")
            for i in range(4):
                settle(g, 0.3); g.advance(0.5); print(" Q%d" % (rep + 1), slots(g, h), q(g, h))
    finally:
        g.close()

if __name__ == "__main__":
    main()
