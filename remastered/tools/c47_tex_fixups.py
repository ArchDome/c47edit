r"""Post-fixes on the finished texture pack (idempotent; run after c47_tex_apply_labels.py / c47_textures.py --pack v3).
  python tools/c47_tex_fixups.py [PACK_FOLDER ...]      default: mod/assets/textures (and mod/assets/textures_v3 when present)
Fixes (owner playtest 017):
  opaque cut-outs  Calligraphy_01 / _02a / _03 (long blue curtains with yellow text): soft alpha + trilinear mips made them translucent. Alpha -> a cut-out
                   (>= 96 solid, else clear; inner holes filled; 1.5 px smooth edge), colour under clear texels dilated so the mip edge stays dark."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
OPAQUE = ["Calligraphy_01", "Calligraphy_02a", "Calligraphy_03"]

def make_opaque(path):
    im = Image.open(path).convert("RGBA"); a = np.asarray(im).astype(np.uint8).copy()
    al = a[..., 3].astype(np.float32)
    solid = ndi.binary_fill_holes(al >= 96)
    # keep real cut-outs at the border (fill_holes only closes enclosed holes); smooth the edge ~1.5 px at the pack's scale
    soft = ndi.gaussian_filter(solid.astype(np.float32), 0.75 * max(1, a.shape[1] // 128))
    a[..., 3] = np.clip((soft - 0.35) / 0.3, 0, 1).__mul__(255).round().astype(np.uint8)
    a[..., 3][solid & (soft > 0.9)] = 255
    # colour under clear texels: nearest solid colour
    idx = ndi.distance_transform_edt(~solid, return_distances=False, return_indices=True)
    rgb = a[..., :3][idx[0], idx[1]]; a[..., :3] = np.where(solid[..., None], a[..., :3], rgb)
    Image.fromarray(a, "RGBA").save(path)
    return float((a[..., 3] == 255).mean())

def main():
    folders = sys.argv[1:] or [os.path.join(WT, "mod", "assets", n) for n in ("textures", "textures_v3")]
    for f in folders:
        for n in OPAQUE:
            p = os.path.join(f, n + ".png")
            if os.path.exists(p): print(f, n, "opaque %.3f" % make_opaque(p))
if __name__ == "__main__": main()
