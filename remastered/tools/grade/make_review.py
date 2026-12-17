r"""Build the colour-grade review images: every candidate of tools/grade/candidates.py applied OFFLINE to the captured
frames picked in tools/grade/frames.json, with the shader's exact LUT lookup (grade_lib.apply_lut), HUD left alone.

    python tools/grade/make_review.py [--root DIR]
Anything else on the command line is refused (prints this text, does nothing).
Reads <root>/cands/<frame>_raw.png + _black.png (capture_frames.py); writes <root>/review/<ch>/<frame>__<cand>.jpg,
<root>/review/manifest.json and the LUTs <root>/luts/c<ch>_<cand>.bmp. Default root: J:\GameDev\C47\source-art\grades.
Strength in the page = the graded image over the raw one at that opacity: exactly the shader's mix(c, lut(c), grade).
"""
import json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grade_lib, candidates

def load(p): return np.asarray(Image.open(p).convert("RGB"))
def save_jpg(a, p): Image.fromarray(a).save(p, quality=94, subsampling=0)

def main():
    a = sys.argv[1:]; root = r"J:\GameDev\C47\source-art\grades"
    if a[:1] == ["--root"] and len(a) == 2: root = a[1]
    elif a: print(__doc__); return 2
    frames = json.load(open(os.path.join(HERE, "frames.json")))
    rev = os.path.join(root, "review"); luts = os.path.join(root, "luts"); os.makedirs(luts, exist_ok=True)
    man = {"chapters": []}
    for ch in sorted(candidates.CHAPTERS):
        d = os.path.join(rev, str(ch)); os.makedirs(d, exist_ok=True)
        cl = candidates.all_candidates(ch)
        lut = {c: candidates.lut_for(ch, c) for c, *_ in cl}
        for c, L in lut.items(): grade_lib.write_bmp(os.path.join(luts, "c%d_%s.bmp" % (ch, c)), L)
        fl = []
        for f in frames[str(ch)]:
            fid = f["id"]
            raw = load(os.path.join(root, "cands", fid + "_raw.png"))
            hud = grade_lib.hud_mask(raw, load(os.path.join(root, "cands", fid + "_black.png")))
            for c in lut:
                save_jpg(grade_lib.apply_lut(raw, lut[c], 1.0, hud), os.path.join(d, "%s__%s.jpg" % (fid, c)))
            fl.append({"id": fid, "where": f.get("where", "")})
            print("chapter %d: %s" % (ch, fid), flush=True)
        man["chapters"].append({"ch": ch, "name": candidates.CHAPTERS[ch], "brief": candidates.BRIEF[ch], "frames": fl,
                                "cands": [{"id": c, "label": l} for c, l, *_ in cl]})
    json.dump(man, open(os.path.join(rev, "manifest.json"), "w"), indent=1)
    print("review images in %s" % rev)

if __name__ == "__main__":
    sys.exit(main() or 0)
