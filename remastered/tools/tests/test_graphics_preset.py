"""Headless check of tools/presets/graphics.ini on every level: the preset is copied over the test install's scripts/c47gfx.ini (the original is
restored afterwards; TextureFolder is pointed at mod/assets/textures), each level is loaded through the ASI loader, 40 frames, one screenshot.
Per level: alive, mean luminance (not black), replaced / seen texture counts (c47gfx_texrep 2 / 1 / 13), unusable files (3), MSAA / depth pick,
and the effect mask c47gfx read from the ini (c47gfx_post_count 0) has the preset's Bloom (4) and Modern grade (1) - the install's own ini has
neither, so a preset that was not applied FAILs (batch 5 audit: before, "alive + not black" passed with any ini).
Shots + report.md: tools/test-results/graphics_preset/. Env C47_PRESET_LEVELS=C1_4,C3_1 limits the levels. PASS = every level alive, luminance > 8 and the preset's effects on."""
import os, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX, start_early, SCRIPTS

# RUN_ALONE: it rewrites the SHARED test install's scripts/c47gfx.ini for the whole run, and every sound=True game started
# meanwhile by another test (the install's ASI loader) would get the preset too (batch 5 audit)
RUN_ALONE = True
APPLY = True   # tests/mutate.py: False = the preset is not written (the install's own c47gfx.ini): expected FAIL
MUTATE = [("const", "APPLY", False)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
OUT = os.path.join(TOOLS, "test-results", "graphics_preset")
PRESET = os.path.join(TOOLS, "presets", "graphics.ini")
TEX = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "textures")
DIRS = {"C0": "C0_Training", "C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel", "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}
ALL = ["C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_2", "C4_3", "C5_1", "C5_2"]

def main():
    levels = os.environ.get("C47_PRESET_LEVELS", ",".join(ALL)).split(",")
    os.makedirs(OUT, exist_ok=True)
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".preset_bak"
    if os.path.exists(bak): shutil.copy2(bak, ini)          # a run killed before its restore (2026-12-06 ship): the ini is still the preset; put the original back first
    shutil.copy2(ini, bak)
    txt = open(PRESET, newline="").read().replace("\r\n", "\n")
    txt = txt.replace("TextureFolder=textures", "TextureFolder=" + TEX)
    if APPLY:
        with open(ini, "w", newline="") as f: f.write(txt.replace("\n", "\r\n"))
    rows = []; ok = True
    try:
        for lv in levels:
            path = "%s/%s.zip" % (DIRS[lv[:2]], lv)
            try:
                g = start_early(path, GFX, False, lock=True, cmds=["god 1"], timeout=240)
            except Exception as e:
                rows.append((lv, "START FAILED %r" % e)); ok = False; continue
            try:
                g.step(40)
                p = os.path.join(OUT, lv + ".png"); g.shot(p)
                im = np.asarray(Image.open(p).convert("L")).astype(np.float32)
                t = [g.plugin_call(GFX, "c47gfx_texrep", (i,)) for i in (0, 1, 2, 3, 13, 15)]
                mask = g.plugin_call(GFX, "c47gfx_post_count", (0,))
                alive = g.alive(); lum = float(im.mean())
                rows.append((lv, "alive %s lum %.1f hook %d seen %d replaced %d bad %d world-seen %d filter_all %d effect mask %#x" % ((alive, lum) + tuple(t) + (mask,))))
                ok &= alive and lum > 8 and mask & 5 == 5
            finally:
                g.close()
    finally:
        shutil.copy2(bak, ini); os.remove(bak)
    with open(os.path.join(OUT, "report.md"), "w") as f:
        f.write("| level | result |\n|---|---|\n" + "".join("| %s | %s |\n" % r for r in rows))
    for r in rows: print(*r)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
