r"""Find fringes the upscaling added: pixels of a pack texture that are lighter (or darker) than anything the original has nearby, next to a hard edge.
  python tools/c47_tex_fringe.py [PACK_FOLDER] [--all]      default: mod/assets/textures; prints the textures with a visible light fringe, worst first
Lanczos and unsharp overshoot on both sides of an edge: a white line round black letters, a dark line inside them. The original can't have that colour there, so
the measure is: how far a pixel lies outside the lowest / highest value of the original's 3 x 3 texels around it, only where those texels span EDGE levels or more
and the light side is an area at least 3 texels wide (letters on paper). A light line of 1 or 2 texels (mortar, a door's rim) that Real-ESRGAN draws thinner and
brighter is another thing and is not counted: seen on the first list, 2026-12-24.
Per texture: `light` = share (%) of the edge pixels that are > OVER levels too light, `white` = how far the worst 1 % of them go, `dark` = the same share, too dark."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
EDGE, OVER, WORST = 80, 16, 8.0            # WORST: the light share from which a texture is listed (square pixels and plain stretches measure 0)

def envelope(orig, size):
    """(lowest, highest) value per channel of the original's 3 x 3 texels round each pixel of `size`, blended between texels like the picture itself."""
    a = np.asarray(orig.convert("RGB")); out = []
    for f in (ndi.minimum_filter, ndi.maximum_filter):
        m = Image.fromarray(f(a, size=(3, 3, 1), mode="nearest")); out.append(np.asarray(m.resize(size, Image.BILINEAR)).astype(np.float32))
    return out

def measure(orig, pack):
    """-> dict(light, dark, white, edge) or None when the texture has no hard edge."""
    lo, hi = envelope(orig, pack.size); lum = np.array([.299, .587, .114], np.float32)
    p = np.asarray(pack.convert("RGB")).astype(np.float32) @ lum; lo, hi = lo @ lum, hi @ lum
    g = np.asarray(orig.convert("RGB")).astype(np.float32) @ lum
    wide = Image.fromarray(ndi.maximum_filter(ndi.grey_opening(g, size=(3, 3), mode="nearest"), size=(3, 3), mode="nearest").astype(np.float32))
    e = (hi - lo >= EDGE) & (np.asarray(wide.resize(pack.size, Image.BILINEAR)) >= hi - 20)
    if "A" in orig.getbands(): e &= np.asarray(orig.getchannel("A").resize(pack.size, Image.NEAREST)) >= 250
    if e.mean() < 0.005: return None
    up, down = (p - hi)[e], (lo - p)[e]
    return dict(light=float((up > OVER).mean() * 100), dark=float((down > OVER).mean() * 100), white=float(np.percentile(up, 99)), edge=float(e.mean() * 100))

def main(a):
    folder = next((x for x in a if not x.startswith("--")), None) or os.path.join(os.path.dirname(HERE), "mod", "assets", "textures"); rows = []
    for f in sorted(os.listdir(folder)):
        s = os.path.join(U.SRC, f)
        if not f.lower().endswith(".png") or not os.path.exists(s): continue
        with Image.open(s) as o, Image.open(os.path.join(folder, f)) as p: r = measure(o, p)
        if r: rows.append((r["light"], f[:-4], r))
    rows.sort(reverse=True); bad = [r for r in rows if r[0] >= WORST]
    print("%d textures with hard edges in %s, %d with a light fringe (>= %g %% of the edge pixels)" % (len(rows), folder, len(bad), WORST))
    for _, n, r in rows if "--all" in a else bad: print("%-34s light %5.1f %%  up to +%3.0f   dark %5.1f %%   edges %4.1f %% of the picture" % (n, r["light"], r["white"], r["dark"], r["edge"]))

if __name__ == "__main__": main(sys.argv[1:])
