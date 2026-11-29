"""Scratch: first person by camera distance. MouseConCam update sets its target distance [esi+0x55] = 150.0
(0xfce714f) or 100.0 (0xfce7158); patch both immediates to DIST and look. Screenshots before/after a turn + walk.
python scratch/try_fps.py [DIST] [--level C1_2]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

dist = float(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else 0.0
level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
OUT = os.path.join(TOOLS, "test-results", "fps"); os.makedirs(OUT, exist_ok=True)
PREF = 0x0fcc0000
imm = struct.pack("<f", dist)
patches = [("hitmandlc.dlc", 0xfce7152 - PREF, imm), ("hitmandlc.dlc", 0xfce715b - PREF, imm)]
g = headless.Game("C1_HongKong/%s.zip" % level, lock=True, cmds=["god 1", "giveall"], patches=patches, text=True)
try:
    g.advance(3)
    tag = "d%g" % dist
    g.shot(os.path.join(OUT, tag + "_1_start.png"))
    g.turn(300); g.step(20); g.shot(os.path.join(OUT, tag + "_2_turned.png"))
    g.hold("forward", 1.5); g.shot(os.path.join(OUT, tag + "_3_walked.png"))
    g.turn(0, 150); g.step(20); g.shot(os.path.join(OUT, tag + "_4_pitch.png"))
    from headless import u32, wintypes, ctypes
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); centre = ((r.bottom // 2) << 16) | (r.right // 2)
    g.capture_text()
    for n in range(int(sys.argv[sys.argv.index("--pages") + 1]) if "--pages" in sys.argv else 2):
        g.press("pagedown"); g.step(3)
    g.step(10); g.shot(os.path.join(OUT, tag + "_5_menu.png"))
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
    g.advance(1.5); g.shot(os.path.join(OUT, tag + "_6_equipped.png"))
    print("hud:", [k for _, k, _ in g.take_text()][-12:])
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(2); g.shot(os.path.join(OUT, tag + "_7_fire.png"))
    u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(0.5)
    print("47 at", [round(v) for v in g.hero_pos()])
finally:
    g.close()
