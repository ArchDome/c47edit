"""Automated headless test: the laptop shop's (i) preview of the loud pistol shows the Silverballer (with its slide),
not the stock Hardballer (tools/rr_laptop_silverballer.py, feature silverballer_shop_model; playtest 004).

C2_1's laptop (a stock one), as a private copy: once straight from the clean install, once with
rr_laptop_silverballer applied to it. Boot the laptop, Enter x4 = Equipment, click the (i) of the GunHardBaller row,
then read the preview group LaptopItemDetailLights_01: its Hardballer_Hires model must have the second mesh
Hardballer_Hires_Slide (game memory), and the screenshot of the preview area must differ clearly from the stock one.
Screenshots: test-results/laptop_silverballer/{stock,new}.png (+ preview crops) - checked by eye too.
`--stock`: both runs use the clean laptop (expected to FAIL).
"""
import os, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
from test_laptop_previews import centre, objects, FRESH, VT_BUTTON

RUN_ALONE = True      # menu clicks
STOCK = "--stock" in sys.argv   # the clean C2_1 laptop as the "new" one (no Silverballer)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes)
REL = "C2_RotterdamHarbor/C2_1_Laptop.zip"
OUT = os.path.join(TOOLS, "test-results", "laptop_silverballer")

def preview(src, tag, labels=("silverballer", "amt 1911 'hardballer'", "hardballer"), prefix="hardballer_hires"):
    """Open the GunHardBaller (i) preview of laptop file `src`: (child mesh names of the model, preview crop array)."""
    path, prel = headless.private_level(REL.split("/")[0])
    shutil.copy2(src, path)
    g = headless.Game(prel.replace("\\", "/"), lock=True, timeout=90, own_profile=True)
    try:
        g.advance(4)
        for _ in range(4): g.press("enter"); g.advance(2)
        vt = g.p.modules()["hitmandlc.dlc"] + (VT_BUTTON - 0x0fcc0000)
        infos, checks, lights = [], [], None
        for p, nm in objects(g):
            try: fl = g.p.u32(p + 0x3c); v = g.p.u32(p)
            except OSError: continue
            if nm == "LaptopItemDetailLights_01": lights = p
            if v == vt and fl & 0x100000:
                if nm == "WeaponInfo": infos.append(centre(g, p))
                elif nm.startswith("Checkbutton_"): checks.append((nm[12:], centre(g, p)[1]))
        # the checkbox names carry the shown label: the loud pistol (GunHardBaller) is "Silverballer" (patch_locale);
        # a clean-install locale would say "AMT 1911 'Hardballer'"
        row = [c for c in checks if c[0].strip().lower() in labels]
        if not row or not infos:
            print("  %s: no GunHardBaller row (checkboxes %s, %d (i) buttons)" % (tag, [c[0] for c in checks], len(infos)))
            return None, None
        cx, cy = min(infos, key=lambda c: abs(c[1] - row[0][1]))
        g.menu_click(cx, cy); g.advance(2.0)
        names = []
        if lights:
            ch = g.p.u32(lights + 0x70)
            while ch:
                nm = g.p.cstr(g.p.u32(ch + 0x34), 48)
                if nm.lower().startswith(prefix):
                    names.append(nm); sub = g.p.u32(ch + 0x70)
                    while sub: names.append(g.p.cstr(g.p.u32(sub + 0x34), 48)); sub = g.p.u32(sub + 0x48)
                ch = g.p.u32(ch + 0x48)
        os.makedirs(OUT, exist_ok=True); shot = os.path.join(OUT, tag + ".png"); g.shot(shot)
        im = Image.open(shot).convert("RGB"); (x0, y0), (x1, y1) = g.menu_px(190, 110, im.size), g.menu_px(560, 330, im.size)
        crop = im.crop((x0, y0, x1, y1)); crop.save(os.path.join(OUT, tag + "_preview.png"))
        return names, np.asarray(crop.convert("L"), dtype=np.float64)
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

def main():
    stock = STOCK
    clean = os.path.join(FRESH, REL)
    new = os.path.join(OUT, "C2_1_Laptop_new.zip"); os.makedirs(OUT, exist_ok=True)
    if stock: shutil.copy2(clean, new)
    else:
        import rr_laptop_silverballer as R
        assert R.apply_zip(clean, new), "no Hardballer_Hires in the laptop"
    which = "sd" if "--sd" in sys.argv else "loud"
    kw = {} if which == "loud" else dict(labels=("silverballer sd", "hardballer sd", "beretta 92 silenced", "beretta 92f silenced"),
                                         prefix="beretta92_silenced_hires")
    n0, a0 = preview(clean, "stock_" + which, **kw)
    n1, a1 = preview(new, "new_" + which, **kw)
    print("stock model meshes %s; new %s" % (n0, n1))
    ok = False
    if a0 is not None and a1 is not None and a0.shape == a1.shape:
        diff = float(np.abs(a0 - a1).mean()); bright = float(a1.std())
        print("preview: mean abs difference to stock %.1f (grey levels), new preview contrast %.1f" % (diff, bright))
        if which == "sd": ok = diff > 1.0 and bright > 8      # the owner's silenced model is the Beretta SD's shape: textures / small shape changes
        else: ok = diff > 3.0 and bright > 8 and (any(n.lower().endswith("_slide") for n in (n1 or [])))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
