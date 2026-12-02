r"""Gather the owner's upscaled textures into mod/assets/textures/<name>.png for the texture replacement hook
(c47gfx texrep.rs: scripts\textures\<name>.png replaces the game texture <name>; the hook also accepts the upscaler's
`_upscayl_4x_ultramix_balanced` suffix, which this tool strips).

python tools/c47_textures.py [source dir]    default J:\GameDev\C47\source-art\textures\upscaled (read-only: files are copied)
Skips: sub-folders whose name starts with 'alt' (variants), non-PNG files, images that are not power-of-two or not 8-bit
PNG the hook can read. When two files give the same name, the larger image wins (listed). The result stays out of git
(mod/assets/textures is ignored): it is game data (upscales of the game's textures), local / release builds only.
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "mod", "assets", "textures")
SRC = sys.argv[1] if len(sys.argv) > 1 else r"J:\GameDev\C47\source-art\textures\upscaled"
SUFFIX = "_upscayl_4x_ultramix_balanced"

def info(p):
    with open(p, "rb") as f: d = f.read(33)
    if d[:8] != b"\x89PNG\r\n\x1a\n": return None
    w, h = struct.unpack(">II", d[16:24]); depth, ct, _, _, interlace = d[24], d[25], d[26], d[27], d[28]
    return w, h, depth, ct, interlace

def main():
    best = {}; skipped = []; clash = []
    for dp, dn, fn in os.walk(SRC):
        dn[:] = [d for d in dn if not d.lower().startswith("alt")]
        for f in fn:
            if not f.lower().endswith(".png"): continue
            p = os.path.join(dp, f); base = f[:-4]
            if base.endswith(SUFFIX): base = base[:-len(SUFFIX)]
            i = info(p)
            pow2 = lambda v: v and v & (v - 1) == 0
            if not i or i[2] != 8 or i[4] != 0 or not pow2(i[0]) or not pow2(i[1]) or i[0] * i[1] > 2048 * 1024:
                skipped.append((p, i)); continue
            k = base.lower()
            if k in best:
                clash.append((base, best[k][0], p))
                if i[0] * i[1] <= best[k][2][0] * best[k][2][1]: continue
            best[k] = (p, base, i)
    os.makedirs(OUT, exist_ok=True)
    for k, (p, base, i) in sorted(best.items()): shutil.copy2(p, os.path.join(OUT, base + ".png"))
    print("%d textures -> %s; %d skipped, %d name clashes" % (len(best), OUT, len(skipped), len(clash)))
    for p, i in skipped[:15]: print("  skipped", p, i)
    for c in clash[:15]: print("  clash", c)

if __name__ == "__main__":
    main()
