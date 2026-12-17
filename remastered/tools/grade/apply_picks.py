r"""Turn the owner's colour-grade picks (review page -> picks.json) into the shipped per-chapter LUTs.

    python tools/grade/apply_picks.py [--picks J:\GameDev\C47\source-art\grades\picks.json]
Anything else on the command line is refused (prints this text, does nothing).

For each chapter with a pick: mod/assets/grades/c<ch>.bmp = that candidate's LUT with the picked strength baked in
(identity + (LUT - identity) x strength: the shader's mix(c, lut(c), grade) is linear in the LUT, so this equals the
candidate at that GradeStrength while the ini keeps GradeStrength=100 for every chapter). "none" = an identity LUT (no
grade even with LevelGrade on); "redo" or no pick = no file (LevelGrade keeps the built-in tones). The picks are also
copied to tools/grade/picks.json (in git: what was chosen, for the notes). build_mod.py ships the folder as
scripts/grades/ and writes LutFile<ch>=grades\c<ch>.bmp.
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grade_lib, candidates
OUT = os.path.join(os.path.dirname(os.path.dirname(HERE)), "mod", "assets", "grades")

def baked(ch, cid, strength):
    L = candidates.lut_for(ch, cid).astype(np.float64)
    I = grade_lib.lut_from_grade(None).astype(np.float64)
    return np.clip(np.floor(I + (L - I) * strength / 100.0 + 0.5), 0, 255).astype(np.uint8)

def main():
    a = sys.argv[1:]; picks = r"J:\GameDev\C47\source-art\grades\picks.json"
    if a[:1] == ["--picks"] and len(a) == 2: picks = a[1]
    elif a: print(__doc__); return 2
    pk = json.load(open(picks))
    os.makedirs(OUT, exist_ok=True)
    keep = {}
    for ch in sorted(candidates.CHAPTERS):
        p = pk.get(str(ch), {}); cid = p.get("choice", ""); f = os.path.join(OUT, "c%d.bmp" % ch)
        if not cid or cid == "redo":
            if os.path.exists(f): os.remove(f)
            print("chapter %d %-20s: %s -> built-in tones" % (ch, candidates.CHAPTERS[ch], cid or "no pick"))
        else:
            grade_lib.write_bmp(f, baked(ch, cid, int(p.get("strength", 100))))
            print("chapter %d %-20s: %s at %d%% -> %s" % (ch, candidates.CHAPTERS[ch], cid, p.get("strength", 100), f))
        if p: keep[str(ch)] = {k: p[k] for k in ("choice", "strength", "text") if k in p}
    json.dump(keep, open(os.path.join(HERE, "picks.json"), "w"), indent=1)

if __name__ == "__main__":
    sys.exit(main() or 0)
