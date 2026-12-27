"""Automated headless test: Armory stage 4 - the laptop shop lists the Chinese sword (c47menu shop_rows.rs with [Armory]
Enabled=1: the blank table row 7) and its (i) preview, and the Derringer's and the kitchen knife's previews
(tools/rr_armory_previews.py).

The REAL shop: a laptop zip loaded directly shows its Equipment page in "47's inventory" mode (rows = the store string
strHitmanInventory, HitmanDlc 0x0fd31346 / 0x0fd33370), not the masks - so this goes through the menu as test_armory
does: normal test profile "RR Armory 2" -> C1_3 -> briefing -> Equipment page (StateEquipment fill from the laptop's
masks). The TEST install's C1_3 laptop is swapped for the test's build for the run and restored after: the clean one
+ rr_armory_groups (every weapon group, the sword's price) + the three preview groups + shop bits (close combat 0x10
kitchen knife, 0x80 the sword; pistols 0x10 Derringer). c47menu from a private folder with test_armory's ini.
Profile folder, profiles.ini and Hitman.sav restored as test_armory does.
  pass = the sword's row is listed; each of the three (i) screens gets its *_Hires group and shows something.
Screens: test-results/armory_previews/*.png
"""
import os, re, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
import test_laptop_previews as LP
import test_armory as A
from test_profiles import key_for
import rr_armory_groups as RA, rr_armory_previews as RP, rr_new_pistols as NP
import c47lvl as L

MUTATE = [("ini", "c47menu", "Armory", "Enabled", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
FRESH = LP.FRESH if os.path.isdir(LP.FRESH) else r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
SRC = os.path.join(FRESH, "C1_HongKong", "C1_3_Laptop.zip")
OUT = os.path.join(TOOLS, "test-results", "armory_previews")
# shop row label -> the preview group (the sword's label is "Chinese sword" with build_mod's locale, its id without)
WANT = {"Derringer": "Derringer_Hires", "Kitchen knife": "KnifeKitchen_Hires", "Chinese sword": "ChineseSword_Hires"}
CC_BITS, PISTOL_BITS = 0x10 | 0x80, 0x10

def set_mask(lv, index, bits):
    for o in lv.objects:
        if o.name != "StateEquipment": continue
        names = [e[0] for e in o.props()]
        if "<end ZWINGROUP_StateEquipment>" not in names: continue
        k = names.index("<end ZWINGROUP_StateEquipment>") + 1 + index
        o.dbl.entries[k][2] |= bits; lv.dirty.add(o); return True
    return False

def build(path):
    tmp = path + ".1.zip"
    RA.apply_zip(SRC, tmp, RA.donor_map(FRESH), log=lambda m: None)
    donor = path + ".donor.zip"; RP.build_donor(FRESH, donor)
    tmp2 = path + ".2.zip"
    RP.apply_zip(tmp, tmp2, donor); os.remove(tmp); os.remove(donor)
    lv = L.open_level(tmp2)
    set_mask(lv, NP.PISTOL_MASK_INDEX - 1, CC_BITS); set_mask(lv, NP.PISTOL_MASK_INDEX, PISTOL_BITS)
    L.save(lv, path, base=tmp2); os.remove(tmp2)

def page(g):
    """(row label -> (i) button centre) of the shown Equipment page, the preview lights group."""
    vt = g.p.modules()["hitmandlc.dlc"] + (LP.VT_BUTTON - 0x0fcc0000)
    infos, checks, lights = [], [], None
    for p, nm in LP.objects(g):
        try: fl = g.p.u32(p + 0x3c); v = g.p.u32(p)
        except OSError: continue
        if nm == "LaptopItemDetailLights_01": lights = p
        if v == vt and fl & 0x100000:
            if nm == "WeaponInfo": infos.append(LP.centre(g, p))
            elif nm.startswith("Checkbutton_"): checks.append((nm[12:], LP.centre(g, p)[1]))
    return {lab: min(infos, key=lambda c: abs(c[1] - y)) for lab, y in checks if infos}, lights

def preview(g, label):
    """Click the row's (i); (preview group name, contrast in the preview area); back to the list."""
    rows, lights = page(g)
    if label not in rows: return None, 0.0
    g.menu_click(*rows[label]); g.advance(1.5)
    model = None
    if lights:
        ch = g.p.u32(lights + 0x70)
        while ch:
            nm = g.p.cstr(g.p.u32(ch + 0x34), 48)
            if nm.lower().endswith("_hires"): model = nm
            ch = g.p.u32(ch + 0x48)
    shot = os.path.join(OUT, "%s.png" % re.sub(r"[^A-Za-z0-9]", "_", label))
    g.shot(shot)
    im = Image.open(shot).convert("L"); (x0, y0), (x1, y1) = g.menu_px(210, 155, im.size), g.menu_px(380, 245, im.size)
    std = float(np.asarray(im, dtype=np.int16)[y0:y1, x0:x1].std())
    g.menu_click(565, 362); g.advance(1.5)                 # the back arrow (Esc would leave the briefing)
    return model, std

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(A.PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(A.PLUG, "c47menu.asi"))
    with open(os.path.join(A.PLUG, "c47menu.ini"), "w") as f: f.write(A.ini())
    path, _ = headless.cached_level("C1_HongKong", build, key=("armory_previews", 2),
                                    depends=[SRC] + [os.path.join(TOOLS, f) for f in ("rr_armory_groups.py", "rr_armory_previews.py", "c47lvl.py", "c47_transplant.py")])
    lap = os.path.join(headless.GAME, "C1_HongKong", "C1_3_Laptop.zip"); keep_lap = lap + ".armorytest"
    root = os.path.join(headless.GAME, "C47Saves"); d = os.path.join(root, key_for(A.P2)); kept = None
    if os.path.isdir(d): kept = d + ".armorytest"; shutil.move(d, kept)
    pini = os.path.join(root, "profiles.ini"); pini_b = open(pini, "rb").read() if os.path.exists(pini) else None
    sav = os.path.join(headless.GAME, "Hitman.sav"); sav_b = open(sav, "rb").read() if os.path.exists(sav) else None
    shutil.copy2(lap, keep_lap)
    res = {}
    try:
        shutil.copy2(path, lap)
        g, asi = A.game()
        try:
            rows, _, _ = A.shop_rows(g, asi, A.P2, "previews_shop")
            sword = "Chinese sword" if "Chinese sword" in rows else "ChineseSword"
            res["sword row listed"] = sword in rows
            for label, want in WANT.items():
                lab = sword if want == "ChineseSword_Hires" else label
                model, std = preview(g, lab)
                print("   %-16s preview %-20s contrast %.1f" % (lab, model, std))
                res[want] = model == want and std > 5
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        shutil.copy2(keep_lap, lap); os.remove(keep_lap)
        if os.path.isdir(d): shutil.rmtree(d)
        if kept: shutil.move(kept, d)
        if pini_b is not None: open(pini, "wb").write(pini_b)
        if sav_b is not None: open(sav, "wb").write(sav_b)
        os.remove(path)
    for k, v in res.items(): print("  %-22s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
