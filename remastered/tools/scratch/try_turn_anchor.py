"""Scratch: does pinning 47's horizontal "base position" (root motion from his animation controller) remove the
turn-in-place wobble, and does he still walk?
Code cave at HitmanDlc 0xfde9c8b (after [esi+0x2eb9]->vfunc+0x30 filled the base position at [ebp-0x10] (x)
and [ebp-8] (z)): if the flag is set, overwrite x/z with 47's current position (+0x8e8 / +0x8f0).
Measures (lockstep C1_4): position loop while the turn key is held 48 frames, distance walked in 30 frames forward,
with the flag off and on."""
import os, sys, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

SITE = 0xfde9c8b; BACK = 0xfde9c96; ORIG = bytes.fromhex("ff5030ddd8d986de2e0000")

def install(g):
    dlc = g.p.modules()["hitmandlc.dlc"]; site = SITE - 0xfcc0000 + dlc; back = BACK - 0xfcc0000 + dlc
    assert g.p.read(site, len(ORIG)) == ORIG, "unexpected bytes at the patch site"
    flag = g.remote.alloc(bytes(4))
    stub = g.remote.cur
    code = bytearray()
    code += b"\xff\x50\x30"                                   # call [eax+0x30]   (original)
    code += b"\xdd\xd8"                                       # fstp st(0)        (original)
    code += b"\x80\x3d" + struct.pack("<I", flag) + b"\x00"   # cmp byte [flag], 0
    code += b"\x74\x18"                                       # je +24 (skip the copy)
    code += b"\x8b\x86\xe8\x08\x00\x00"                       # mov eax, [esi+0x8e8]   47's x
    code += b"\x89\x45\xf0"                                   # mov [ebp-0x10], eax
    code += b"\x8b\x86\xf0\x08\x00\x00"                       # mov eax, [esi+0x8f0]   47's z
    code += b"\x89\x45\xf8"                                   # mov [ebp-8], eax
    code += b"\x90" * 6                                       # (pad so the je lands right)
    code += b"\xd9\x86\xde\x2e\x00\x00"                       # fld dword [esi+0x2ede] (original)
    jmp_at = stub + len(code)
    code += b"\xe9" + struct.pack("<i", back - (jmp_at + 5))
    # fix the je distance: from after je to the fld
    je_end = 2 + 3 + 7 + 2
    fld_off = len(code) - 5 - 6
    code[je_end - 1] = fld_off - je_end
    a = g.remote.alloc(bytes(code)); assert a == stub
    g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90" * 6)
    return flag

def measure(g, label):
    p0 = g.hero_pos(); pts = []
    g.key_down("turnleft")
    for _ in range(48): g.step(1); pts.append(g.hero_pos())
    g.key_up("turnleft"); g.step(10)
    loop = max(math.dist((p[0], p[2]), (p0[0], p0[2])) for p in pts)
    s0 = g.hero_pos(); g.key_down("forward"); g.step(30); g.key_up("forward"); g.step(10); s1 = g.hero_pos()
    walk = math.dist((s0[0], s0[2]), (s1[0], s1[2]))
    print("%-10s turn-in-place drift max %.2f cm, walked %.1f cm in 30 frames" % (label, loop, walk))

def one(pinned):
    path, rel = headless.private_level("C1_HongKong")
    import shutil; shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=120)
    try:
        g.advance(2)
        flag = install(g)
        if pinned: g.p.write(flag, bytes([1]))
        measure(g, "pinned" if pinned else "stock")
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

def main():
    one(False); one(True)

if __name__ == "__main__":
    main()
