"""Test: lean stage 1 (feature lean, plugins/c47menu/src/lean.rs, tasks/notes/re-lean.md).

C1_2, first person (F1), c47menu with Lean=1 (a private copy of the TEST install's c47menu.ini and Hitman.cfg, so the
lean keys are the player's own). The action Lean_Left (export c47menu_lean(-1)) holds LeanOutLeft: the game must set
47's lean bit (hero +0x3034 0x800000), and the first-person eye (export c47menu_fpview: view 3x3, position) must move
more than 15 cm to the view's left relative to 47 and roll (up row tipped towards the left). Letting go (c47menu_lean(0))
brings the eye back within 3 cm; Lean_Right does the same to the right. Then the double tap (step out of cover), and
stage 2 (the Hitman 2 rule): with LeanWallDist set to 30 m (export c47menu_lean_wall) the lean is refused.
If 47's start spot in C1_2 has a wall within 75 cm to a side, that side's open-space case fails by design: move him.
`--stock`: Lean=0 (expected to FAIL: no eye movement in first person).   exit 0 = pass
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MUTATE = [("ini", "c47menu", "Menu", "Lean", "0"), ("ini", "c47menu", "Menu", "LeanWallCheck", "0")]   # tests/mutate.py: lean.rs:49 / :55 (batch 6 notes)

def plugin_dir(lean):
    root = os.path.join(TOOLS, "test-results", "lean"); d = os.path.join(root, "scripts"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    shutil.copy2(os.path.join(headless.GAME, "Hitman.cfg"), root)      # lean.rs reads <ini>\..\..\Hitman.cfg
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().splitlines()
    out = [l for l in src if not l.strip().lower().startswith("lean=")]
    i = next(k for k, l in enumerate(out) if l.strip() == "[Menu]")
    out.insert(i + 1, "Lean=%d" % lean)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="\r\n").write("\n".join(out) + "\n")
    return os.path.join(d, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    asi = plugin_dir(0 if stock else 1)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    ok = False
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        g.press("f1"); g.advance(2)                                       # first person
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        fn = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_lean\0")))
        lean = lambda d: g.remote.call(fn, (d & 0xffffffff,))
        def view():
            v = struct.unpack("<12f", g.p.read(base + b.exports["c47menu_fpview"], 48))
            h = g.hero(); hp = struct.unpack("<3f", g.p.read(h + 0x8e8, 12))
            rel = [v[9 + i] - hp[i] for i in range(3)]
            return rel, v[3:6], v[6:9], g.p.u32(h + 0x3034)
        r0, up0, rt0, _ = view()
        print("upright: eye-47 %s up %s right %s" % (["%.1f" % x for x in r0], ["%.2f" % x for x in up0], ["%.2f" % x for x in rt0]))
        res = []
        for d, name, bit in ((-1, "left", 0x800000), (1, "right", 0x1000000)):
            st = lean(d); g.advance(1.0)
            r, up, rt, hs = view()
            side = sum((r[i] - r0[i]) * rt0[i] for i in range(3))             # cm along the upright right row
            tip = sum(up[i] * rt0[i] for i in range(3))                        # up row towards the right (+) / left (-)
            st2 = lean(99)
            lean(0); g.advance(1.0)
            rb, _, _, hs2 = view()
            back = sum((rb[i] - r0[i]) ** 2 for i in range(3)) ** 0.5
            good = (hs & bit) != 0 and side * d > 15 and tip * d > 0.05 and back < 3 and (hs2 & bit) == 0
            print("  lean %-5s: action posted %s, hero lean bit %s, eye %.1f cm along right, up tip %.3f, back to %.1f cm after release, cur %d -> %s"
                  % (name, (st >> 8) & 0xfff, bool(hs & bit), side, tip, back, ((st2 >> 20) & 0xfff) - 100, "ok" if good else "FAIL"))
            res.append(good)
        # double tap = step out of cover (EngineData makes LeanOutLeftShoot a DoubleTap copy of LeanOutLeft's keys):
        # tap, 0.1 s, hold -> hero +0x3034 0x4800000 (0x2800000 in the notes' reading), the eye ~LeanStepSide cm to the left
        lean(-1); g.advance(0.1); lean(0); g.advance(0.1); lean(-1); g.advance(1.0)
        r, _, _, hs = view(); side = sum((r[i] - r0[i]) * rt0[i] for i in range(3))
        lean(0); g.advance(1.0)
        step = (hs & 0x800000) != 0 and (hs & 0x6000000) != 0 and side < -40     # in game: 0x4800000 (lean + LeanOutLeftShoot)
        print("  double tap left: hero state %#x, eye %.1f cm along right -> %s" % (hs, side, "ok" if step else "FAIL"))
        res.append(step)
        # stage 2, the Hitman 2 rule (lean.rs lean_gate): a wall within LeanWallDist on that side refuses the lean.
        # 30 m to the side surely hits the level -> no lean bit; back to 75 cm -> the lean works again (as above)
        fw = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_lean_wall\0")))
        wall = lambda cm: g.remote.call(fw, (cm,))
        w0 = wall(3000)
        lean(-1); g.advance(1.0); _, _, _, hs = view(); lean(0); g.advance(0.5)
        w1 = wall(75)
        refused = (hs & 0x800000) == 0 and (w1 & 0xffff) > (w0 & 0xffff) and (w1 >> 16) > 0
        print("  wall 30 m to the left: hero state %#x, refused %d -> %d, gate reads %d -> %s"
              % (hs, w0 & 0xffff, w1 & 0xffff, w1 >> 16, "ok" if refused else "FAIL"))
        res.append(refused)
        ok = all(res)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
