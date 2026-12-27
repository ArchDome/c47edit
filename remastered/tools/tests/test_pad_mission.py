"""Automated headless test: the controller in a mission started the REAL way (menu -> briefing laptop -> Start), owner
2026-12-16: "left stick still doesn't let me move in game", "the pause button with the controller also doesn't work",
and the new camera buttons (c47menu pad_game.rs / camera.rs cam_pad).

Start: the pause menu POLLS Esc (GetAsyncKeyState): the pad's posted Esc (tagged or not) never opened it; it is now a
held press through load_lock.rs lk_press (reads down to the polls until the game pumped it). The left stick walks
here every way tried (command-line level, menu + laptop route, laptop left with the pad's A, keyboard pause opened
and closed first, the playtest 031 plugin set + inis incl. h1w): the owner's case is not reproduced headless; F12
snapshots now carry the pad's state ("pad" in the JSON, input.rs pad_diag).

C1_2 via the menus, c47menu only (default ini: FirstPerson on, classic centred camera), fake pad (c47menu_fake_pad*):
  1. left stick forward 1.2 s -> 47 walks > 100 cm
  2. View (Select) taps: zoom medium -> far -> first person -> close again (c47menu_cam[2] distance, [1] view)
  3. View held 0.6 s -> the unlocked camera on (c47menu_cam[0] = 1), no zoom step; held again -> off
  4. R3 taps: left shoulder -> right shoulder -> centred (c47menu_cam[9] = mode | right << 8: 0x000, 0x100, 0x101)
  5. Start -> the pause menu (a MousePointer shows; the frame changes)
`--old <asi>`: another c47menu.asi (e.g. main's: FAILs the camera + Start checks). `--pad-route`: leave the laptop with the
pad's A. `--pause-first`: open + close the keyboard pause menu first. `--with <dir>`: that folder's other plugins too
(`--h1w`: include h1w.asi).
"""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from test_menu_keys import pointer

RUN_ALONE = True      # menu route + wall-clock pad polling
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]    # pad_game.rs:114: the pad drives no gameplay
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
VIEW, START, RS = 0x20, 0x10, 0x80

def main():
    asi = ASI
    if "--old" in sys.argv: asi = sys.argv[sys.argv.index("--old") + 1]
    plugins = [asi]
    if "--with" in sys.argv:                          # more plugins first (e.g. a playtest's scripts folder: c47turn, c47gfx...)
        d = sys.argv[sys.argv.index("--with") + 1]
        plugins = [os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith(".asi") and n != "c47menu.asi" and (n != "h1w.asi" or "--h1w" in sys.argv)] + [asi]
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, unique_class=True, plugins=plugins)
    res = {}; info = {}
    try:
        if "--pad-route" in sys.argv:                 # the laptop left with the pad's A (Enter through the pages)
            g.menu_start_level("C1_2")
            for i in range(12):
                if g.plugin_call(asi, "c47menu_laptop_up") == 0: break
                g.plugin_call(asi, "c47menu_fake_pad", (0x1000, 0, 0)); time.sleep(0.25); g.step(3)
                g.plugin_call(asi, "c47menu_fake_pad", (0, 0, 0)); g.advance(1.5)
            print("pad route: A pressed %d x" % i); g.advance(8)
        else:
            g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)      # briefing laptop -> Start
        g.cmd("god 1"); g.cmd("invisible 1"); g.advance(3.0)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        cam = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_cam\0")))
        cs = lambda i: g.p.u32(cam + 4 * i)
        def opt(name):                                    # exports an old plugin may lack
            try: return g.plugin_call(asi, name)
            except KeyError: return -1
        def pad(buttons=0, ly=0):
            g.plugin_call(asi, "c47menu_fake_pad2", (0, 0, 0, 0))
            g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, ly & 0xffffffff))
        def run(secs, min_frames=0):
            end = time.time() + secs; n = 0
            while time.time() < end or n < min_frames: g.step(1); n += 1; time.sleep(0.02)
        def tap(b):
            # well under HoldMs (250 ms) of wall time: lockstep steps + remote calls made a 0.12 s / 3-frame tap last
            # past it (every View tap read as a hold)
            fp = lambda v: g.plugin_call(asi, "c47menu_fake_pad", (v, 0, 0))         # one remote call each way
            t = time.time(); fp(b); time.sleep(0.05); fp(0); held.append(round(time.time() - t, 3)); run(0.4, 10)
        held = []
        if "--pause-first" in sys.argv:               # the keyboard's pause menu once, closed again (its pointer is freed)
            g.press("esc"); g.advance(1.5); print("pause menu (keyboard Esc): pointer %s" % (pointer(g),))
            g.press("esc"); g.advance(1.5); print("closed: pointer %s" % (pointer(g),))
        # 1. walk
        p0 = np.array(g.hero_pos())
        pad(ly=32000); run(1.2, 36); pad(); run(0.4, 12)
        walked = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        print("left stick: walked %.0f cm" % walked)
        res["left stick walks"] = walked > 100
        # 2. View taps: (view, distance) after each
        seq = [(cs(1), cs(2))]
        ops = [opt("c47menu_padcam")]
        for _ in range(4): tap(VIEW); seq.append((cs(1), cs(2))); ops.append((opt("c47menu_padcam"), "%#x" % opt("c47menu_campad")))
        print("View taps (view, distance): %s; camera ops posted %s" % (seq, ops))
        v0 = seq[0][0]
        res["View cycles zoom then first person"] = (seq[0][1] == 0 and seq[1] == (v0, 1) and seq[2] == (v0, 2)
                                                     and seq[3][0] == 2 and seq[4] == (v0, 0))
        # 3. View held
        u0 = cs(0)
        pad(VIEW); run(0.6, 15); pad(); run(0.4, 10); u1 = cs(0); d1 = cs(2)
        pad(VIEW); run(0.6, 15); pad(); run(0.4, 10); u2 = cs(0)
        print("View held: unlocked %d -> %d -> %d (distance after the first hold %d)" % (u0, u1, u2, d1))
        res["View hold toggles the unlocked camera"] = u0 == 0 and u1 == 1 and u2 == 0 and d1 == 0
        # 4. R3 sides
        sides = [cs(9)]
        for _ in range(3): tap(RS); sides.append(cs(9))
        print("R3 taps (mode | right << 8): %s; tap lengths %s s" % (["%#x" % s for s in sides], held))
        res["R3 cycles left, right, centre"] = sides[1:] == [0x000, 0x100, 0x101]
        info["camera ops posted"] = opt("c47menu_padcam")
        # 5. Start = pause
        a = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "pad_mission_game.png")).convert("L"), dtype=int)
        before = pointer(g)
        pad(START); run(0.15, 4); pad(); run(1.5, 40)
        after = pointer(g)
        b = np.asarray(g.shot(os.path.join(TOOLS, "test-results", "pad_mission_pause.png")).convert("L"), dtype=int)
        diff = float(np.abs(a - b).mean())
        print("Start: pointer before %s, after %s; frame diff %.1f" % (before, after, diff))
        res["Start opens the pause menu"] = before is None and after is not None and diff > 4
        g.plugin_call(asi, "c47menu_fake_pad", (0xffffffff, 0, 0))
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res, info)
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
