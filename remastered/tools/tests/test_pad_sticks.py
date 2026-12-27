"""Automated headless test: the controller's sticks (c47menu pad_game.rs; owner, playtest 032: "the dead zones for the
controller sticks are really not working. The left stick still doesn't let me move 47, and with the right stick there
seems to be some serious sensitivity with the camera y-axis").

Causes found (2026-12-17):
  - left stick: the pad posts the movement keys with the scan codes of the install's Hitman.cfg, and read the FIRST
    <Mapping> of each action. The install's cfg maps every action twice (numpad first, WASD last) and the engine uses
    only the LAST: the pad pressed numpad 5 / 2 / 1 / 3, which do nothing. Earlier tests loaded the plugin from outside
    the install (no Hitman.cfg found -> WASD defaults), so they walked. THIS test loads it one folder below the install
    (<install>\\padtest\\c47menu.asi -> <install>\\Hitman.cfg), like the player's scripts folder.
  - RunAt=0 ("never") ran on every stick push (`> 0`).
  - right stick: per-axis dead zone with (sign * a) * a for both axes once either passed it (an axis at rest gave a
    negative a, squared positive: turning also pitched ~42 deg/s), counts per worker tick, and pitch 2.5x the turn
    (0.08 vs 0.032 deg per count).
Checks:
  1. static (exports c47menu_pad_dirs / c47menu_pad_look): radial dead zones, 8-way dirs, no run at RunAt 0, look rates
     LookTurnDps 160 / LookPitchDps 125 at full push, no cross-axis drift, nothing inside the zone.
  2. C1_2: left stick full forward 1.2 s -> 47 WALKS (100..330 cm); a small push inside the dead zone -> stays put;
     right stick full right 1 s -> turns at a sane rate; right stick resting inside its dead zone -> no turn.
`--old <asi>`: another c47menu.asi (e.g. main's: walks 0 cm, FAILs).
"""
import os, sys, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np

RUN_ALONE = "timing"   # the plugin polls the pad in wall-clock time
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]    # pad_game.rs:114: no walk / turn
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
DIR = os.path.join(headless.GAME, "padtest")      # one below the install: the plugin finds <install>\Hitman.cfg
ASI = os.path.join(DIR, "c47menu.asi")
INI = "[Controller]\nEnabled=1\nGameplay=1\nRumble=0\nDeadZone=8000\nRunAt=0\nLookSpeed=50\n"

def s16(v): v &= 0xffff; return v - 0x10000 if v & 0x8000 else v

def main():
    src = sys.argv[sys.argv.index("--old") + 1] if "--old" in sys.argv else SRC_ASI
    os.makedirs(DIR, exist_ok=True); shutil.copy2(src, ASI)
    with open(os.path.join(DIR, "c47menu.ini"), "w") as f: f.write(INI)
    res = {}; g = None
    try:
        g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
        def call(name, *a):
            try: return g.plugin_call(ASI, name, tuple(x & 0xffffffff for x in a))
            except KeyError: return None
        # 1. static
        dirs = {k: call("c47menu_pad_dirs", *k) for k in [(0, 32000), (0, -32000), (32000, 0), (3000, 3000), (6000, 6000), (32000, 32000), (0, 0)]}
        look = {}
        for k in [(0, 0), (32767, 0), (0, 32767), (-32767, 0), (0, -32767), (32767, 1500), (5000, 5000), (16000, 0)]:
            v = call("c47menu_pad_look", *k); look[k] = None if v is None else (s16(v), s16(v >> 16))
        print("left stick dirs (1 fwd 2 back 4 left 8 right 0x10 run):", {k: v for k, v in dirs.items()})
        print("right stick look (turn, pitch) deg/s:", look)
        res["dirs: forward, back, right, no run at RunAt 0"] = dirs[(0, 32000)] == 1 and dirs[(0, -32000)] == 2 and dirs[(32000, 0)] == 8
        res["dirs: radial dead zone (3000,3000 none; 6000,6000 diagonal)"] = dirs[(3000, 3000)] == 0 and dirs[(6000, 6000)] == 9 and dirs[(32000, 32000)] == 9 and dirs[(0, 0)] == 0
        res["look: full right 160 deg/s, no pitch"] = look[(32767, 0)] is not None and abs(look[(32767, 0)][0] - 160) <= 2 and look[(32767, 0)][1] == 0
        res["look: full up 125 deg/s pitch, no turn"] = look[(0, 32767)] is not None and abs(look[(0, 32767)][1] - 125) <= 2 and look[(0, 32767)][0] == 0
        res["look: symmetric"] = look[(-32767, 0)] == (-look[(32767, 0)][0], 0) and look[(0, -32767)] == (0, -look[(0, 32767)][1]) if look[(32767, 0)] else False
        res["look: near-horizontal push barely pitches (< 10 deg/s)"] = look[(32767, 1500)] is not None and abs(look[(32767, 1500)][1]) < 10
        res["look: nothing inside the dead zone, half push slower (squared)"] = look[(0, 0)] == (0, 0) and look[(5000, 5000)] == (0, 0) and 0 < look[(16000, 0)][0] < 60 if look[(16000, 0)] else False
        # 2. in a mission
        def pad(buttons=0, lx=0, ly=0, rx=0, ry=0):
            g.plugin_call(ASI, "c47menu_fake_pad2", (rx & 0xffffffff, ry & 0xffffffff, 0, 0))
            g.plugin_call(ASI, "c47menu_fake_pad", (buttons, lx & 0xffffffff, ly & 0xffffffff))
        def run(secs, min_frames=0):
            end = time.time() + secs; n = 0
            while time.time() < end or n < min_frames: g.step(1); n += 1; time.sleep(0.02)
        g.advance(2); g.press("esc"); g.advance(1)
        pos = lambda: np.array(g.hero_pos())
        p0 = pos(); pad(lx=2500, ly=4000, rx=3000, ry=-4000); run(1.2, 36); pad(); run(0.3, 9)   # inside both zones (radius 4717 / 5000)
        rest = float(np.linalg.norm((pos() - p0)[[0, 2]]))
        y0 = g.hero_yaw(); p0 = pos()
        pad(ly=32767); run(1.2, 36); pad(); run(0.4, 12)
        walked = float(np.linalg.norm((pos() - p0)[[0, 2]]))
        yaw_rest = abs((g.hero_yaw() - y0 + 180) % 360 - 180)
        y0 = g.hero_yaw(); t = time.time()
        pad(rx=32767); run(1.0, 30); dt = time.time() - t; pad(); run(0.3, 9)
        turned = abs((g.hero_yaw() - y0 + 180) % 360 - 180)
        g.plugin_call(ASI, "c47menu_fake_pad", (0xffffffff, 0, 0))
        print("inside the dead zones 1.2 s: moved %.0f cm; left stick forward 1.2 s: walked %.0f cm (turned %.1f deg meanwhile); "
              "right stick full right %.2f s: turned %.0f deg (%.0f deg/s)" % (rest, walked, yaw_rest, dt, turned, turned / dt))
        res["inside the dead zones: no move"] = rest < 10
        res["left stick walks (not runs)"] = 100 < walked < 330
        res["walking straight (no stray turn)"] = yaw_rest < 5
        res["right stick turns at a sane rate (60..260 deg/s)"] = 60 < turned / dt < 260
        res["alive"] = g.alive()
    finally:
        if g: g.close()
        shutil.rmtree(DIR, ignore_errors=True)
    for k, v in res.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
