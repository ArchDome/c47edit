"""Probe (saves, dropped-item spot): move a dropped item that has come to rest, the way the engine's own code does it
(HitmanDlc 0xfcd... near ZGEOM_QRigidBody uses): rb = geom vfunc 0x248("ZGEOM_QRigidBody", create), rb vfunc 0xc(event,
param, msg) - events 1 / 2, 0x80 + msg id ("Activate") -, geom vfunc 0x160(&matrix, &pos) = set, 0x190 = get.
C1_2 + giveall: drop the Beretta92 (MSG_DROPITEM), 3 s; then for the wrapper and its model print the rigid body; then
try variants (arg: a | b | c) to put the item 3 m away and read where it is 3 s later.
  a: 0x160 only              b: rb ev 2, 0x160, rb ev 1, Activate      c: 0x160 on the model, then rb ev 1 + Activate
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
import headless, numpy as np
import test_checkpoint as tc
from test_quick_items import ASI
from item_msg_probe import send, inv
from world_items_probe import wrappers

def getpos(g, o):
    m = g.remote.alloc(bytes(64)); q = g.remote.alloc(bytes(16))
    g.remote.call(tc._vf(g, o, 0x190), (m, q), this=o)
    return m, np.array(struct.unpack("<3f", g.p.read(q, 12)))

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "b"
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        ber = [w for w, m in inv(g) if m == "Beretta92"][0]
        send(g, "MSG_DROPITEM", g.p.u32(ber - 4)); g.advance(4.0)
        w = ber; mdl = g.p.u32(w + 0x70)
        rbn = g.remote.alloc(b"ZGEOM_QRigidBody\0")
        for nm, o in (("model", mdl),):
            rb = g.remote.call(tc._vf(g, o, 0x248), (rbn, 0), this=o)
            _, p = getpos(g, o)
            print("%s %#x at %s: rigid body %#x%s" % (nm, o, p.round(), rb, (" vtable %#x" % (g.p.u32(rb) - g.p.modules()["hitmandlc.dlc"] + 0x0fcc0000)) if rb else ""))
        geom = mdl if mode in "cd" else w
        rb = g.remote.call(tc._vf(g, mdl, 0x248), (rbn, 0), this=mdl)
        fl = struct.unpack("<%df" % 0x40, g.p.read(rb, 0x100))
        print("rigid body floats near the model's position:", [(hex(4 * i), round(v)) for i, v in enumerate(fl) if 5 < abs(v) < 1e5])
        m, p = getpos(g, geom)
        tgt = p + np.array([300.0, 0.0, 0.0]); q = g.remote.alloc(struct.pack("<4f", *tgt, 0.0))
        act = tc._msg(g, "Activate")
        if mode == "b" and rb: g.remote.call(tc._vf(g, rb, 0xc), (2, 0, 0), this=rb)
        g.remote.call(tc._vf(g, geom, 0x160), (m, q), this=geom)
        if mode in "bc" and rb:
            g.remote.call(tc._vf(g, rb, 0xc), (1, 0, 0), this=rb)
            g.remote.call(tc._vf(g, rb, 0xc), (0x80, 0, act), this=rb)
        for t in (0.2, 1.0, 3.0):
            g.advance(t if t == 0.2 else t - (0.2 if t == 1.0 else 1.0))
            print("mode %s, %.1f s: wrapper %s model %s (target %s)" % (mode, t, getpos(g, w)[1].round(), getpos(g, mdl)[1].round(), tgt.round()))
        print("world:", [(hex(o), model, pname, pos) for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g) if model == "Beretta92"])
    finally:
        g.close()

if __name__ == "__main__":
    main()
