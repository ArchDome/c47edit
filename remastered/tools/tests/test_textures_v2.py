"""Headless check that levels load with the v2 texture pack (mod/assets/textures_v2, built by tools/c47_tex_upscale.py).

For each level (default C0_1, C1_1; env C47_V2_LEVELS=C1_2,... for more) the graphics preset is copied over the test install's
scripts/c47gfx.ini with TextureFolder pointed at textures_v2 (the original ini is restored), the level is loaded through the ASI
loader, 40 frames, one screenshot; then once more with TextureReplace=0 (original textures). PASS per level = alive, replaced > 0, no
unusable files (bad == 0), mean luminance within 35% of the stock run and not black / white, and the share of near-black or
near-white pixels in the v2 shot not more than 15 points above the stock shot (a wrongly decoded texture shows up there).
Shots + report: tools/test-results/textures_v2/. Env C47_V2_PACK=<folder> tests another pack folder, as it is.
The pack the build ships (mod/assets/textures) is tested the way the build ships it: a copy with the texture switches of mod/features.ini that are
on (fine_dirt, smooth_signs ...: tools/c47_tex_options.py), so the signs the owner wants original have no file there."""
import os, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(TOOLS, "re"), TOOLS]
import headless
from gfx_common import GFX, start_early, SCRIPTS

RUN_ALONE = True      # it rewrites the SHARED scripts/c47gfx.ini of the test install for the whole run (batch 13, lesson 23)
REPLACE = True        # the v2 game's TextureReplace; False = the replacement off in both games (mutate.py: expected FAIL)
MUTATE = [("const", "REPLACE", False)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
OUT = os.path.join(TOOLS, "test-results", "textures_v2")
PRESET = os.path.join(TOOLS, "presets", "graphics.ini")
# the pack folder: env C47_V2_PACK, else mod/assets/textures_v2 (Real-ESRGAN output) if it is there, else the pack the build ships
# (mod/assets/textures = v3 since 2026-12-06: tools/c47_textures.py --pack v3), in this checkout, the one whose build is the test install (C47_GAME)
# or the main one (a worktree has no pack of its own; it is only read: main() works on a copy)
PACK = os.environ.get("C47_V2_PACK") or next((d for d in (os.path.join(r, "mod", "assets", n) for n in ("textures_v2", "textures")
                                              for r in (os.path.dirname(TOOLS), os.path.dirname(os.path.dirname(headless.GAME)), r"J:\GameDev\C47")) if os.path.isdir(d) and os.listdir(d)), None)
DIRS = {"C0": "C0_Training", "C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel", "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}

def shoot(lv, tag):
    g = start_early("%s/%s.zip" % (DIRS[lv[:2]], lv), GFX, False, lock=True, cmds=["god 1"], timeout=240)
    try:
        g.step(40); p = os.path.join(OUT, "%s_%s.png" % (lv, tag)); g.shot(p)
        t = [g.plugin_call(GFX, "c47gfx_texrep", (i,)) for i in (1, 2, 3, 13)]
        return g.alive(), p, t
    finally:
        g.close()

def stats(p):
    a = np.asarray(Image.open(p).convert("L")).astype(np.float32)
    return float(a.mean()), float((a < 12).mean() * 100), float((a > 243).mean() * 100)

def main():
    global PACK
    levels = os.environ.get("C47_V2_LEVELS", "C0_1,C1_1").split(","); os.makedirs(OUT, exist_ok=True)
    if not PACK: print("no texture pack (mod/assets/textures_v2 or mod/assets/textures; tools/c47_textures.py --pack v3 fills it)"); print("FAIL"); sys.exit(1)
    shipped = None
    if not os.environ.get("C47_V2_PACK") and os.path.basename(PACK) == "textures":
        import build_mod, c47_tex_options
        shipped = os.path.join(OUT, "pack_as_shipped"); shutil.rmtree(shipped, ignore_errors=True)
        for line in c47_tex_options.fill(PACK, shipped, build_mod.load_features(os.path.join(os.path.dirname(TOOLS), "mod", "features.ini"))): print(line)
        PACK = shipped
    print("pack", PACK, len(os.listdir(PACK)), "files")
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".v2_bak"
    if os.path.exists(bak): shutil.copy2(bak, ini)          # a run killed before its restore (2026-12-06 ship): the ini is still the preset; put the original back first
    shutil.copy2(ini, bak)
    base = open(PRESET, newline="").read().replace("\r\n", "\n")
    def write(rep):
        t = base.replace("TextureFolder=textures", "TextureFolder=" + PACK)
        if not rep: t = t.replace("TextureReplace=1", "TextureReplace=0")
        with open(ini, "w", newline="") as f: f.write(t.replace("\n", "\r\n"))
    rows = []; ok = True
    try:
        for lv in levels:
            try:
                write(REPLACE); a1, p1, t = shoot(lv, "v2")
                write(False); a0, p0, _ = shoot(lv, "stock")
            except Exception as e:
                rows.append((lv, "FAILED %r" % e)); ok = False; continue
            s1, s0 = stats(p1), stats(p0)
            good = a1 and a0 and t[1] > 0 and t[2] == 0 and abs(s1[0] - s0[0]) <= 0.35 * s0[0] and 8 < s1[0] < 247 \
                   and s1[1] - s0[1] <= 15 and s1[2] - s0[2] <= 15
            rows.append((lv, "%s alive %s lum v2 %.1f stock %.1f dark%% %.1f/%.1f white%% %.1f/%.1f seen %d replaced %d bad %d world-seen %d" %
                         ("OK" if good else "BAD", a1, s1[0], s0[0], s1[1], s0[1], s1[2], s0[2], *t)))
            ok &= bool(good)
    finally:
        shutil.copy2(bak, ini); os.remove(bak)
        if shipped: shutil.rmtree(shipped, ignore_errors=True)
    with open(os.path.join(OUT, "report.md"), "w") as f: f.write("| level | result |\n|---|---|\n" + "".join("| %s | %s |\n" % r for r in rows))
    for r in rows: print(*r)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
