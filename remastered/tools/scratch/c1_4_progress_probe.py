"""Probe (saves): C1_4 unique level items through a save / load. Real route, Easy, god. 47 picks up the level's own
FigureJade (unhidden first, as the safe's OpenDoorSuccess does), SafeCombination and BottleFoodpoison (MSG_PICKUPITEM,
the engine's pickup), F5, walk off, F9. Before / after: every wrapper of those models (holder, hidden flag +0x3c bit
0x400, ref, parent) and 47's inventory - does the load give back the level's own objects, does the jade sit in the
safe again?"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as al
from item_msg_probe import send, inv
from world_items_probe import wrappers
import shutil
MODELS = ("FigureJade", "SafeCombination", "BottleFoodpoison", "SoupBowl", "Foodpoison", "BottleFoodPoison", "Poison")
ASI = tc.ASI
def show(g, tag):
    h = g.hero()
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if model in MODELS or "oison" in model or "Jade" in model:
            print("  %s: %-16s ref %06x holder %-8s hidden %d parent %-18s pos %s" % (tag, model, ref, "47" if holder == h else hex(holder), (g.p.u32(o + 0x3c) >> 10) & 1, pname, pos))
    print("  %s: inventory %s" % (tag, sorted((m, hex(g.p.u32(w - 4))) for w, m in inv(g))))
shutil.rmtree(ts.SAVES, ignore_errors=True)
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
call = lambda name, *a: g.plugin_call(ASI, name, a)
try:
    al.to_level(g, al.ROW["C1_4"], True); call("c47menu_sv_set_difficulty", 0)
    for i in range(6):
        if not (call("c47menu_sv_state") >> 1) & 1: break
        g.press("esc"); tc.run(g, 5.0)
    tc.run(g, 3.0)
    show(g, "fresh")
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in wrappers(g):
        if model in ("FigureJade", "SafeCombination") or "oison" in model:
            g.p.write(o + 0x3c, struct.pack("<I", g.p.u32(o + 0x3c) & ~0x400))
            h = g.hero(); g.remote.call(tc._vf(g, h, 0x268), (tc._msg(g, "MSG_ADDITEMTOINVENTORY"), ref, 0), this=h); tc.run(g, 1.0)
    tc.run(g, 2.0); show(g, "picked")
    g.press("f5"); tc.run(g, 1.5)
    p0 = np.array(g.hero_pos()); g.hold("forward", 2.0); tc.run(g, 0.5)
    loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
    g.take_log(); g.press("f9"); tc.run(g, 0.3)
    print("load done:", al.wait_load(g, call, loads0, "C1_4", True, [0]))
    tc.run(g, 4.0); g._hero = 0
    show(g, "loaded")
    print("level items taken %d, originals %d" % (call("c47menu_sv_level_items"), call("c47menu_sv_level_orig")))
finally:
    g.close()
