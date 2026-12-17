r"""Compare the owner's Upscayl textures with the v2 (Real-ESRGAN pipeline) textures: objective metrics, a winner per texture,
contact sheets (original | owner's Upscayl | v2) for representative textures.

  python tools/c47_tex_compare.py metrics     score every texture present in both packs -> source-art/textures/compare/scores.json
                                              + summary per class in compare/SUMMARY.md
  python tools/c47_tex_compare.py sheets      ~40 representative textures -> compare/sheet_<n>.png (git-ignored: game data)

Packs: owner = mod/assets/textures (c47_textures.py output), v2 = mod/assets/textures_v2 (both in the main checkout's mod folder
and this worktree: the main checkout's textures folder is read for the owner's).
Metrics, all measured on luma at a common size (4x the original, the smaller image resized with Lanczos):
  sharp  : variance of the Laplacian, divided by that of a Lanczos 4x enlargement of the original (1.0 = no sharper than plain
           resampling; capped at 6: noise / hallucinated detail must not win by itself)
  ring   : overshoot ratio: mean |out - clip(out, local min, local max of the Lanczos enlargement over 9x9)| / 255 * 100 (halos next to edges)
  drift  : max over channels of |alpha-weighted mean colour of the output shrunk to the original size - the original's|  (0..255)
  fid    : mean |output shrunk to the original size - original| (0..255): how faithful the content stays
  block  : pixel-grid staircase left from the 4x-enlarged low-res source: gradient at every 4th column / row boundary divided by
           the gradient elsewhere, minus 1 (0 = smooth, clipped at 3). Plain blur-free nearest-neighbour style upscales score high.
  score  = min(sharp,6)/2 - 2*ring - 3*block - 0.15*drift - 0.03*fid   (higher is better; weights are a judgement call. The first
           version (sharp capped at 3, fid 0.10, no block term) disagreed with a visual check of the sheets: it preferred the owner's
           on brick walls where Upscayl left visible pixel blocks and invented text-like detail)
Winner = higher score; a texture with a missing / differently proportioned owner file falls to v2, a missing v2 file to the owner.
"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = r"J:\GameDev\C47"; WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source-art", "textures", "original_all")
WORK = os.path.join(ROOT, "source-art", "textures", "v2_work")
CMP = os.path.join(ROOT, "source-art", "textures", "compare")
OWNER = os.path.join(ROOT, "mod", "assets", "textures"); V2 = os.path.join(WT, "mod", "assets", "textures_v2")
SUF = "_upscayl_4x_ultramix_balanced"

def lap_var(g):
    k = g[1:-1, 1:-1] * -4 + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(k.var()) + 1e-6

def luma(a): return (a[..., :3] * np.array([0.299, 0.587, 0.114], np.float32)).sum(-1)

def local_minmax(g, r=4):
    p = np.pad(g, r, mode="edge"); H, W = g.shape; mn = np.full(g.shape, 1e9, np.float32); mx = np.full(g.shape, -1e9, np.float32)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            s = p[dy:dy + H, dx:dx + W]; mn = np.minimum(mn, s); mx = np.maximum(mx, s)
    return mn, mx

def score(orig, img):
    """orig, img: RGBA PIL. -> dict of metrics."""
    W, H = orig.size; tw, th = W * 4, H * 4
    base = orig.convert("RGB").resize((tw, th), Image.LANCZOS)
    out = img.convert("RGBA"); o = out.convert("RGB").resize((tw, th), Image.LANCZOS)
    gb = luma(np.asarray(base).astype(np.float32)); go = luma(np.asarray(o).astype(np.float32))
    sharp = min(6.0, lap_var(go) / lap_var(gb))
    gx = np.abs(np.diff(go, axis=1)).mean(0); gy = np.abs(np.diff(go, axis=0)).mean(1)       # gradient per column / row
    bx = gx[3::4].mean() / (np.delete(gx, np.s_[3::4]).mean() + 1e-3); by = gy[3::4].mean() / (np.delete(gy, np.s_[3::4]).mean() + 1e-3)
    block = float(np.clip((bx + by) / 2 - 1.0, 0, 3))
    mn, mx = local_minmax(gb); ring = float((np.abs(go - np.clip(go, mn, mx))).mean() / 255.0 * 100.0)
    small = np.asarray(img.convert("RGB").resize((W, H), Image.BOX)).astype(np.float32); oa = np.asarray(orig).astype(np.float32)
    wt = (oa[..., 3] / 255.0 + 1e-3)[..., None]
    drift = float(np.abs((small * wt).sum((0, 1)) / wt.sum() - (oa[..., :3] * wt).sum((0, 1)) / wt.sum()).max())
    fid = float((np.abs(small - oa[..., :3]) * wt).sum() / (wt.sum() * 3))
    return dict(sharp=round(sharp, 3), ring=round(ring, 3), block=round(block, 3), drift=round(drift, 2), fid=round(fid, 2),
                score=round(sharp / 2 - 2 * ring - 3 * block - 0.15 * drift - 0.03 * fid, 3))

def owner_files():
    d = {}
    for f in os.listdir(OWNER):
        if f.lower().endswith(".png"):
            b = f[:-4]; b = b[:-len(SUF)] if b.endswith(SUF) else b; d[b.lower()] = os.path.join(OWNER, f)
    return d

def cmd_metrics():
    man = json.load(open(os.path.join(SRC, "manifest.json"))); cls = json.load(open(os.path.join(WORK, "classes.json")))
    own = owner_files(); res = {}
    for n in sorted(man):
        pv = os.path.join(V2, n + ".png"); po = own.get(n.lower())
        if not os.path.exists(pv) and not po: continue
        orig = Image.open(os.path.join(SRC, n + ".png")).convert("RGBA"); r = {"cls": cls[n]["cls"]}
        for tag, p in (("owner", po), ("v2", pv if os.path.exists(pv) else None)):
            if not p: continue
            im = Image.open(p)
            if im.size[0] * orig.size[1] != im.size[1] * orig.size[0]: r[tag + "_bad"] = "aspect"; continue
            r[tag] = score(orig, im); r[tag]["size"] = list(im.size)
        r["winner"] = ("v2" if r["v2"]["score"] >= r["owner"]["score"] else "owner") if "v2" in r and "owner" in r else ("v2" if "v2" in r else "owner")
        res[n] = r
    os.makedirs(CMP, exist_ok=True); json.dump(res, open(os.path.join(CMP, "scores.json"), "w"), indent=0)
    both = {n: r for n, r in res.items() if "v2" in r and "owner" in r}
    lines = ["# v2 vs owner Upscayl (objective metrics, see tools/c47_tex_compare.py)", "", "%d textures in the v2 pack, %d with an owner version to compare." % (sum("v2" in r for r in res.values()), len(both)), "",
             "| class | n | v2 wins | sharp owner / v2 | ring owner / v2 | block owner / v2 | drift owner / v2 | fid owner / v2 |", "|---|---|---|---|---|---|---|---|"]
    for c in sorted({r["cls"] for r in both.values()}):
        rs = [r for r in both.values() if r["cls"] == c]; m = lambda t, k: np.mean([r[t][k] for r in rs])
        lines.append("| %s | %d | %d%% | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f | %.2f / %.2f |" % (c, len(rs), 100 * sum(r["winner"] == "v2" for r in rs) // len(rs),
                     m("owner", "sharp"), m("v2", "sharp"), m("owner", "ring"), m("v2", "ring"), m("owner", "block"), m("v2", "block"), m("owner", "drift"), m("v2", "drift"), m("owner", "fid"), m("v2", "fid")))
    lines += ["", "Overall v2 wins %d of %d." % (sum(r["winner"] == "v2" for r in both.values()), len(both))]
    open(os.path.join(CMP, "SUMMARY.md"), "w").write("\n".join(lines) + "\n"); print("\n".join(lines))

PICK = [  # representative textures (skin, face, wall, floor, cloth, wood, UI icon, text, metal, gun); missing names are skipped
    "Hitman_Head_01", "Hitman_Openjacket", "SanatariumPersonnel_Head_01", "HotelGuestMale", "ColombianSoldier_Nude", "AsianBartender_Waiter_Green_New",
    "Wall_05", "Wall_10c", "C3_Wall_11c", "C3_Wall_17", "C2_wall_02a", "Floor_18a", "Floor_33", "C3_Floor_02", "C3_Carpet_01a", "Carpet_00Pimp",
    "C2_Fabric_01", "ClothesBundle_01g", "C3_Sheet_01", "WoodPlank_10", "C4_Wood_03", "C3_WoodTable_02a", "C3_Door_08", "C0_MAPSymbol_01",
    "C0_Number_02#1", "C0_Overlay_01#4", "C0_IngameMap_01c", "C2_Metal_01", "C3_Metal_01", "C0_Metal_02", "Beretta92_01_Hires", "MP5_SD6_Hires_01",
    "LugerP08_01_Lowres", "SawnOffShotgun_04_Hires", "Asphalt_01", "C4_Ground_06c", "Bird_Seagull", "C3_Caustics_03#12", "C1_Sign_01b", "Blackboard_02a"]

def cmd_sheets():
    own = owner_files(); os.makedirs(CMP, exist_ok=True); scores = json.load(open(os.path.join(CMP, "scores.json"))) if os.path.exists(os.path.join(CMP, "scores.json")) else {}
    names = [n for n in PICK if os.path.exists(os.path.join(SRC, n + ".png")) and os.path.exists(os.path.join(V2, n + ".png"))]
    S = 256; per = 6
    for si in range(0, len(names), per):
        part = names[si:si + per]; sh = Image.new("RGB", (3 * (S + 4), len(part) * (S + 22)), (40, 40, 40)); d = ImageDraw.Draw(sh)
        for r, n in enumerate(part):
            y = r * (S + 22); sc = scores.get(n, {})
            d.text((4, y + 4), "%s  [%s]  winner: %s" % (n, sc.get("cls", "?"), sc.get("winner", "?")), fill=(255, 255, 255))
            for c, p in enumerate((os.path.join(SRC, n + ".png"), own.get(n.lower()), os.path.join(V2, n + ".png"))):
                if not p: continue
                im = Image.open(p).convert("RGBA"); bg = Image.new("RGBA", im.size, (255, 0, 255, 255)); bg.alpha_composite(im)
                im = bg.convert("RGB").resize((S, S), Image.NEAREST if c == 0 else Image.LANCZOS); sh.paste(im, (c * (S + 4), y + 18))
        sh.save(os.path.join(CMP, "sheet_%d.png" % (si // per + 1)));
    print(len(names), "textures ->", CMP)

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "metrics": cmd_metrics()
    elif c == "sheets": cmd_sheets()
    else: print(__doc__)
