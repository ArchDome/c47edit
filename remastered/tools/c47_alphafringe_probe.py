r"""Probe: where does the white outline round jungle leaves come from? Renders one canopy spot with different texture settings.
python tools/c47_alphafringe_probe.py [TEXTURE e.g. C4_Leaf_03] [VARIANTS] [TAG]  -> tasks/notes/img/<TAG>_<variant>.png (+ _crop 3x of the middle) + <TAG>_all.png
Variants (all other settings = tools/presets/graphics.ini): stock (no c47gfx) | orig_nofilter (TextureReplace=0, filters off) | orig_filterall (TextureReplace=0,
TextureFilterAll=1) | v2_filter (v2 pack, TextureFilter=1 + FilterAll=1) | v2_nofilter (v2 pack, filters off) | v2_nopost (v2 pack + filters, every [Post] effect off)
| PACKDIR=<folder> via env C47_PROBE_PACK for another pack."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import c47_tex_context as X
from c47_faceting_probe import setkey, POST_OFF, LF
from PIL import Image
PACK = os.environ.get("C47_PROBE_PACK", os.path.join(WT, "mod", "assets", "textures_v2"))
OUT = os.path.join(WT, "tasks", "notes", "img")

def edit_for(name):
    def f(t):
        t = setkey(t, "Render", "TextureFolder", PACK)
        rep = "1" if name.startswith("v2") else "0"
        t = setkey(t, "Render", "TextureReplace", rep)
        if name in ("orig_nofilter", "v2_nofilter"): t = setkey(t, "Render", "TextureFilter", "0"); t = setkey(t, "Render", "TextureFilterAll", "0")
        if name in ("orig_filterall", "v2_filter", "v2_nopost", "fixed"): t = setkey(t, "Render", "TextureFilter", "1"); t = setkey(t, "Render", "TextureFilterAll", "1")
        if name == "orig_filterall": t = setkey(t, "Render", "TextureFilter", "0")
        if name == "v2_nopost":
            for k in POST_OFF: t = setkey(t, "Post", k, "0")
            t = setkey(t, "Post", "Preset", "0")
        return t
    return f

def main():
    tex = sys.argv[1] if len(sys.argv) > 1 else "C4_Leaf_03"
    names = sys.argv[2].split(",") if len(sys.argv) > 2 else ["stock", "orig_nofilter", "orig_filterall", "v2_filter", "v2_nofilter", "v2_nopost"]
    tag = sys.argv[3] if len(sys.argv) > 3 else "alphafringe"
    info = lvl = None
    for lv in ("C4_1", "C4_2", "C4_3"):
        info = X.locate(lv, tex)
        if info: lvl = lv; break
    print("located", tex, lvl, info, flush=True)
    os.makedirs(OUT, exist_ok=True); shots = []
    for n in names:
        p = os.path.join(OUT, "%s_%s.png" % (tag, n))
        X.shoot(lvl, info, p, edit=edit_for(n), stock=(n == "stock"))
        im = Image.open(p).convert("RGB"); w, h = im.size
        im.crop((w // 2 - 160, h // 2 - 120, w // 2 + 160, h // 2 + 120)).resize((960, 720), Image.NEAREST).save(os.path.join(OUT, "%s_%s_crop.png" % (tag, n)))
        shots.append((n, p)); print(n, "ok", flush=True)
    W = Image.new("RGB", (960 * 2, 720 * ((len(shots) + 1) // 2)))
    for k, (n, p) in enumerate(shots): W.paste(Image.open(p.replace(".png", "_crop.png")), ((k % 2) * 960, (k // 2) * 720))
    W.thumbnail((2000, 2000)); W.save(os.path.join(OUT, "%s_all.png" % tag))

if __name__ == "__main__":
    main()
