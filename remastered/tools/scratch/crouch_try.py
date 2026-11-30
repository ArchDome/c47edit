"""Scratch: first in-game look at the ported crouch clips (tools/anm_crouch_port.py -> tools/_tmp_crouch/C1_2.zip).
Boot that level privately, look the RR_Crouch_* clips up by name (hero vfunc 0x690), put them in 47's 5 sneak slots,
sneak still / forward / back and take screenshots + measure distance walked. test-results/crouch_*.png."""
import os, struct, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
OUT = os.path.join(TOOLS, "test-results")
SLOTS = {0x1001: "RR_Crouch_Ambient", 0x2711: "RR_Crouch_Forward", 0x27b5: "RR_Crouch_Backwards",
         0x2859: "RR_Crouch_Strafe_Left", 0x28fd: "RR_Crouch_Strafe_Right"}
path, prel = headless.private_level("C1_HongKong")
shutil.copy2(os.path.join(TOOLS, "_tmp_crouch", "C1_2.zip"), path)
g = headless.Game(prel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"])
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    look = lambda nm: g.remote.call(g.p.u32(g.p.u32(h) + 0x690), (g.remote.alloc(nm.encode() + b"\0"),), this=h)
    handles = {off: look(nm) for off, nm in SLOTS.items()}
    print("handles:", {SLOTS[o]: "%08x" % v for o, v in handles.items()})
    g.press("sneak"); g.advance(1.0); g.shot(os.path.join(OUT, "crouch_0_sneak_stock.png"))
    p0 = np.array(g.hero_pos()); g.hold("forward", 2.0); g.advance(0.3)
    stock_d = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
    headless.Game.KEYS.setdefault("k", (0x4B, 0x25))
    if "--side" in sys.argv:
        # side view with the debug free camera: K, then strafe the camera right and turn it back toward 47
        g.capture_log(); g.cmd("ip_debug 1"); g.advance(0.3)
        g.press("k"); g.advance(0.3)
        g.hold("arrowright", 0.7); g.turn(-450, 0); g.step(5); g.advance(0.5)
        g.shot(os.path.join(OUT, "crouch_side_0_sneak.png"))
        for off, v in handles.items(): g.p.write(h + off, struct.pack("<I", v))
        g.advance(1.5); g.shot(os.path.join(OUT, "crouch_side_1_crouch.png"))
        raise SystemExit
    if all(handles.values()):
        for off, v in handles.items(): g.p.write(h + off, struct.pack("<I", v))
        g.advance(1.5); g.shot(os.path.join(OUT, "crouch_1_idle.png"))
        p0 = np.array(g.hero_pos()); g.key_down("forward"); g.advance(1.0); g.shot(os.path.join(OUT, "crouch_2_walk.png"))
        g.advance(1.0); g.key_up("forward"); g.advance(0.3)
        d = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        print("sneak-walk 2 s: stock %.0f cm, crouch %.0f cm; alive %s" % (stock_d, d, g.alive()))
finally:
    g.close()
    try: os.remove(path)
    except OSError: pass
