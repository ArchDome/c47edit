"""Scratch: save-system spike - which code writes 47's health (+0x3024) when a guard's bullet hits him? (= the damage
path a plugin could use to end the mission the game's own way). C1_2 DefaultScene boot, 47 put 2.5 m in front of the
door guard with a drawn gun, one shot; write watch with the stack's HitmanDlc return addresses."""
import os, sys, struct, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, watch, c47spk as S
from place_near_post import posts
import numpy as np
lv = S.Level(os.path.join(C47, "build", "release", "C1_HongKong", "C1_2.zip"))
post = [p for n, sc, p in posts(lv, testcopy.world_positions(lv)) if n == "RedDragonMember#door0"][0]
target = post + np.array([0.0, 20.0, -250.0])
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["giveall"])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *target) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.advance(1.0)
    for _ in range(3): g.press("pagedown"); g.step(3)
    dlc = g.p.modules()["hitmandlc.dlc"]
    res = {}
    def run(): res.update(watch.watch(g.pid, h + 0x3024, size=4, kind="w", secs=6.0, stack=24))
    t = threading.Thread(target=run); t.start(); time.sleep(0.4)
    u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    for _ in range(40): g.advance(0.1); time.sleep(0.1)
    t.join()
    print("health now", struct.unpack("<i", g.p.read(h + 0x3024, 4))[0])
    R = lambda v: "%08x" % (v - dlc + 0x0fcc0000)
    for (eip, st), n in res.items():
        print("writer %s x%d  stack: %s" % (R(eip) if dlc <= eip < dlc + 0x300000 else hex(eip), n,
              " ".join(R(v) for v in st if dlc <= v < dlc + 0x300000)))
finally:
    g.close()
