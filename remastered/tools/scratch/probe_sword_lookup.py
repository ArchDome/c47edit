"""Probe: the shop's item lookup (HitmanDlc 0x0fd302f0: root vfunc 0x3fc on "...Items.zip\Items\<row name>") for the
sword vs the kitchen knife in test_armory_previews' private C1_3 laptop."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, test_armory_previews as T
import test_checkpoint as tc
asi = os.path.join(T.PLUG, "c47menu.asi")
path, rel = headless.cached_level("C1_HongKong", T.build, key=("armory_previews", 1, None, None),
                                  depends=[T.SRC] + [os.path.join(TOOLS, f) for f in ("rr_armory_groups.py", "rr_armory_previews.py", "c47lvl.py", "c47_transplant.py")])
g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=90, own_profile=True, plugins=[asi])
try:
    g.advance(4)
    dlc = g.p.modules()["hitmandlc.dlc"]; R = lambda a: dlc + a - 0x0fcc0000
    root = g.p.u32(g.p.u32(g.p.u32(g.p.u32(R(0x0feb000c))) + 0x59) + 0x10e)
    fn = g.p.u32(g.p.u32(root) + 0x3fc)
    for nm in ("CloseCombatKnifeKitchen", "CloseCombatChineseSword", "GunDerringer", "CloseCombatKnifeMeatCleaver"):
        s = "AllLevels/LaptopMain.zip\AllLevels/Items_Hires.zip\AllLevels/Items.zip\Items\\" + nm
        r = g.remote.call(fn, (g.remote.alloc(s.encode() + b"\0"), 0), this=root)
        t = g.p.u32(r - 4) if r else 0
        print("%-30s -> %#x  [-4] %#x" % (nm, r, t))
finally:
    g.close(); os.remove(path)
