r"""Build the v3 texture pack from the owner's review answers (tools/texture_review/ -> source-art/textures/labels.json).

  python tools/c47_tex_apply_labels.py [--labels PATH] [--out DIR]
(labels_revised.json next to the labels file, if present, overrides the answers of the revised round: revised = description-steered regeneration)
Output: mod/assets/textures_v3/<name>.png (only the textures the labels changed) + source-art/textures/v3_work/report.json
        {picked, by_category, original, unresolved, fallback}; python tools/c47_textures.py --pack v3 then builds mod/assets/textures as
        v3 over v2 over the owner's pack, minus the textures the owner wants left original (v3_work/use_original.json).
Per answer (choice, category, text):
  owner / v2                      the existing file of that pack (copied)
  x4plus / anime / animevideo / lanczos   that method re-run on the source at full size (the review candidates are display-size only)
  original                        no file in v3 and the name is removed from the pack (the game's own texture)
  redo / skip / none + a category the method of the category (CATEGORY_CHAIN below)
  redo with category "other" or none  UNRESOLVED: v2 stays, the description goes to report.json for a manual look
Categories: face/skin, hair, leather -> `gentle` (x4plus blended 50% with Lanczos: fewer invented pores / wrinkles);
  cloth, glass, water, sky -> realesrgan-x4plus-anime (smooth, no texture noise); paper/text/sign, UI icon -> nearest x4 (pixel exact,
  nothing invented); wood, brick, concrete, plaster, metal, ground, gun, foliage -> realesrgan-x4plus, wrap-padded when the texture tiles.
"""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
import c47_tex_compare as C

CHAIN = {"gentle": ["gentle", "lanczos"], "anime": ["realesrgan-x4plus-anime", "lanczos"], "nearest": ["nearest"], "x4plus": ["realesrgan-x4plus", "realesrgan-x4plus-anime", "lanczos"]}
CATEGORY_CHAIN = {"face/skin": "gentle", "hair": "gentle", "leather": "gentle", "cloth": "anime", "glass": "anime", "water": "anime", "sky": "anime",
                  "paper/text/sign": "nearest", "UI icon": "nearest", "wood": "x4plus", "brick": "x4plus", "concrete": "x4plus", "plaster": "x4plus",
                  "metal": "x4plus", "ground": "x4plus", "gun": "x4plus", "foliage": "x4plus"}
CHAIN["x4plus2"] = ["x4plus2", "realesrgan-x4plus", "lanczos"]; CHAIN["boost"] = ["boost", "x4plus2", "realesrgan-x4plus", "lanczos"]; CHAIN["nearest"] = ["nearest"]
CAND_CHAIN = {"x4plus": ["realesrgan-x4plus", "lanczos"], "anime": ["realesrgan-x4plus-anime", "lanczos"], "animevideo": ["realesr-animevideov3", "lanczos"], "lanczos": ["lanczos"]}

def main():
    a = sys.argv[1:]
    labels_p = a[a.index("--labels") + 1] if "--labels" in a else os.path.join(U.ROOT, "source-art", "textures", "labels.json")
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(U.WT, "mod", "assets", "textures_v3")
    labels = json.load(open(labels_p))
    rev_p = os.path.join(os.path.dirname(labels_p), "labels_revised.json")      # the revised round (tools/c47_tex_revise.py) overrides
    if os.path.exists(rev_p):
        import c47_tex_revise as R
        for n, l in json.load(open(rev_p)).items():
            if l.get("choice") == "revised": labels[n] = dict(l, choice="redo", category=R.STEER.get(n, l.get("category", "")))   # the description-steered file
            elif l.get("choice") == "oldpick": labels.pop(n, None)                                                                   # back to the old pick: v2
            elif l.get("choice"): labels[n] = l
    man = json.load(open(os.path.join(U.SRC, "manifest.json"))); cls = json.load(open(os.path.join(U.WORK, "classes.json")))
    own = C.owner_files(); os.makedirs(out, exist_ok=True)
    rep = dict(picked=[], by_category=[], original=[], unresolved=[], fallback=[], policy=[]); force = {}; copy = {}
    for n, l in sorted(labels.items()):
        if n not in man: continue
        ch, cat, text = l.get("choice", ""), l.get("category", ""), l.get("text", "")
        if ch == "original": rep["original"].append(n); continue
        if ch == "owner":
            if n.lower() in own: copy[n] = own[n.lower()]; rep["picked"].append([n, "owner"])
            else: rep["fallback"].append([n, "owner file missing: v2 stays"])
            continue
        if ch == "v2": rep["picked"].append([n, "v2"]); continue            # v2 already holds it: v3 has no file for it
        if ch in CAND_CHAIN: force[n] = CAND_CHAIN[ch]; rep["picked"].append([n, ch]); continue
        key = CATEGORY_CHAIN.get(cat)
        if key: force[n] = CHAIN[key]; rep["by_category"].append([n, cat, key, text])
        elif ch == "redo": rep["unresolved"].append([n, cat, text])
        else: rep["fallback"].append([n, "no decision: v2 stays"])
    # policy (c47_tex_policy.py): intro-only textures excluded, text nearest, tiny ground two-pass, one method per material group
    import c47_tex_policy as P
    done = U.jload(os.path.join(U.WORK, "done.json"), {}); steered = {x[0] for x in rep["by_category"]}; fixed = set(copy) | set(rep["original"]) | steered
    votes = {n: ch for n, l in labels.items() if n in man for ch in [l.get("choice", "")] if ch in ("x4plus", "anime", "animevideo", "lanczos")}
    pol = P.plan(man, cls, done, votes)
    for n in sorted(pol["exclude"]):
        if n not in rep["original"]: rep["original"].append(n)
    for n, k in pol["force"].items():
        if n in fixed or n in pol["exclude"]: continue
        force[n] = CHAIN.get(k) or CAND_CHAIN[k]; rep["policy"].append([n, k])
    rep["groups"] = pol["groups"]
    for n in list(force):
        if n in pol["exclude"]: force.pop(n)
    for n, p in copy.items(): shutil.copy2(p, os.path.join(out, n + ".png"))
    ci = {}
    for n in force:
        c = dict(cls[n]); c["why"] = "label"
        c["cls"] = "tiling" if (man[n]["tile_score"] >= 0.9 and not man[n]["alpha"] and min(man[n]["w"], man[n]["h"]) >= 32 and
                                CHAIN_USES_PAD(force[n])) else ("sprite" if man[n]["alpha"] else "photo")
        ci[n] = c
    U.OUT = out; U.FORCE.update(force)
    names = sorted(force); bad = []
    for i in range(0, len(names), 100):
        res, _ = U.process_chunk(names[i:i + 100], ci, man, {})
        bad += [(n, r) for n, r in res.items() if r["status"] != "ok"]
    for n, r in bad: rep["unresolved"].append([n, labels[n].get("category", ""), "pipeline: %s %s" % (r["status"], r.get("why", ""))])
    wd = U.WORK; json.dump(rep, open(os.path.join(wd, "report.json"), "w"), indent=1)
    json.dump(sorted(rep["original"]), open(os.path.join(wd, "use_original.json"), "w"))
    print("v3: %d regenerated + %d owner copies in %s; %d keep original, %d unresolved, %d fallback" %
          (len(names) - len(bad), len(copy), out, len(rep["original"]), len(rep["unresolved"]), len(rep["fallback"])))
    for u in rep["unresolved"][:20]: print("  unresolved", u)

def CHAIN_USES_PAD(methods): return methods[0] not in ("nearest",)

if __name__ == "__main__":
    main()
