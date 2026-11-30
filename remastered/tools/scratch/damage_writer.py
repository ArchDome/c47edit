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
    site = dlc + (0x0fddf800 - 0x0fcc0000)                            # call [edx+0x4e0] (damage for a distance)
    calls = []
    def run(): calls.extend(watch.trace_calls(g.pid, site, nargs=1, secs=6.0, regs=True))
    t = threading.Thread(target=run); t.start(); time.sleep(0.4)
    u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    for _ in range(40): g.advance(0.1); time.sleep(0.1)
    t.join()
    print("health now", struct.unpack("<i", g.p.read(h + 0x3024, 4))[0])
    R = lambda v: "%08x" % (v - dlc + 0x0fcc0000)
    for c in calls[:4]:
        r = c[-1]; ebx = r["ebx"]; vt = g.p.u32(ebx); fn = g.p.u32(vt + 0x4e0)
        print("hit: weapon obj %08x vtable %s -> damage fn %s, name %r, distance arg %r" % (ebx, R(vt), R(fn),
              g.p.cstr(g.p.u32(ebx + 0x34), 40), __import__("struct").unpack("<f", __import__("struct").pack("<I", c[1][0]))[0]))
finally:
    g.close()
