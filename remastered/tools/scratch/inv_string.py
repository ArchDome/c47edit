"""Scratch: save system milestone b (47's inventory). The config value "strHitmanInventory" (read by HitmanDlc
0xfd33370: [sysi+0x59]->vfunc 0x2c -> value store, ->vfunc 0xa0(name, buf)) holds "item\\ncount" lines. Is it the
LIVE inventory? Read it at mission start, after `giveall`, and after dropping the item in hand."""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
def inv():
    si = g.sysinterface(); mgr = g.p.u32(si + 0x59)
    store = g.remote.call(g.p.u32(g.p.u32(mgr) + 0x2c), (), this=mgr)
    buf = g.remote.alloc(bytes(4096)); name = g.remote.alloc(b"strHitmanInventory\0")
    rc = g.remote.call(g.p.u32(g.p.u32(store) + 0xa0), (name, buf), this=store)
    raw = g.p.read(buf, 4096)
    return rc, raw.split(b"\0\0")[0].decode("latin-1", "replace")
try:
    g.advance(2); g.press("esc"); g.advance(1)
    print("start:", inv())
    g.cmd("giveall"); g.advance(1)
    print("after giveall:", inv())
    g.press("drop"); g.advance(1.5)
    print("after drop:", inv())
finally:
    g.close()
