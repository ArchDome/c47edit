r"""Review screenshots of repeating surfaces (seams, blur, one-method-per-material) for the owner.

  python tools/c47_tex_seams.py [--level C1_4] [--n 12] [--names A,B,C]
For each texture (default: ground / road / wall / floor / bush / sign textures that the level uses, biggest group of faces first) it boots the
level headless twice at the same spot (c47_tex_context.locate / shoot): stock textures, and the pack in mod/assets/textures (TextureReplace=1,
absolute TextureFolder), and writes tasks/notes/img/seams/<name>.png = stock | pack side by side, plus index.md. Runs in game slots; muted
and headless like the other tests.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47_tex_context as X
from PIL import Image

PICK = re.compile(r"dirt|soil|asphalt|road|pavement|wall|floor|bush|hedge|grass|sign|ground|stone|brick|concrete|tile", re.I)

def main():
    a = sys.argv[1:]
    ok = {"--level", "--n", "--names"}
    if any(x.startswith("-") and x not in ok for x in a): print(__doc__); return 2
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    level = opt("--level", "C1_4"); n = int(opt("--n", 12))
    man = json.load(open(os.path.join(X.ROOT, "source-art", "textures", "original_all", "manifest.json")))
    names = opt("--names", "").split(",") if "--names" in a else [k for k, v in sorted(man.items()) if level in v["levels"] and PICK.search(k) and not v["alpha"]]
    pack = os.path.join(WT, "mod", "assets", "textures")
    out = os.path.join(WT, "tasks", "notes", "img", "seams"); os.makedirs(out, exist_ok=True)
    got = []
    for nm in names:
        if len(got) >= n: break
        try: info = X.locate(level, nm)
        except Exception as e: print(nm, "locate", e); continue
        if not info or info["area"] < 2000: continue
        p_stock = os.path.join(out, nm + "_stock.png"); p_pack = os.path.join(out, nm + "_pack.png")
        try:
            k = X.shoot(level, info, p_stock)
            X.shoot(level, info, p_pack, edit=lambda b: b.replace("TextureFolder=textures", "TextureFolder=" + pack), only=k)
        except Exception as e: print(nm, "shot failed:", e); continue
        s, p = Image.open(p_stock).convert("RGB"), Image.open(p_pack).convert("RGB")
        w = Image.new("RGB", (s.width, s.height * 2)); w.paste(s, (0, 0)); w.paste(p, (0, s.height))
        w.thumbnail((1600, 1800)); w.save(os.path.join(out, nm + ".png")); os.remove(p_stock); os.remove(p_pack)
        got.append((nm, info["area"], info["object"])); print("ok", nm, flush=True)
    with open(os.path.join(out, "index.md"), "w") as f:
        f.write("# Repeating-surface shots, %s (top = stock, bottom = pack)\n\n" % level)
        for nm, ar, ob in got: f.write("- %s.png: %s (object %s, area %s)\n" % (nm, nm, ob, ar))
    print(len(got), "shots in", out)

if __name__ == "__main__":
    sys.exit(main() or 0)
