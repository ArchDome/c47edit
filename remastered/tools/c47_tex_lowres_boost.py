r"""Re-upscale tiny (<= 32 px) textures that are used in big visible areas with the two-pass method (owner playtest 038/040: C5_1 operating theatre wall low-res).
  python tools/c47_tex_lowres_boost.py [OUTDIR] [NAME ...]     (default OUTDIR mod/assets/textures of THIS checkout; default names = C5_1 theatre set)
Same recipe as c47_tex_redo_ground.py: Real-ESRGAN x4plus twice (16x, capped at 1024), wrap-padded when the source tiles, mean colour kept (finish()).
One Real-ESRGAN job on 4 tiny images (seconds), idle priority, waits for the shared-GPU lock. Output PNGs are git-ignored pack data (never commit).
Default set (found with tools/c47_tex_context.py's face lookup around the snapshot-009 spot of 038): Wall_56 (the brick + stud wall), Wall_57a (panelled
wall), Ceiling_15, Floor_53 - all 32 px originals the v2 pack had only 4x'ed (128 px)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
import c47_tex_policy as P
DEFAULT = sorted(P.BOOST)

def make(out, names=None):
    """the boosted files of `names` (default: the theatre set) into folder `out` -> {name: result}."""
    names = names or DEFAULT; os.makedirs(out, exist_ok=True)
    man = json.load(open(os.path.join(U.SRC, "manifest.json"))); cls = json.load(open(os.path.join(U.WORK, "classes.json")))
    keep = U.OUT, dict(U.FORCE); U.OUT = out; U.FORCE.update({n: ["boost", "x4plus2", "realesrgan-x4plus", "lanczos"] for n in names})
    ci = {}
    for n in names:
        k = dict(cls[n]); k["cls"] = "tiling" if man[n]["tile_score"] >= 0.9 and min(man[n]["w"], man[n]["h"]) >= 32 else "photo"; ci[n] = k
    try: return U.process_chunk(names, ci, man, {})[0]
    finally: U.OUT = keep[0]; U.FORCE.clear(); U.FORCE.update(keep[1])

if __name__ == "__main__":
    args = sys.argv[1:]
    for n, r in make(args[0] if args else os.path.join(U.WT, "mod", "assets", "textures"), args[1:]).items(): print(n, r["status"], r.get("method"), r.get("size"))
