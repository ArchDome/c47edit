"""One game (C1_2): is the loose coin RRCoinFly found, where does it hang, is 47's room taken, and is it drawn when thrown?"""
import os, struct, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "tests"), os.path.join(H, "..", "re"), os.path.join(H, "..")]
import headless, test_checkpoint as tc, test_coin_shop as T
g = headless.Game("C1_HongKong/%s.zip" % (sys.argv[1] if len(sys.argv) > 1 else "C1_2"), cmds=["god 1", "invisible 1"], timeout=150, lock=True, plugins=[T.ASI])
try:
    g.advance(4.0); c = T.Coin(g); rb = tc._rb(g); u = g.p.u32
    def nm(o):
        try: return g.p.cstr(u(o + 0x34), 40)
        except Exception: return "?"
    print("exports", c.shop())
    mgr = u(g.sysinterface() + 0x59); db = g.remote.call(tc._vf(g, mgr, 0x30), (), this=mgr); out = g.remote.alloc(bytes(4))
    for n in (b"RRCoinFly\0", b"Items_Group\0", b"Coin\0"):
        g.p.write(out, bytes(4)); r = g.remote.call(tc._vf(g, db, 0x9c), (g.remote.alloc(n), out), this=db); print(n, hex(r or 0), hex(u(out)), hex(g.obj(u(out)) or 0) if u(out) else None)
    raw = struct.unpack("<%dI" % 0x40000, g.p.read(u(g._sysmem() + 0xd), 0x100000)); found = []
    for i, o in enumerate(raw):
        if o and o != 0xffffffff and nm(o) in ("RRCoinFly", "RRCoin_Model"):
            par = u(o + 0x44); found.append(o); print("object", i, hex(o), nm(o), "vt", hex(u(o) - rb), "parent", hex(par), nm(par) if par else None, "flags", hex(u(o + 0x3c)), "ref", hex(u(o - 4)))
    h = g.hero(); room = g.remote.call(u(u(h) + 0x10c), (0,), this=h) or 0
    if room: print("room", hex(room), nm(room), "vt", hex(u(room) - rb), "+43c", hex(u(u(room) + 0x43c) - rb), "+3a0", hex(u(u(room) + 0x3a0) - rb), "parent", nm(u(h + 0x44)))
    if room: print("room ref", hex(u(room - 4)))
    t0 = next((u(o + 0x44) for o in found if nm(o) == "RRCoin_Model"), 0); print("DropSound", t0 and hex(u(t0 + 0xd4)))
    grp = u(t0 + 0x44); t = u(grp + 0x70); ds = []
    while t and len(ds) < 60: ds.append((nm(t), hex(u(t + 0xd4)))); t = u(t + 0x48)
    print("all DropSounds", ds[:12]); print("time", g.time())
    tc.give(g, "Coin"); g.advance(0.5); a = c.main(); g.key_down("y"); g.advance(1.0); g.key_up("y"); g.advance(0.25)
    g.shot(os.path.join(T.OUT, "coin_fly_%s.png" % (sys.argv[1:] or ["C1_2"])[0])); print("in the air", a[:2], c.main()[:2], c.shop(), [round(T.f32(v)) for v in c.air()[:3]])
    g.advance(2); print("landed", c.main()[:2], c.shop()); g.shot(os.path.join(T.OUT, "coin_lies_%s.png" % (sys.argv[1:] or ["C1_2"])[0]))
finally: g.close()
