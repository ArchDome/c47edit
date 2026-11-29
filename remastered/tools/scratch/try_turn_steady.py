"""Scratch: steady turn-in-place. 47's position = pivot + rotated centre of his two feet's box (HitmanDlc 0xfde3120,
"SetBox"); stepping feet while he turns on the spot make him (and the follow camera) sway ~4 cm.
Code cave at 0xfde358f (just before position = pivot + offset): for the PLAYER only (vtable 0xfec9eb4), while his
velocity x/z (+0x2eda / +0x2ee2) is exactly zero, freeze the world-space offset x/z at its value when he stopped;
moving -> engine value again.
Measures (lockstep C1_4, a fresh game per mode): drift while the turn key is held 48 frames, walk distance in 30
frames, drift while standing still 30 frames."""
import os, sys, struct, math, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

SITE = 0xfde358f; BACK = 0xfde3598; ORIG = bytes.fromhex("8d55dc8d86e8080000")
HERO_VT = 0xfec9eb4

class Asm:
    def __init__(self, base): self.base = base; self.b = bytearray(); self.labels = {}; self.fix = []
    def raw(self, h): self.b += bytes.fromhex(h) if isinstance(h, str) else h
    def abs32(self, v): self.b += struct.pack("<I", v)
    def label(self, n): self.labels[n] = len(self.b)
    def jcc(self, op, n): self.raw(op); self.fix.append((len(self.b), n)); self.b += bytes(4)     # rel32 to label
    def jmp_abs(self, target): self.raw("e9"); self.b += struct.pack("<i", target - (self.base + len(self.b) + 4))
    def done(self):
        for at, n in self.fix: struct.pack_into("<i", self.b, at, self.labels[n] - (at + 4))
        return bytes(self.b)

def install(g):
    dlc = g.p.modules()["hitmandlc.dlc"]; site = SITE - 0xfcc0000 + dlc; back = BACK - 0xfcc0000 + dlc
    assert g.p.read(site, len(ORIG)) == ORIG, "unexpected bytes at the patch site"
    data = g.remote.alloc(bytes(16)); EN, FROZEN, FX, FZ = data, data + 4, data + 8, data + 12
    stub = g.remote.cur; a = Asm(stub)
    a.raw("803d"); a.abs32(EN); a.raw("00"); a.jcc("0f84", "orig")            # cmp byte [EN],0 ; je orig
    a.raw("8b06"); a.raw("3d"); a.abs32(HERO_VT - 0xfcc0000 + dlc); a.jcc("0f85", "orig")   # player only
    a.raw("8b86da2e0000"); a.raw("8b96e22e0000"); a.raw("09d0"); a.raw("01c0")  # (vx | vz) << 1
    a.jcc("0f85", "moving")
    a.raw("803d"); a.abs32(FROZEN); a.raw("00"); a.jcc("0f85", "apply")
    a.raw("8b45dc"); a.raw("a3"); a.abs32(FX); a.raw("8b45e4"); a.raw("a3"); a.abs32(FZ)   # remember offset x/z
    a.raw("c605"); a.abs32(FROZEN); a.raw("01")
    a.label("apply")
    a.raw("a1"); a.abs32(FX); a.raw("8945dc"); a.raw("a1"); a.abs32(FZ); a.raw("8945e4")
    a.jcc("e9", "orig")
    a.label("moving")
    a.raw("c605"); a.abs32(FROZEN); a.raw("00")
    a.label("orig")
    a.raw(ORIG)
    a.jmp_abs(back)
    code = a.done()
    assert g.remote.alloc(code) == stub
    g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 4)
    return EN

def measure(g, label):
    p0 = g.hero_pos(); pts = []
    for _ in range(30): g.step(1); pts.append(g.hero_pos())
    idle = max(math.dist((p[0], p[2]), (p0[0], p0[2])) for p in pts)
    p0 = g.hero_pos(); pts = []
    g.key_down("turnleft")
    for _ in range(48): g.step(1); pts.append(g.hero_pos())
    g.key_up("turnleft"); g.step(10)
    turn = max(math.dist((p[0], p[2]), (p0[0], p0[2])) for p in pts)
    steps = [math.dist((a[0], a[2]), (b[0], b[2])) for a, b in zip(pts, pts[1:])]
    s0 = g.hero_pos(); g.key_down("forward"); wp = [s0]
    for _ in range(30): g.step(1); wp.append(g.hero_pos())
    g.key_up("forward"); g.step(10); s1 = g.hero_pos()
    print("        walk-start steps (cm/frame):", " ".join("%.1f" % math.dist((a[0], a[2]), (b[0], b[2])) for a, b in zip(wp, wp[1:])))
    walk = math.dist((s0[0], s0[2]), (s1[0], s1[2]))
    print("%-7s idle drift %.2f cm | turn-in-place drift max %.2f cm, max step %.2f cm/frame | walked %.1f cm" % (
        label, idle, turn, max(steps), walk))
    return turn, walk

def one(steady):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=120)
    try:
        g.advance(2)
        en = install(g)
        if steady: g.p.write(en, bytes([1]))
        r = measure(g, "steady" if steady else "stock")
        print("        alive:", g.alive())
        return r
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    one(False); one(True)
