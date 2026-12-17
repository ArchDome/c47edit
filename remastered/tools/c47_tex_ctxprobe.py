r"""Probe: one texture in its level, stock vs pack vs variants. python tools/c47_tex_ctxprobe.py LEVEL TEXTURE [TAG] [VARIANTS=stock,pack]
-> tasks/notes/img/tex017/<TAG>_<variant>.png  (same camera spot via c47_tex_context.locate/shoot; muted, hidden). Variants: stock | pack (mod/assets/textures,
filters per preset) | pack_nofilter (TextureFilter=0, FilterAll=0). Env C47_PROBE_PACK=<folder> overrides the pack folder."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import c47_tex_context as X
from c47_faceting_probe import setkey
PACK = os.environ.get("C47_PROBE_PACK", os.path.join(WT, "mod", "assets", "textures"))
OUT = os.path.join(WT, "tasks", "notes", "img", "tex017")
def edit_for(n):
    def f(t):
        t = setkey(t, "Render", "TextureFolder", PACK); t = setkey(t, "Render", "TextureReplace", "1")
        if n == "pack_nofilter": t = setkey(t, "Render", "TextureFilter", "0"); t = setkey(t, "Render", "TextureFilterAll", "0")
        return t
    return f
def main():
    lv, tex = sys.argv[1], sys.argv[2]; tag = sys.argv[3] if len(sys.argv) > 3 else tex
    names = sys.argv[4].split(",") if len(sys.argv) > 4 else ["stock", "pack"]
    info = X.locate(lv, tex); print("located", info, flush=True)
    os.makedirs(OUT, exist_ok=True)
    for n in names:
        X.shoot(lv, info, os.path.join(OUT, "%s_%s.png" % (tag, n)), edit=edit_for(n), stock=(n == "stock")); print(n, "ok", flush=True)
if __name__ == "__main__": main()
