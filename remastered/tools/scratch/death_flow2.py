"""Scratch: save-system spike - what does the game offer after 47 dies? Real route (menu -> level list -> C1_2 ->
laptop -> start), then 47 is put 2.5 m in front of the door guard (RedDragonMember#door0's post) with health 1 and a
drawn gun; one shot makes the guard fire back. Records scenes and screenshots for 20 s, then lists the shown
buttons (the after-death screen's restart?)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy, c47spk as S
from place_near_post import posts
from test_quick_items import ASI
import numpy as np
from PIL import Image
lv = S.Level(os.path.join(C47, "build", "release", "C1_HongKong", "C1_2.zip"))
post = [p for n, sc, p in posts(lv, testcopy.world_positions(lv)) if n == "RedDragonMember#door0"][0]
target = post + np.array([0.0, 20.0, -250.0])
shots = []
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
sc = lambda: [l.split(")", 1)[-1].strip()[-80:] for l in g.take_log() if "Scene" in l or "Death" in l or "death" in l]
def buttons():
    vt = g.p.modules()["hitmandlc.dlc"] + (0x0feb8be8 - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); out = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000: out.append(g.p.cstr(g.p.u32(p + 0x34), 40))
        except OSError: pass
    return out
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); g.press("esc"); g.advance(10); print("mission:", sc()[-2:])
    g.cmd("giveall"); g.advance(1)
    h = g.hero()
    m = g.p.read(h + 0x8c4, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *target) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h); g.advance(1.0)
    print("47 at", [round(v) for v in g.hero_pos()], "post", [round(v) for v in post])
    u = headless.u32
    if "--kill" in sys.argv:          # the hit handler's death call (HitmanDlc 0xfddf965): health 0, this->vfunc 0x920(1)
        P = lambda v: struct.pack("<I", v)
        code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
        g.game_thread_call(g.remote.alloc(code), 0)
    else:
        g.p.write(h + 0x3024, struct.pack("<i", 1)); g.p.write(h + 0x3028, struct.pack("<i", 0))
        for _ in range(3): g.press("pagedown"); g.step(3)
        u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    shots.append(g.shot())
    for i in range(8):
        g.advance(2.5)
        if not g.alive(): print("process ended"); break
        shots.append(g.shot())
        try: hp = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        except Exception: hp = None
        print("t+%.1f health %s scenes %s" % (2.5 * (i + 1), hp, sc()))
    if g.alive(): print("shown buttons:", buttons())
    for k in ("enter", "esc", "enter", "w8"):
        if not g.alive(): break
        if k == "click": u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        elif k.startswith("w"): g.advance(float(k[1:]))
        else: g.press(k)
        g.advance(4)
        if not g.alive(): print(k, "-> process ended"); break
        shots.append(g.shot()); print(k, "-> scenes", sc(), "buttons", buttons()[:12])
finally:
    g.close()
W = 320
s = Image.new("RGB", (W * 5, 240 * ((len(shots) + 4) // 5)))
for i, im in enumerate(shots): s.paste(im.resize((W, 240)), (W * (i % 5), 240 * (i // 5)))
s.save(os.path.join(TOOLS, "test-results", "death_flow2.png"))
