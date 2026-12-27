"""Automated headless test: the laptop shop's (i) weapon preview shows a model on every laptop (feature
laptop_hires_previews, tools/rr_laptop_hires.py).

The C1_4, C2_2, C3_1 and C4_3 laptops shipped with no hi-res weapon models, so the (i) screen (StateWeapon) stayed empty.
For each of them, and C2_1 / C5_1 (one or two missing models each; the test install's copy): boot the laptop, Enter x4 = the Equipment page, click every weapon's (i)
and check the preview group LaptopItemDetailLights_01 got a *_Hires model and the screen shows it (bright pixels in the
preview area). Only weapons no stock laptop has a model for may stay empty (C1_4 Derringer, C2_2 Minigun).
The row labels printed are the nearest checkbox's and can be off by a row.
`--stock`: the same laptops straight from the clean install (expected to FAIL: no models).
"""
import os, re, shutil, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

RUN_ALONE = True      # menu clicks (see HEADLESS.md)
STOCK = "--stock" in sys.argv   # the clean install's laptops (no hi-res models)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes)
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "laptop_previews")
LAPTOPS = ["C1_HongKong/C1_4_Laptop.zip", "C2_RotterdamHarbor/C2_2_Laptop.zip", "C3_BudapestHotel/C3_1_Laptop.zip",
           "C2_RotterdamHarbor/C2_1_Laptop.zip", "C5_Sanitarium/C5_1_LapTop.zip",
           "C4_ColombianRainForest/C4_3_Laptop.zip"]
NO_SHOP = ("C4_3",)                               # its shop lists nothing: the patched laptop only has to boot


def unavailable(rel):
    """Weapons of laptop `rel` whose hi-res model no stock laptop has (C1_4 Derringer, C2_2 Minigun): may stay empty."""
    import glob, c47spk as S, rr_laptop_hires as R
    table = R.item_table(os.path.join(FRESH, "HitmanDlc.dlc"))
    models = set()
    for z in glob.glob(os.path.join(FRESH, "C*", "*_Lap[tT]op.zip")):
        lv = S.Level(z); r = R.hires_root(lv)
        if r: models |= {R.rel_path(o, r).lower() for o in lv.objects if R.rel_path(o, r)}
    lv = S.Level(os.path.join(FRESH, rel))
    return sorted(o.name for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name in table
                  and table[o.name].lower() not in models)
VT_BUTTON = 0x0feb8be8


def centre(g, b):
    ox = oy = 0.0; cur = b
    for _ in range(16):
        par = g.p.u32(cur + 0x44)
        if not par: break
        px, py = struct.unpack("<2f", g.p.read(par + 8, 8)); ox += px; oy += py; cur = par
    x, y = struct.unpack("<2f", g.p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", g.p.read(b + 0x20, 8))
    wl = g._wide_layout()                 # C47_WIDE: positions are logical-screen units, the 640x480 laptop centred
    dx, dy = ((wl[0] - 640) / 2, (wl[1] - 480) / 2) if wl else (0, 0)
    return x + ox + hx - dx, y + oy + hy - dy


def objects(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: yield int(p), g.p.cstr(g.p.u32(int(p) + 0x34), 64)
        except OSError: pass


def check(rel, stock):
    """[(label, model name or None, preview brightness)] for every weapon row of laptop `rel`."""
    path, prel = headless.private_level(rel.split("/")[0])
    shutil.copy2(os.path.join(FRESH if stock else headless.GAME, rel), path)
    g = headless.Game(prel.replace("\\", "/"), lock=True, timeout=90, own_profile=True)
    rows, page_up = [], False
    try:
        g.advance(4)
        for _ in range(4): g.press("enter"); g.advance(2)
        vt = g.p.modules()["hitmandlc.dlc"] + (VT_BUTTON - 0x0fcc0000)
        infos, checks, lights, sw = [], [], None, None
        for p, nm in objects(g):
            try: fl = g.p.u32(p + 0x3c); v = g.p.u32(p)
            except OSError: continue
            if nm == "LaptopItemDetailLights_01": lights = p
            if nm == "StateWeaponBase": sw = p
            if v == vt and fl & 0x100000:
                if nm == "WeaponInfo": infos.append(centre(g, p))
                elif nm.startswith("Checkbutton_"): checks.append((nm[12:], centre(g, p)[1]))
        page_up = bool(checks) or page_reached(g)
        for cx, cy in sorted(infos, key=lambda c: c[1]):
            label = min(checks, key=lambda c: abs(c[1] - cy))[0] if checks else "?"
            if cy < 120 or cy > 290: continue                     # weapons section of the page only
            g.menu_click(cx, cy); g.advance(1.5)
            model = None
            if lights:
                ch = g.p.u32(lights + 0x70)
                while ch:
                    nm = g.p.cstr(g.p.u32(ch + 0x34), 48)
                    if nm.lower().endswith("_hires"): model = nm          # (flags e.g. 0x14080013)
                    ch = g.p.u32(ch + 0x48)
            shot = os.path.join(OUT, "%s_%s.png" % (os.path.basename(rel)[:4], re.sub(r"[^A-Za-z0-9]", "_", label[:20])))
            g.shot(shot)
            im = Image.open(shot).convert("L"); (x0, y0), (x1, y1) = g.menu_px(210, 155, im.size), g.menu_px(380, 245, im.size)
            a = np.asarray(im, dtype=np.int16)[y0:y1, x0:x1]
            rows.append((label, model, float(a.std())))
            if sw and g.p.u32(sw + 0x3c) & 0x100000: g.press("esc"); g.advance(1.5)   # back to the list
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
    return rows, page_up


def page_reached(g):
    return any(nm.startswith("StateEquipment") for _, nm in objects(g)) and g.alive()


def main():
    os.makedirs(OUT, exist_ok=True)
    stock = STOCK
    ok = True
    for rel in LAPTOPS:
        rows, page = check(rel, stock)
        shown = [r for r in rows if r[1] and r[2] > 5]           # a model attached and something drawn
        gaps = unavailable(rel)
        missing = len(rows) - len(shown)
        print("%s: Equipment page %s, %d shop rows, %d previews shown, %d empty (allowed %d: %s)"
              % (os.path.basename(rel), page, len(rows), len(shown), missing, len(gaps), ", ".join(gaps) or "-"))
        for label, model, std in rows: print("   %-34s %-28s contrast %.1f" % (label, model, std))
        if os.path.basename(rel)[:4] in NO_SHOP: ok = ok and page
        else: ok = ok and len(rows) >= 2 and missing <= len(gaps)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
