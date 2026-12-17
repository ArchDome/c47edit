r"""Revised round: description-steered regeneration of the textures the owner marked "redo" (or described without a pick).
  python tools/c47_tex_revise.py     -> merges owner labels with the description->category map below into
  source-art/textures/revised/labels_merged.json (the owner's labels.json is never touched), runs c47_tex_apply_labels on it
  (mod/assets/textures_v3), then copies old pick (v2 / owner file) and the new result into review/<id>/{oldpick,revised}.png and marks
  those queue entries "revised" so `serve.py --round revised` shows only them (answers -> labels_revised.json).
"""
import json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
ROOT = r"J:\GameDev\C47"; TEX = os.path.join(ROOT, "source-art", "textures"); REV = os.path.join(TEX, "review"); RD = os.path.join(TEX, "revised")
# owner's description -> category of the pipeline (method in c47_tex_apply_labels.CATEGORY_CHAIN)
STEER = {"Asphalt_01C": "ground", "CardboardBox_01a2": "wood", "CardboardBox_01b3": "wood", "CardboardBox_01c3": "wood",
         "C2_2_Container_01-Sign": "paper/text/sign", "Posters_02": "paper/text/sign", "Carpet_02": "ground", "C4_Leaf_06": "foliage",
         "steel_shelf2": "metal", "C3_Sign_02a": "paper/text/sign", "C3_Sign_06": "paper/text/sign",
         "Ship_Sign_01_galley": "paper/text/sign", "Ship_sign_02_Funnel": "paper/text/sign"}
def main():
    if len(sys.argv) > 1: print(__doc__); return 2
    lab = json.load(open(os.path.join(TEX, "labels.json"))); q = json.load(open(os.path.join(REV, "queue.json")))
    m = {}
    for n, l in lab.items():
        if n in STEER and l.get("choice") in ("redo", ""): m[n] = dict(l, choice="redo", category=STEER[n])
        elif l.get("choice") in ("owner", "v2", "x4plus", "anime", "animevideo", "lanczos", "original", "skip"): m[n] = l
    json.dump(m, open(os.path.join(RD, "labels_merged.json"), "w"), indent=1)
    r = subprocess.run([sys.executable, os.path.join(HERE, "c47_tex_apply_labels.py"), "--labels", os.path.join(RD, "labels_merged.json")])
    if r.returncode: return r.returncode
    v2 = os.path.join(WT, "mod", "assets", "textures_v2"); v3 = os.path.join(WT, "mod", "assets", "textures_v3"); n = 0
    for e in q:
        if e["name"] in STEER and e["name"] in m:
            d = os.path.join(REV, e["id"]); src = os.path.join(v3, e["name"] + ".png"); old = os.path.join(v2, e["name"] + ".png")
            if not os.path.exists(src): print("  no revised file for", e["name"]); continue
            from PIL import Image
            ref = Image.open(os.path.join(d, "v2.png")) if os.path.exists(os.path.join(d, "v2.png")) else None
            for s, t in ((old, "oldpick"), (src, "revised")):
                im = Image.open(s).convert("RGBA")
                if ref is not None and t == "revised": im = im.resize(ref.size, Image.LANCZOS)
                im.save(os.path.join(d, t + ".png"))
            e["revised"] = True; e["steer"] = lab[e["name"]].get("text", ""); n += 1
    json.dump(q, open(os.path.join(REV, "queue.json"), "w"), indent=1)
    print("revised round:", n, "textures")
if __name__ == "__main__": sys.exit(main() or 0)
