"""Scratch: log what the animation controller call (HitmanDlc 0xfde9c8b, [esi+0x2eb9]->vfunc+0x30) writes into the
base position local [ebp-0x10..-8] vs 47's position (+0x8e8) every logic step, while he turns on the spot."""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from try_turn_anchor import SITE, BACK, ORIG

def install_log(g):
    dlc = g.p.modules()["hitmandlc.dlc"]; site = SITE - 0xfcc0000 + dlc; back = BACK - 0xfcc0000 + dlc
    assert g.p.read(site, len(ORIG)) == ORIG
    data = g.remote.alloc(bytes(32)); stub = g.remote.cur
    A = lambda off: struct.pack("<I", data + off)
    code = bytearray(b"\xff\x50\x30\xdd\xd8")
    for src, off in ((b"\x8b\x45\xf0", 0), (b"\x8b\x45\xf4", 4), (b"\x8b\x45\xf8", 8),
                     (b"\x8b\x86\xe8\x08\x00\x00", 12), (b"\x8b\x86\xec\x08\x00\x00", 16), (b"\x8b\x86\xf0\x08\x00\x00", 20)):
        code += src + b"\xa3" + A(off)
    code += b"\xff\x05" + A(24)
    code += b"\xd9\x86\xde\x2e\x00\x00"
    code += b"\xe9" + struct.pack("<i", back - (stub + len(code) + 5))
    assert g.remote.alloc(bytes(code)) == stub
    g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 6)
    return data

def main():
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=120)
    try:
        g.advance(2); data = install_log(g)
        def rd(): v = struct.unpack("<6fI", g.p.read(data, 28)); return v
        g.step(2); print("idle   ", ["%.1f" % x for x in rd()[:6]], rd()[6])
        g.key_down("turnleft")
        for k in range(30):
            g.step(1); v = rd()
            print("turn %2d base %8.2f %8.2f %8.2f | pos %8.2f %8.2f %8.2f | base-pos %6.2f %6.2f  n=%d" % (
                k, v[0], v[1], v[2], v[3], v[4], v[5], v[0] - v[3], v[2] - v[5], v[6]))
        g.key_up("turnleft")
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    main()
