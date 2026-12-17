"""Probe (saves, C1_4 progress): does 47 getting the BottleFoodpoison the way a load's replay gives items
(MSG_ADDITEMTOINVENTORY, test_checkpoint.give) set the C1_4 LevelControl's +0x1d9 (holding the poison) like a real
pickup does? Also: how often the LevelControl's flags would be re-read (its +0x1d8 'other flag')."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, objectives_probe as op
import test_checkpoint as tc
import test_saves_c1_4 as t14
g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
try:
    t14.to_level(g); tc.run(g, 3.0)
    lvl, lc = op.find_level_control(g)
    f = lambda: tuple(g.p.read(lc + 0x1d8, 2))
    print("LevelControl %s at %#x, flags +0x1d8/+0x1d9 %s" % (lvl, lc, f()))
    tc.give(g, "BottleFoodpoison"); tc.run(g, 1.0)
    print("after give: inventory %s, flags %s" % ([n for _, n, _ in tc.inventory(g)], f()))
    for k in ("holster", "holster"):
        g.press(k); tc.run(g, 1.0); print("after %s: flags %s" % (k, f()))
finally:
    g.close()
