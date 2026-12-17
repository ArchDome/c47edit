r"""Redo the tiny ground / bush textures with the two-pass method (owner 017: restaurant entrance dirt + shrubs low-res).
  python tools/c47_tex_redo_ground.py [OUTDIR]     (default tasks/notes/img/tex017/ground_new; nothing is copied into the pack: review, then copy)
Names: every opaque <=128 px texture matching c47_tex_policy.GROUND_RE whose pack file is below 8x its source. One Real-ESRGAN job, idle priority (wait_gpu)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U, c47_tex_policy as P
from PIL import Image
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(U.WT, "tasks", "notes", "img", "tex017", "ground_new")
os.makedirs(out, exist_ok=True)
man = json.load(open(os.path.join(U.SRC, "manifest.json"))); cls = json.load(open(os.path.join(U.WORK, "classes.json")))
names = []
for n, v in man.items():
    p = os.path.join(U.WT, "mod", "assets", "textures", n + ".png")
    if P.GROUND_RE.search(n) and not v["alpha"] and max(v["w"], v["h"]) <= 128 and not P.SKIP_RE.search(n) and os.path.exists(p) and Image.open(p).size[0] < 8 * v["w"]:
        names.append(n)
print(len(names), names, flush=True)
U.OUT = out; U.FORCE.update({n: ["x4plus2", "realesrgan-x4plus", "lanczos"] for n in names})
ci = {}
for n in names:
    c = dict(cls[n]); c["cls"] = "tiling" if man[n]["tile_score"] >= 0.9 and min(man[n]["w"], man[n]["h"]) >= 32 else "photo"; ci[n] = c
res, _ = U.process_chunk(names, ci, man, {})
for n, r in res.items(): print(n, r["status"], r.get("method"), r.get("size"))
