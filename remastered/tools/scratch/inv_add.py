"""Scratch: save system b - give 47 an item the way the level start does (HitmanDlc ~0xfd03200: id =
msgmgr 0xf8("MSG_ADDITEMTOINVENTORY"); Items_Group = [sysi+0x59] vfunc 0x30 -> vfunc 0x9c("Items_Group", &out);
template = Items_Group vfunc 0x3fc(name, 0); hero vfunc 0x268(id, [template - 4] = its ref)).
Lists the Items_Group children, the inventory (MSG_GETINVENTORYLIST) before / after adding one template, and which
field of an inventory wrapper points at its template."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
CR = []
WANT = sys.argv[1] if len(sys.argv) > 1 else "SubUzi"
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], crash=CR)
try:
    g.advance(2); g.press("esc"); g.advance(1)
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; R = lambda v: "%08x" % (v - rb)
    h = g.hero(); msys = g.p.u32(g.sysinterface() + 0x59)
    def call(func, args, this):
        res = g.remote.alloc(bytes(4)); code = b"\x53\x89\xE3"                 # push ebx; mov ebx, esp
        for a in reversed(args): code += b"\x68" + struct.pack("<I", a)
        code += b"\xB9" + struct.pack("<I", this) + b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"
        code += b"\x89\xDC\x5B\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"  # mov esp, ebx; pop ebx; mov [res], eax
        return g.remote._run(code, res, 60)
    vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    name = lambda o: g.p.cstr(g.p.u32(o + 0x34), 48)
    def msgid(s):
        return call(vf(msys, 0xf8), (g.remote.alloc(s.encode() + b"\0"), 0x0fedfc98 + rb, 1), msys)
    def inventory():
        lst = g.remote.alloc(bytes(1024))
        call(0x0fe7e8f0 + rb, (), lst)
        call(vf(h, 0x268), (msgid("MSG_GETINVENTORYLIST"), lst), h)
        d = g.p.u32(lst + 4); n = g.p.u32(d + 8)
        return [g.obj(g.p.u32(d + 12 + 4 * i)) for i in range(n)]
    db = call(vf(msys, 0x30), (), msys)
    out = g.remote.alloc(bytes(4))
    call(vf(db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), db)
    grp = g.p.u32(out); print("lookup -> %08x" % grp)
    if grp < 0x1000000: grp = g.obj(grp)
    print("Items_Group %08x vt %s %r" % (grp, R(g.p.u32(grp)), name(grp) if grp else None))
    kids = []; c = g.p.u32(grp + 0x70)
    while c and len(kids) < 200: kids.append(c); c = g.p.u32(c + 0x48)
    print("%d templates: %s" % (len(kids), ", ".join(name(k) for k in kids)))
    inv = inventory()
    for w in inv:
        links = []
        for k in range(0, 0x200, 4):
            x = g.p.u32(w + k)
            for kk in kids:
                if x == kk or x == g.p.u32(kk - 4): links.append("+%x=%s%s" % (k, name(kk), "(ref)" if x != kk else ""))
        print("   inv %08x model %r links %s" % (w, name(g.p.u32(w + 0x70)), links))
    t = call(vf(grp, 0x3fc), (g.remote.alloc(WANT.encode() + b"\0"), 0), grp)
    print("template %r -> %08x, ref %08x" % (WANT, t, g.p.u32(t - 4) if t else 0))
    if t and g.p.u32(t - 4):
        call(vf(h, 0x268), (msgid("MSG_ADDITEMTOINVENTORY"), g.p.u32(t - 4)), h)
        g.advance(1)
        print("after add: %s" % [name(g.p.u32(w + 0x70)) for w in inventory()])
    def children(o):
        out = []; c = g.p.u32(o + 0x70)
        while c and len(out) < 100: out.append(name(c)); c = g.p.u32(c + 0x48)
        return out
    for model in ("Uzi", "Hardballer", "PianoWire", "KnifePentagon", "BombCar"):
        print("model %-14s in templates: %s" % (model, [name(k) for k in kids if model in children(k)]))
    inv = inventory(); bomb = [w for w in inv if name(g.p.u32(w + 0x70)) == "BombCar"][0]
    print("bomb wrapper ref %08x obj(ref) %08x" % (g.p.u32(bomb - 4), g.obj(g.p.u32(bomb - 4))))
    call(vf(h, 0x268), (msgid("MSG_REMOVEITEMFROMINVENTORY"), g.p.u32(bomb - 4)), h)
    g.advance(1)
    print("after remove: %s" % [name(g.p.u32(w + 0x70)) for w in inventory()])
    g.advance(1); print("alive:", g.alive())
finally:
    try: g.close()
    except Exception: pass
    for e in CR[:1]:
        if isinstance(e, dict) and "addr" in e: print("EXC %08x" % e["addr"])
