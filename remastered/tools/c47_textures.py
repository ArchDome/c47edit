r"""Gather the owner's upscaled textures into mod/assets/textures/<name>.png for the texture replacement hook
(c47gfx texrep.rs: scripts\textures\<name>.png replaces the game texture <name>; the hook also accepts the upscaler's
`_upscayl_4x_ultramix_balanced` suffix, which this tool strips).

python tools/c47_textures.py [source dir] [--pack owner|v2|best|v3]
    source dir  default J:\GameDev\C47\source-art\textures\upscaled (read-only: files are copied)
    --pack owner (default)  the owner's Upscayl PNGs (as before)
           v2               the Real-ESRGAN pipeline pack mod/assets/textures_v2 (tools/c47_tex_upscale.py)
           best             per texture the objective winner of source-art/textures/compare/scores.json (tools/c47_tex_compare.py
                            metrics): v2 when it won, otherwise the owner's; v2 textures with no score yet are not used
           v3               the owner's review answers applied (tools/c47_tex_apply_labels.py): textures_v3 over v2 over the owner's
                            pack, minus the textures the owner wants left original (source-art/textures/v3_work/use_original.json)
    v2, v3 and best first empty mod/assets/textures so no file of the other pack stays behind. The pack choice only decides what is
    copied into mod/assets/textures (what build_mod's hd_textures feature ships and c47gfx.ini [Render] TextureFolder=textures reads);
    to try a pack without copying, set c47gfx.ini [Render] TextureReplace=1 and TextureFolder=<absolute path of mod/assets/textures_v2>
    (an absolute path or one relative to the plugin's folder is accepted).
Skips: sub-folders whose name starts with 'alt' (variants), non-PNG files, images that are not power-of-two or not 8-bit
PNG the hook can read. When two files give the same name, the larger image wins (listed). The result stays out of git
(mod/assets/textures is ignored): it is game data (upscales of the game's textures), local / release builds only.
"""
import os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "mod", "assets", "textures")
_a = [x for x in sys.argv[1:] if not x.startswith("--")]
PACK = sys.argv[sys.argv.index("--pack") + 1] if "--pack" in sys.argv else "owner"
if "--pack" in sys.argv and PACK in _a: _a.remove(PACK)
SRC = _a[0] if _a else r"J:\GameDev\C47\source-art\textures\upscaled"
V2 = os.path.join(ROOT, "mod", "assets", "textures_v2")
SCORES = r"J:\GameDev\C47\source-art\textures\compare\scores.json"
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
    if PACK not in ("owner", "v2", "best", "v3"): sys.exit("--pack must be owner, v2, best or v3")
    files = {base: p for k, (p, base, i) in best.items()} if PACK in ("owner", "best", "v3") else {}
    if PACK == "v3":
        import json
        for d in (V2, os.path.join(ROOT, "mod", "assets", "textures_v3")):
            for f in (os.listdir(d) if os.path.isdir(d) else []):
                if f.lower().endswith(".png"): files[f[:-4]] = os.path.join(d, f)
        try: drop = set(json.load(open(r"J:\GameDev\C47\source-art\textures\v3_work\use_original.json")))
        except Exception: drop = set()
        for n in drop: files.pop(n, None)
    elif PACK in ("v2", "best"):
        import json
        win = {n: r.get("winner") for n, r in json.load(open(SCORES)).items()} if PACK == "best" else None
        for f in os.listdir(V2):
            n = f[:-4]
            if f.lower().endswith(".png") and (win is None or win.get(n) == "v2"): files[n] = os.path.join(V2, f)
    if PACK != "owner" and os.path.isdir(OUT):
        for f in os.listdir(OUT):
            if f.lower().endswith(".png"): os.remove(os.path.join(OUT, f))
    os.makedirs(OUT, exist_ok=True)
    for base, p in sorted(files.items()): shutil.copy2(p, os.path.join(OUT, base + ".png"))
    print("pack %s: %d textures -> %s; %d owner files skipped, %d name clashes" % (PACK, len(files), OUT, len(skipped), len(clash)))
    for p, i in skipped[:15]: print("  skipped", p, i)
    for c in clash[:15]: print("  clash", c)

if __name__ == "__main__":
    main()
