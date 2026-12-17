"""Probe (saves, lane 1.2): where is a body after a load, when the character died away from his start spot?
C1_4, the real route (test_saves_all_levels' flow), Easy, god. The garden patrol guard's start spot is recorded; once
he walked > 5 m from it he is killed (Die native on the game thread). F5, F9. Before / after: his track-link object
position, the skeleton block (+0x1f6) words. After the load 47 is put 2.5 m from the saved body spot facing it and
a screenshot is taken (test-results/body_saved_spot.png), then the same at the start spot (body_start_spot.png)."""
import math, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
ASI = tc.ASI; OUT = os.path.join(TOOLS, "test-results")
WHO = sys.argv[1] if len(sys.argv) > 1 else "AsianBodyguard_YoungGardenPtrl"
SPOTS = {}
def skel(g, t):
    """The skeleton block's pointers, and in what they point to (0x800 bytes each) every float triple within 3 m of
    a recorded spot (SPOTS: name -> xyz) - where the rendered bones are."""
    b = g.p.u32(t + 0x1f6); out = {}
    try: words = [g.p.u32(b + 4 * i) for i in range(11)]
    except OSError: return hex(b), {}
    for i, q in enumerate(words):
        try: buf = g.p.read(q, 0x800)
        except OSError: continue
        f = np.frombuffer(buf[:0x800], dtype="<f4")
        for k in range(len(f) - 2):
            v = f[k:k + 3]
            if not np.all(np.isfinite(v)): continue
            for nm, s in SPOTS.items():
                if np.linalg.norm(v - s) < 300: out.setdefault("w%d+%#x" % (i, 4 * k), (nm, np.round(v)))
    return hex(b), dict(list(out.items())[:8])
def look_at(g, spot):
    """47 2.5 m from `spot` on the x axis, turned to face it (test_hold_context's loop)."""
    hero = g.hero()
    bm = g.remote.alloc(g.p.read(hero + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *(spot + np.array([250.0, 20.0, 0.0]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); tc.run(g, 0.5)
    p0 = np.array(g.hero_pos()); g.hold("back", 0.2); dd = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(-dd[2], -dd[0])) - g.hero_yaw()
    for _ in range(40):
        hp = np.array(g.hero_pos()); e = (math.degrees(math.atan2(spot[2] - hp[2], spot[0] - hp[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
        if abs(e) < 3: break
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
        g.turn(-e * 4, 0); g.step(4)
    tc.run(g, 1.0)
def view(g, spot, png):
    """Put 47 3 m behind `spot` along the way he faces (a short step forward measures it): the camera behind him looks
    at the spot."""
    p0 = np.array(g.hero_pos()); g.hold("forward", 0.4); tc.run(g, 0.3); d = np.array(g.hero_pos()) - p0; d[1] = 0
    d = d / (np.linalg.norm(d) or 1)
    hero = g.hero(); bm = g.remote.alloc(g.p.read(hero + 0x8c4, 36) + bytes(16))
    bp = g.remote.alloc(struct.pack("<3f", *(spot - d * 600 + np.array([-d[2] * 120, 20.0, d[0] * 120]))) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); tc.run(g, 1.5)
    g.shot(os.path.join(OUT, png))
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
try:
    al.to_level(g, al.ROW["C1_4"], True)
    call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.press("esc"); tc.run(g, 5.0)
    t = tc.chars(g)[WHO]; start = np.array(g.char_pos(t)); print("start spot", start.round())
    for i in range(60):
        tc.run(g, 1.0)
        if np.linalg.norm((np.array(g.char_pos(t)) - start)[[0, 2]]) > 500: break
    al.kill(g, t); tc.run(g, 5.0)
    body = np.array(g.char_pos(t)); SPOTS["saved body"] = body; SPOTS["start"] = start; print("body at the save", body.round(), "(%.0f cm from his start)" % np.linalg.norm((body - start)[[0, 2]]))
    print("skeleton at the save", skel(g, t))
    here = np.array(g.hero_pos()); view(g, body, "body_before_save.png")
    g.press("f5"); tc.run(g, 1.5)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9"); tc.run(g, 0.3)
    print("load done:", al.wait_load(g, call, loads0, "C1_4", True, [0]))
    tc.run(g, 3.0); g._hero = 0
    t2 = tc.chars(g)[WHO]
    print("after the load: dead %d, object at %s (%.0f cm from the saved body spot)" % (g.p.read(t2 + 0x76e, 1)[0], np.round(g.char_pos(t2)), np.linalg.norm(np.array(g.char_pos(t2)) - body)))
    print("skeleton after the load", skel(g, t2))
    for k in range(6):
        tc.run(g, 5.0); g._hero = 0; t2 = tc.chars(g)[WHO]
        print("  +%d s after load 1: body object at %s, group parent %s" % (5 * (k + 1), np.round(g.char_pos(t2)), g.p.cstr(g.p.u32(g.p.u32(g.p.u32(t2 + 0x44) + 0x44) + 0x34), 30)))
    g.press("f5"); tc.run(g, 1.5)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9"); tc.run(g, 0.3)
    print("load 2 done:", al.wait_load(g, call, loads0, "C1_4", True, [0]))
    for k in range(3):
        tc.run(g, 3.0); g._hero = 0; t2 = tc.chars(g)[WHO]
        print("  +%d s after load 2: dead %d, body object at %s" % (3 * (k + 1), g.p.read(t2 + 0x76e, 1)[0], np.round(g.char_pos(t2))))
finally:
    g.close()
