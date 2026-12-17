"""Probe (saves-solid, stripped bodies): what MSG_ChangeNude does to a dead body. C1_2 direct, god. The nearest NPC
dies (Die 0xfe009c0), its dress (vfunc 0x508) read, then MSG_ChangeNude sent to it (TLO vfunc 0x268(id, 0, 0): the
handler at HitmanDlc ~0fdf34d0 sets the body's dress to the nude one, toggles its TakeClothes action entry and +0xc2 = 0).
Prints the dress before / after and the fields that changed; screenshots to J:/GameDev/C47-wt/solid/nude_*.png."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
OUT = "J:/GameDev/C47-wt/solid"
DLC0 = 0x0fcc0000
def dress(g, t):
    r = g.remote.call(g.p.u32(g.p.u32(t) + 0x508), (), this=t)
    return g.p.cstr(r, 80) if r else None
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"])
try:
    dlc = g.p.modules()["hitmandlc.dlc"]
    print("DAT_0feeda54 =", repr(g.p.cstr(dlc + 0x0feeda54 - DLC0, 60)))
    g.advance(1.5)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    print("victim", g.p.cstr(g.p.u32(npc + 0x34), 60), "dress", dress(g, npc), "+0xc2", hex(g.p.u32(npc + 0xc2)))
    g.remote.call(dlc + (0xfe009c0 - DLC0), (), this=npc); g.advance(3.0)
    print("dead +0x76e", g.p.read(npc + 0x76e, 1)[0], "dress", dress(g, npc))
    si = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"]); mgr = g.p.u32(si + 0x59)
    nm = g.remote.alloc(b"MSG_ChangeNude\0")
    mid = g.remote.call(g.p.u32(g.p.u32(mgr) + 0xf8), (nm, dlc + 0x0fee543c - DLC0, 0), this=mgr)
    print("MSG_ChangeNude id %#x, body's own +0x85d %#x" % (mid, g.p.u32(npc + 0x85d)))
    s0 = g.p.read(npc, 0x3400)
    g.remote.call(g.p.u32(g.p.u32(npc) + 0x268), (mid, 0, 0), this=npc); g.advance(1.0)
    s1 = g.p.read(npc, 0x3400)
    print("after: dress", dress(g, npc), "+0xc2", hex(g.p.u32(npc + 0xc2)))
    print("changed:", [(hex(i), s0[i:i+4].hex(), s1[i:i+4].hex()) for i in range(0, 0x3400, 4) if s0[i:i+4] != s1[i:i+4]][:30])
    print("alive", g.alive())
finally:
    g.close()
