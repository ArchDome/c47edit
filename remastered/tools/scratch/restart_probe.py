"""Scratch: save-system spike - restart the current mission from outside, the way StatePreScene starts a level
(HitmanDlc 0xfd3b7f7: [sysi+0x59]->vfunc 0x88(name, 0, 0); it calls vfunc 0x90 first). Real route: menu -> level
list -> C1_2 -> laptop -> start, walk a bit, then on the game thread: MODE pop = vfunc 0x90 then push the level;
MODE push = push only. Records the scene log, 47's position and game time.  python scratch/restart_probe.py [pop|push]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
from PIL import Image
MODE = sys.argv[1] if len(sys.argv) > 1 else "pop"
LEVEL = b"C1_HongKong\\C1_2\x00"
shots = []
g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
sc = lambda: [l.split(")", 1)[-1].strip()[-80:] for l in g.take_log() if "Scene" in l or "scene" in l]
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); g.press("esc"); g.advance(10); print("mission:", sc())
    g.hold("w", 2.0) if hasattr(g, "hold") else None
    g.advance(1); p0 = g.hero_pos(); t0 = g.time(); shots.append(g.shot())
    print("before: 47 at", [round(v) for v in p0], "game time %.1f" % t0)
    gsi = g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"]
    name = g.remote.alloc(LEVEL)
    P = lambda v: struct.pack("<I", v)
    code = b"\x60"                                                    # pushad
    if MODE == "pop":
        code += b"\xA1" + P(gsi) + b"\x8b\x00" + b"\x8b\x48\x59"       # mov eax,[gsi]; mov eax,[eax]; mov ecx,[eax+0x59]
        code += b"\x8b\x01" + b"\xff\x90" + P(0x90)                    # mov eax,[ecx]; call [eax+0x90]
    code += b"\xA1" + P(gsi) + b"\x8b\x00" + b"\x8b\x48\x59"           # ecx = scene manager
    code += b"\x6a\x00\x6a\x00\x68" + P(name)                          # push 0; push 0; push name
    code += b"\x8b\x01" + b"\xff\x90" + P(0x88)                        # call [eax+0x88]
    code += b"\x61\xc2\x04\x00"                                        # popad; ret 4
    fn = g.remote.alloc(code)
    g.game_thread_call(fn, 0)
    for i in range(4):
        g.advance(3); shots.append(g.shot())
        try: print("t+%d: scenes %s, 47 %s, game time %.1f" % (3 * (i + 1), sc(), [round(v) for v in g.hero_pos()], g.time()))
        except Exception as e: print("t+%d: scenes %s (%s)" % (3 * (i + 1), sc(), e))
    print("alive", g.alive())
finally:
    g.close()
s = Image.new("RGB", (320 * len(shots), 240))
for i, im in enumerate(shots): s.paste(im.resize((320, 240)), (320 * i, 0))
s.save(os.path.join(TOOLS, "test-results", "restart_probe_%s.png" % MODE))
