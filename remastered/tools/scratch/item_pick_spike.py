"""Scratch: pick items from the item menu by name (PageDown opens it, cursor onto the button, click), and find the
hero field that tells which item is in hand (diff of the hero object across picks)."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

VT_BUTTON, VT_WINDOWS = 0x0feb8be8, 0x0feb86e8

def objs(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    return [int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)]]

def button(g, name):
    for p in objs(g):
        try:
            if g.p.u32(p) != VT_BUTTON or not g.p.u32(p + 0x3c) & 0x100000: continue
            if g.p.cstr(g.p.u32(p + 0x34), 40) != name: continue
        except OSError: continue
        x, y = struct.unpack("<2f", g.p.read(p + 8, 8)); hx, hy = struct.unpack("<2f", g.p.read(p + 0x20, 8))
        q = p
        for _ in range(24):
            par = g.p.u32(q + 0x44)
            if g.p.u32(par) == VT_WINDOWS: return x + hx, y + hy, par
            x += struct.unpack("<f", g.p.read(par + 8, 4))[0]; y += struct.unpack("<f", g.p.read(par + 0xc, 4))[0]; q = par
    return None

def pick(g, name):
    g.press("pagedown"); g.step(3)
    b = button(g, name)
    if not b: print("no shown button", name); g.press("esc"); g.step(3); return False
    x, y, root = b
    k = 1.0  # headless window 640x480
    g.p.write(root + 0xd6, struct.pack("<d", x * k)); g.p.write(root + 0xde, struct.pack("<d", y * k)); g.step(2)
    u32 = headless.u32
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.advance(1.0)
    return True

g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5)
    hero = g.hero(); N = 0x3200
    snaps = {}
    for nm in ["CloseCombatPianoWire", "GunDeserteagle", "SubUzi", "CloseCombatPianoWire", "GunDeserteagle"]:
        print(nm, pick(g, nm))
        g.shot(os.path.join(TOOLS, "test-results", "pick_%s.png" % nm))
        snaps.setdefault(nm, []).append(np.frombuffer(g.p.read(hero, N), dtype="<u4").copy())
    a, b, c = snaps["CloseCombatPianoWire"], snaps["GunDeserteagle"], snaps["SubUzi"]
    for i in range(N // 4):
        if a[0][i] == a[1][i] and b[0][i] == b[1][i] and len({a[0][i], b[0][i], c[0][i]}) == 3:
            print("+%04x  wire %08x  deagle %08x  uzi %08x" % (4 * i, a[0][i], b[0][i], c[0][i]))
finally:
    g.close()
