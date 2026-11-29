"""Scratch: prove the shop mechanism. Empty table slot 7 -> pistols bit 0x80 pointing at GunBeretta92's name/model
(in memory only), C1_1 laptop pistol mask 1 -> 0x81 (private copy). Does the Equipment page list a 2nd pistol row?"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S

TABLE = 0xfeb63b0 - 0xfcc0000
MASK = (lambda v: 0) if "--zero" in sys.argv else (lambda v: v | 0x04) if "--beretta" in sys.argv else (lambda v: v | 0x80)
def build(p):
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_1_Laptop.zip"), p)
    lv = S.Level(p); o = [x for x in lv.objects if x.name == "StateEquipment"][0]
    i = [k for k, e in enumerate(o.dbl.entries) if e[0] == 6 and False] or None
    # values after the class block: the 5th is the pistol mask
    names = [e[0] for e in (o.props() if not isinstance(o.props(), dict) else list(o.props().items()))]
    end = names.index("<end ZWINGROUP_StateEquipment>")
    e = o.dbl.entries[end + 1 + 4]; print("pistol mask was", e[2]); e[2] = MASK(e[2]); lv.dirty.add(o)
    tmp = p + ".t.zip"; lv.save(tmp); shutil.move(tmp, p)

path, rel = headless.private_level("C1_HongKong")
path = path.replace("rrtest_", "rrtest_C1_1_Laptop_")          # (name only matters for the scene path)
rel = rel.replace("rrtest_", "rrtest_C1_1_Laptop_")
try:
    build(path)
    from pe_util import Bin
    b = Bin(os.path.join(headless.GAME, "HitmanDlc.dlc"))
    e11 = b.data[b.rva(0xfeb63b0 + 24 * 11): b.rva(0xfeb63b0 + 24 * 11) + 24]
    slot7 = struct.pack("<I", 0x01020080) + e11[4:]
    g = headless.Game(rel.replace(chr(92), "/"), lock=True, patches=[] if "--beretta" in sys.argv else [("HitmanDlc.dlc", TABLE + 24 * 7, slot7)])
    try:
        dlc = g.p.modules()["hitmandlc.dlc"]
        print("slot 7 now:", g.p.read(dlc + TABLE + 24 * 7, 24).hex(" "))
        for _ in range(5): g.press("enter"); g.advance(0.7)
        g.shot(os.path.join(TOOLS, "test-results", "shop_slot7.png"))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
