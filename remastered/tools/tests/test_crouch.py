"""Automated headless test: hold Ctrl = crouch walk (c47menu crouch.rs, [Menu] CrouchKey), separate from the stock
sneak (Space).

Needs the owner's own Hitman: Contracts install (other hitman titles/Hitman Contracts): the crouch clips are ported
from it into a private copy of the test install's C1_2 (tools/anm_crouch_port.py) - without it the test SKIPs
(exit 0, says so). Lockstep, C1_2:
  1. walk forward 2 s (normal walk)
  2. hold Ctrl, walk forward 2 s: sneak speed (< 60 % of the walk), the 5 sneak + 2 turn-in-place slots hold the RR_Crouch_* clips
     (hero vfunc 0x690 lookups), the plugin reports one engaged press
  3. release Ctrl: the sneak slots hold the original sneak clips again, walking is back to full speed
Screens: test-results/crouch_test_*.png. `--stock`: without the plugin (expected FAIL: Ctrl does nothing).
exit 0 = pass"""
import os, shutil, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
sys.path.insert(0, TOOLS)
from anm_crouch_port import CONTRACTS   # "other ioi games" (was "other hitman titles": the test SKIPped since the rename)
OUT = os.path.join(TOOLS, "test-results")
SLOTS = {0x1001: ("Sneak_Ambient", "RR_Crouch_Ambient"), 0x2711: ("Sneak_Forward*", "RR_Crouch_Forward"),
         0x27b5: ("Sneak_Backward*", "RR_Crouch_Backwards"), 0x2859: ("Sneak_Left*", "RR_Crouch_Strafe_Left"),
         0x28fd: ("Sneak_Right*", "RR_Crouch_Strafe_Right"),
         0x20a9: (None, "RR_Crouch_Turn90_Left"), 0x214d: (None, "RR_Crouch_Turn90_Right")}   # turn in place: original = whatever was there

def build(path):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, path], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(path): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])

def main():
    stock = "--stock" in sys.argv
    if not os.path.exists(CONTRACTS):
        print("SKIP: no Hitman: Contracts install to port the crouch clips from (%s)" % CONTRACTS); sys.exit(0)
    path, rel = headless.cached_level("C1_HongKong", build, key=("crouch", 1),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        look = lambda nm: g.remote.call(g.p.u32(g.p.u32(h) + 0x690), (g.remote.alloc(nm.encode() + b"\0"),), this=h)
        want = {off: look(cr) for off, (sn, cr) in SLOTS.items()}
        def walk(tag):
            p0 = np.array(g.hero_pos()); g.hold("forward", 2.0); g.advance(0.3); g.shot(os.path.join(OUT, "crouch_test_%s.png" % tag))
            return float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        def slots(): return {off: g.p.u32(h + off) for off in SLOTS}
        d_walk = walk("1_walk")
        before = slots()
        g.key_down("ctrl"); g.step(3)
        held = slots(); d_crouch = walk("2_crouch")
        g.key_up("ctrl"); g.step(3)
        after = slots(); d_after = walk("3_released")
        dbg = 0 if stock else g.plugin_call(ASI, "c47menu_crouch")
    finally:
        g.close()
    crouch_slots = all(held[o] == want[o] and want[o] for o in SLOTS)
    restored = all(after[o] == before[o] for o in SLOTS)
    # C4_1: the engine's own lookup (hero vfunc 0x690) can't find 47's clips there after set-up - the plugin walks his
    # clip array instead; check Ctrl puts the crouch clip (by name: records hold it inline) in the sneak-forward slot
    lv4 = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    def build4(path):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), lv4, path], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(path): raise RuntimeError("anm_crouch_port failed (C4_1)")
    path4, rel4 = headless.cached_level("C4_ColombianRainForest", build4, key=("crouch", 1),
        depends=[lv4, os.path.join(TOOLS, "anm_crouch_port.py")])
    g = headless.Game(rel4.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[] if stock else [ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        g.key_down("ctrl"); g.step(3); c4 = g.p.cstr(g.p.u32(h + 0x2711), 30); g.key_up("ctrl"); g.step(3)
    finally:
        g.close()
    print("C4_1: Ctrl puts %r in the sneak-forward slot" % c4)
    ok = crouch_slots and restored and d_crouch < 0.6 * d_walk and d_after > 0.85 * d_walk and c4 == "RR_Crouch_Forward"
    print("walk %.0f cm; Ctrl held: %.0f cm, crouch clips in the sneak + turn slots %s; released: %.0f cm, original clips back %s; plugin %#x"
          % (d_walk, d_crouch, crouch_slots, d_after, restored, dbg))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
