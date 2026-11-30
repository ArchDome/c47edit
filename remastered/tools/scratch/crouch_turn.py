"""Scratch: does 47 stay crouched while TURNING ON THE SPOT with Ctrl held? Uses the PLAYTEST NEW copy (crouch clips
applied, all plugins via the real ASI loader not needed: c47menu + c47turn injected). Free debug camera from the side;
shots: crouched still, crouched + turning (keyboard turn), plus the turn slots' handles vs the crouch turn clips."""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
os.environ.setdefault("C47_GAME", os.path.join(C47, "Hitman Codename 47 PLAYTEST NEW"))
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
PL = os.path.join(C47, "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results")
headless.Game.KEYS.setdefault("k", (0x4B, 0x25)); headless.Game.KEYS["turnleft"] = (0x64, 0x4B)   # this copy: owner cfg TurnLeft = scan 75
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"],
                  plugins=[os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")])
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    look = lambda nm: g.remote.call(g.p.u32(g.p.u32(h) + 0x690), (g.remote.alloc(nm.encode() + b"\0"),), this=h)
    tl, tr = look("RR_Crouch_Turn90_Left"), look("RR_Crouch_Turn90_Right")
    g.capture_log(); g.cmd("ip_debug 1"); g.advance(0.3); g.press("k"); g.advance(0.3)
    g.hold("arrowright", 0.7); g.turn(-450, 0); g.step(5); g.advance(0.5)
    g.key_down("ctrl"); g.advance(1.5); g.shot(os.path.join(OUT, "crouch_turn_0_still.png"))
    g.key_down("turnleft") if "turnleft" in g.KEYS else g.key_down("left")
    g.advance(0.6); g.shot(os.path.join(OUT, "crouch_turn_1_turning.png"))
    print("turn slots L %08x R %08x | crouch turn clips L %08x R %08x | state %08x" % (
        g.p.u32(h + 0x20a9), g.p.u32(h + 0x214d), tl, tr, g.p.u32(h + 0x3034)))
finally:
    g.close()
