"""Probe (saves): a body whose clothes 47 took, through a save / load. C1_2, real route, Easy, god; c47menu from a
copy with ThirdPersonMode=1 (test_take_clothes' set-up aims the context menu that way). The nearest NPC is killed,
T takes his clothes; the body's memory is snapshotted before / after the take (what marks it stripped), F5, walk
off, F9: 47's outfit, the body's marked fields, and whether T at the body offers the clothes again."""
import os, sys, shutil, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from test_hold_context import setup, dress, wall
headless.Game.KEYS.setdefault("t", (0x54, 0x14))
PLUG = os.path.join(TOOLS, "test-results", "clothes_save_plugins"); os.makedirs(PLUG, exist_ok=True)
ASI = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(tc.ASI, ASI)
_ini = os.path.join(os.path.dirname(tc.ASI), "c47menu.ini")
ini = (open(_ini).read() if os.path.exists(_ini) else "[Menu]" + chr(10)).replace("ThirdPersonMode=0", "ThirdPersonMode=1")
if "ThirdPersonMode=1" not in ini: ini = ini.replace("[Menu]", "[Menu]\nThirdPersonMode=1", 1)
open(os.path.join(PLUG, "c47menu.ini"), "w").write(ini)
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1", "invisible 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
def name_of(t): return g.p.cstr(g.p.u32(t + 0x34), 60)
try:
    al.to_level(g, al.ROW["C1_2"], True); call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.press("esc"); tc.run(g, 5.0)
    hero = g.hero(); h = np.array(g.hero_pos())
    npc = min((t for t in g.characters() if t != hero), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    nm = name_of(npc); print("victim", nm)
    setup(g)
    snap0 = g.p.read(npc, 0x3400)
    g.key_down("t"); g.step(1); g.key_up("t"); wall(g, 6.0)
    snap1 = g.p.read(npc, 0x3400)
    print("47 wears", dress(g))
    diffs = [i for i in range(0, 0x3400, 4) if snap0[i:i+4] != snap1[i:i+4]]
    print("body fields changed by the take:", [(hex(i), snap0[i:i+4].hex(), snap1[i:i+4].hex()) for i in diffs][:40])
    kids = lambda t: sorted((name_of(c), hex(g.p.u32(c + 0x3c))) for c in g.characters() + [] if False)
    g.press("f5"); tc.run(g, 1.5)
    g.hold("back", 2.0); tc.run(g, 0.5)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9"); tc.run(g, 0.3)
    print("load done:", al.wait_load(g, call, loads0, "C1_2", True, [0]))
    tc.run(g, 3.0); g._hero = 0
    print("47 wears after the load", dress(g))
    t2 = [t for t in g.characters() if name_of(t) == nm]
    if t2:
        s2 = g.p.read(t2[0], 0x3400)
        print("body after the load:", [(hex(i), snap1[i:i+4].hex(), s2[i:i+4].hex()) for i in diffs][:40])
finally:
    g.close()
