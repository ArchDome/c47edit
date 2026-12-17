"""Probe: the live shop table (c47menu shop_rows.rs, [Armory] Enabled=1) - rows 0..10 and the state export."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
PLUG = os.path.join(TOOLS, "test-results", "armory_previews_plugin"); asi = os.path.join(PLUG, "c47menu.asi")
g = headless.Game("C1_HongKong/C1_3_Laptop.zip", lock=True, timeout=90, own_profile=True, plugins=[asi])
try:
    g.advance(3)
    st = g.plugin_call(asi, "c47menu_shop_rows", ())
    print("shop_rows state %#x (sites %d rows %d counts %d)" % (st, st & 0xffff, st >> 16 & 0xff, st >> 24))
    dlc = g.p.modules()["hitmandlc.dlc"]; lea = dlc + 0x0fd30c2a - 0x0fcc0000
    t = g.p.u32(lea + 2); print("lea byte %#x table %#x" % (g.p.read(lea, 1)[0], t))
    for i in range(10):
        f, n, h = struct.unpack("<3I", g.p.read(t + i * 24, 12)); fl = struct.unpack("<f", g.p.read(t + i * 24 + 12, 4))[0]
        cs = lambda a: g.p.cstr(a, 48) if a else None
        print(i, hex(f), cs(n), cs(h), fl)
finally:
    g.close()
