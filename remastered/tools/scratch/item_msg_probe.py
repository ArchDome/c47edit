"""Probe (saves, full save step 4): can a plugin pick a world item up / drop one at once, with the engine's own
messages? 47 gets MSG_PICKUPITEM / MSG_DROPITEM via hero vfunc 0x268(id, &params, 0) where params is the engine's
named-parameter block (ctor 0xfe80250, int param 0xfe80610(name, value) ret 8, dtor 0xfe803f0) holding
rItem = the item wrapper's ref - what CUI InventorySelection (0xfcf5xxx) does for a drop. Run on the game thread.
C1_2 + giveall: (1) pick up the level's R93Tactical (a wrapper parented to a level group), (2) drop the Beretta92.
Prints the world wrappers (parent not ROOT) and 47's inventory after each.
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
from test_quick_items import ASI
from world_items_probe import wrappers

P = lambda v: struct.pack("<I", v & 0xffffffff)

def send(g, msg, ref):
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    buf = g.remote.alloc(bytes(0x80)); name = g.remote.alloc(b"rItem\0"); mid = tc._msg(g, msg); h = g.hero()
    code = (b"\x60"
            + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe80250 + rb) + b"\xff\xd0"
            + b"\x68" + P(ref) + b"\x68" + P(name) + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe80610 + rb) + b"\xff\xd0"
            + b"\x6a\x00" + b"\x68" + P(buf) + b"\x68" + P(mid) + b"\xb9" + P(h) + b"\x8b\x01" + b"\xff\x90" + P(0x268)
            + b"\xb9" + P(buf) + b"\xb8" + P(0x0fe803f0 + rb) + b"\xff\xd0"
            + b"\x61\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(2)

def inv(g):
    """47's items (model names) - like test_checkpoint.inventory, skipping wrappers without a model."""
    h = g.hero(); lst = g.remote.alloc(bytes(1024)); rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    g.remote.call(0x0fe7e8f0 + rb, (), this=lst)
    g.remote.call(tc._vf(g, h, 0x268), (tc._msg(g, "MSG_GETINVENTORYLIST"), lst, 0), this=h)
    d = g.p.u32(lst + 4); out = []
    if not d: return out
    for i in range(g.p.u32(d + 8)):
        w = g.obj(g.p.u32(d + 12 + 4 * i))
        m = g.p.u32(w + 0x70) if w else 0
        out.append((w, g.p.cstr(g.p.u32(m + 0x34), 48) if m else "?"))
    return out

def world(g):
    return [(hex(o), model, pname, pos) for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g) if pname != "ROOT"]

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        print("47 at", [round(v) for v in g.hero_pos()])
        print("world:", world(g)); print("inventory:", sorted(m for _, m in inv(g)))
        import numpy as np
        if "--remove" in sys.argv:
            hb = [w for w, m in inv(g) if m == "Hardballer"]
            h = g.hero(); g.remote.call(tc._vf(g, h, 0x268), (tc._msg(g, "MSG_REMOVEITEMFROMINVENTORY"), g.p.u32(hb[0] - 4), 0), this=h)
            g.advance(2.0); print("after REMOVE Hardballer: world:", world(g)); print("   inventory:", sorted(m for _, m in inv(g)))
        p0 = np.array(g.hero_pos()); tc.move(g, g.hero(), p0 + np.array([0.0, 10.0, 600.0])); g.advance(0.5)
        print("47 moved to", [round(v) for v in g.hero_pos()])
        ber = [w for w, m in inv(g) if m == "Beretta92"]
        send(g, "MSG_DROPITEM", g.p.u32(ber[0] - 4)); g.advance(2.0)
        print("after DROP Beretta92 there: world:", world(g)); print("47 at", [round(v) for v in g.hero_pos()])
    finally:
        g.close()

if __name__ == "__main__":
    main()
