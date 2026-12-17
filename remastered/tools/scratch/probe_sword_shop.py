"""Probe: the REAL laptop shop (masks -> StateEquipment fill), not the inventory mode a directly loaded laptop shows:
test_armory's menu flow (normal test profile "RR Armory 2" -> C1_3 briefing -> Equipment page) with the TEST
install's C1_3 laptop swapped for test_armory_previews' build (armory groups + previews + shop bits incl. the sword's
0x80) for the run, restored after. c47menu = this worktree's build, test_armory's ini ([Armory] Enabled=1).
Profile folders, profiles.ini and Hitman.sav restored as test_armory does."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, test_armory as A, test_armory_previews as T, test_checkpoint as tc
from test_profiles import key_for

path, rel = headless.cached_level("C1_HongKong", T.build, key=("armory_previews", 1, None, None),
                                  depends=[T.SRC] + [os.path.join(TOOLS, f) for f in ("rr_armory_groups.py", "rr_armory_previews.py", "c47lvl.py", "c47_transplant.py")])
lap = os.path.join(headless.GAME, "C1_HongKong", "C1_3_Laptop.zip"); keep_lap = lap + ".a2keep"
os.makedirs(A.PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(A.PLUG, "c47menu.asi"))
with open(os.path.join(A.PLUG, "c47menu.ini"), "w") as f: f.write(A.ini())
root = os.path.join(headless.GAME, "C47Saves"); d = os.path.join(root, key_for(A.P2)); kept = None
if os.path.isdir(d): kept = d + ".a2probe"; shutil.move(d, kept)
pini = os.path.join(root, "profiles.ini"); pini_b = open(pini, "rb").read() if os.path.exists(pini) else None
sav = os.path.join(headless.GAME, "Hitman.sav"); sav_b = open(sav, "rb").read() if os.path.exists(sav) else None
shutil.copy2(lap, keep_lap)
try:
    shutil.copy2(path, lap)
    g, asi = A.game()
    try:
        rows, v, tag = A.shop_rows(g, asi, A.P2, "sword_probe")
        print("SWORD ROW: %s" % [r for r in rows if "sword" in r.lower() or "chinese" in r.lower() or r == ""])
        import test_laptop_previews as LP, struct
        vt = g.p.modules()["hitmandlc.dlc"] + (LP.VT_BUTTON - 0x0fcc0000)
        infos, checks, lights, sw = [], [], None, None
        for p, nm in LP.objects(g):
            try: fl = g.p.u32(p + 0x3c); v = g.p.u32(p)
            except OSError: continue
            if nm == "LaptopItemDetailLights_01": lights = p
            if nm == "StateWeaponBase": sw = p
            if v == vt and fl & 0x100000:
                if nm == "WeaponInfo": infos.append(LP.centre(g, p))
                elif nm.startswith("Checkbutton_"): checks.append((nm[12:], LP.centre(g, p)[1]))
        for want in ("ChineseSword", "Kitchen knife", "Derringer"):
            cy = [c[1] for c in checks if c[0] == want]
            if not cy: print("  %s: no row" % want); continue
            cx, iy = min(infos, key=lambda c: abs(c[1] - cy[0]))
            g.menu_click(cx, iy); g.advance(1.5)
            model = None
            if lights:
                ch = g.p.u32(lights + 0x70)
                while ch:
                    nm = g.p.cstr(g.p.u32(ch + 0x34), 48)
                    if nm.lower().endswith("_hires"): model = nm
                    ch = g.p.u32(ch + 0x48)
            g.shot(os.path.join(A.OUT, "armory_shop_%s.png" % want.replace(" ", "_")))
            print("  %s: preview %s" % (want, model))
            if sw and g.p.u32(sw + 0x3c) & 0x100000: g.press("esc"); g.advance(1.5)
    finally:
        g.close()
finally:
    shutil.copy2(keep_lap, lap); os.remove(keep_lap)
    if os.path.isdir(d): shutil.rmtree(d)
    if kept: shutil.move(kept, d)
    if pini_b is not None: open(pini, "wb").write(pini_b)
    if sav_b is not None: open(sav, "wb").write(sav_b)
    os.remove(path)
    print("restored")
