"""Render a weapon .glb side-on and style it as a C47 green HUD icon (166x64).

python render_icon.py MODEL.glb OUT.png [--flip-x] [--flip-y] [--roll DEG] [--exclude REGEX] [--raw RAW.png]
  --exclude  skip meshes whose material/geometry name matches (e.g. silencer parts)
Style is learned from the original icons in HiRes/Inventory Icons/original.
"""
import argparse, os, re
import numpy as np
import trimesh
from PIL import Image, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ICONS = os.path.join(ROOT, "source-art", "HiRes", "Inventory Icons")

def load_tris(path, exclude):
    sc = trimesh.load(path, force="scene")
    tris, uvs, texs, cols, names = [], [], [], [], []
    for node in sc.graph.nodes_geometry:
        T, gname = sc.graph[node]
        g = sc.geometry[gname]
        mat = getattr(g.visual, "material", None)
        mname = getattr(mat, "name", "") or ""
        if exclude and (re.search(exclude, mname, re.I) or re.search(exclude, gname, re.I)):
            continue
        v = trimesh.transform_points(g.vertices, T)
        f = g.faces
        img = None; uv = None
        if isinstance(g.visual, trimesh.visual.TextureVisuals) and g.visual.uv is not None:
            uv = np.asarray(g.visual.uv)
            im = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
            if im is not None:
                img = np.asarray(im.convert("RGB"), np.float32) / 255.0
        base = np.array([0.7, 0.7, 0.7])
        if mat is not None and getattr(mat, "baseColorFactor", None) is not None:
            base = np.asarray(mat.baseColorFactor[:3], np.float32) / (255.0 if np.max(mat.baseColorFactor) > 1 else 1.0)
        for tri in f:
            tris.append(v[tri]); uvs.append(uv[tri] if uv is not None else None)
            texs.append(img); cols.append(base); names.append(gname + " " + mname)
        print("mesh %-22s %-32s %5d tris" % (gname, mname, len(f)))
    return tris, uvs, texs, cols, names

def render(tris, uvs, texs, cols, W, flip_x, flip_y, roll, align=None):
    P = np.concatenate(tris)
    c = P.mean(0)
    # principal axes: longest = screen x, second = screen y, smallest = depth
    A = np.concatenate(align) if align else P
    u, s, vt = np.linalg.svd(A - A.mean(0), full_matrices=False)
    if np.linalg.det(vt) < 0: vt[2] *= -1      # keep a proper rotation (no mirror)
    ax = vt
    if roll:
        r = np.radians(roll); R = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
        ax = R @ ax
    sx = -1 if flip_x else 1; sy = -1 if flip_y else 1
    def proj(p): q = (p - c) @ ax.T; return np.stack([q[:, 0] * sx, q[:, 1] * sy, q[:, 2]], 1)
    Q = proj(P)
    mn, mx = Q[:, :2].min(0), Q[:, :2].max(0)
    scale = (W - 20) / (mx[0] - mn[0]); H = int((mx[1] - mn[1]) * scale) + 20
    rgb = np.zeros((H, W, 3), np.float32); zb = np.full((H, W), -1e9, np.float32); mask = np.zeros((H, W), bool)
    light = np.array([0.35, 0.75, 0.55]); light /= np.linalg.norm(light)
    for tri, uv, tex, col in zip(tris, uvs, texs, cols):
        q = proj(tri)
        x = (q[:, 0] - mn[0]) * scale + 10; y = H - ((q[:, 1] - mn[1]) * scale + 10); z = q[:, 2]
        n = np.cross(q[1] - q[0], q[2] - q[0]); nn = np.linalg.norm(n)
        if nn == 0: continue
        n = n / nn
        if n[2] < 0: n = -n                      # two-sided
        shade = 0.35 + 0.65 * max(0.0, float(n @ light))
        x0, x1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max())))
        y0, y1 = int(max(0, np.floor(y.min()))), int(min(H - 1, np.ceil(y.max())))
        if x1 < x0 or y1 < y0: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9: continue
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any(): continue
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (zz > sub)
        if not upd.any(): continue
        if tex is not None and uv is not None:
            tu = (w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0]) % 1.0
            tv = (w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1]) % 1.0
            th, tw = tex.shape[:2]
            color = tex[((1 - tv) * (th - 1)).astype(int), (tu * (tw - 1)).astype(int)]
        else:
            color = np.broadcast_to(col, upd.shape + (3,))
        sub[upd] = zz[upd]
        rgb[y0:y1 + 1, x0:x1 + 1][upd] = color[upd] * shade
        mask[y0:y1 + 1, x0:x1 + 1][upd] = True
    return rgb, mask

def style_lut():
    """Map luminance -> icon green, learned from gun pixels of the original icons."""
    frame = np.asarray(Image.open(os.path.join(ICONS, "frame_empty.png")).convert("RGB"), np.float32)
    samples = []
    for n in ("Beretta92", "Hardballer", "DesertEagle", "Beretta92Silenced"):
        im = np.asarray(Image.open(os.path.join(ICONS, "original", "Weapons_Monitor_%s.png" % n)).convert("RGB"), np.float32)
        gun = np.abs(im - frame).max(2) > 30
        samples.append(im[gun])
    s = np.concatenate(samples)
    lum = s @ [0.3, 0.59, 0.11]
    order = np.argsort(lum); s = s[order]; lum = lum[order]
    qs = np.linspace(0, len(s) - 1, 256).astype(int)
    # smooth LUT
    lut = np.array([s[max(0, i - 20):i + 21].mean(0) for i in qs])
    return lut

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("glb"); ap.add_argument("out")
    ap.add_argument("--flip-x", action="store_true"); ap.add_argument("--flip-y", action="store_true")
    ap.add_argument("--roll", type=float, default=0); ap.add_argument("--exclude", default="")
    ap.add_argument("--raw"); ap.add_argument("--box", default="10,9,118,48",
                    help="x0,y0,x1,y1 area in the 166x64 icon to fit the gun into")
    ap.add_argument("--dark-detail", type=float, default=0.0, help="size (in output px) of dark-feature thickening, e.g. 0.8")
    ap.add_argument("--dark-mix", type=float, default=0.6)
    ap.add_argument("--align", default="", help="mesh name regex whose long axis is made horizontal (e.g. the slide)")
    a = ap.parse_args()
    if a.glb.lower().endswith(".png"):
        # pre-rendered RGBA (e.g. from blender_render_weapon.py)
        im = np.asarray(Image.open(a.glb).convert("RGBA"), np.float32) / 255.0
        rgb, mask = im[..., :3], im[..., 3] > 0.5
    else:
        tris, uvs, texs, cols, names = load_tris(a.glb, a.exclude)
        align = [t for t, n in zip(tris, names) if a.align and re.search(a.align, n, re.I)] or None
        rgb, mask = render(tris, uvs, texs, cols, 1600, a.flip_x, a.flip_y, a.roll, align)
    if a.raw:
        Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).save(a.raw)
    # crop to gun, fit into box keeping aspect
    ys, xs = np.where(mask); rgb = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    bx0, by0, bx1, by1 = map(int, a.box.split(","))
    k = min((bx1 - bx0) / rgb.shape[1], (by1 - by0) / rgb.shape[0])
    w, h = max(1, round(rgb.shape[1] * k)), max(1, round(rgb.shape[0] * k))
    lum = (rgb @ [0.3, 0.59, 0.11])
    # stretch contrast, then a touch of sharpening after downscale
    lo, hi = np.percentile(lum[mask], [2, 98]); lum = np.clip((lum - lo) / max(1e-6, hi - lo), 0, 1)
    L8 = Image.fromarray((lum * 255).astype(np.uint8))
    if a.dark_detail:
        # thicken small dark features (engraved insignia, screws) so they survive the downscale
        sz = max(3, int(round(rgb.shape[1] / w * a.dark_detail)) | 1)
        er = np.asarray(L8.filter(ImageFilter.MinFilter(sz)), np.float32)
        L8 = Image.fromarray((np.asarray(L8, np.float32) * (1 - a.dark_mix) + er * a.dark_mix).astype(np.uint8))
    L = L8.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 80, 2))
    A = Image.fromarray((mask * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    lut = style_lut()
    g = lut[np.asarray(L)]
    alpha = np.asarray(A, np.float32)[..., None] / 255.0
    frame = np.asarray(Image.open(os.path.join(ICONS, "frame_empty.png")).convert("RGBA"), np.float32)
    out = frame.copy()
    ox, oy = bx0 + ((bx1 - bx0) - w) // 2, by0 + ((by1 - by0) - h) // 2
    # soft dark drop shadow like the originals
    sh = Image.fromarray((alpha[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    sh = np.asarray(sh, np.float32)[..., None] / 255.0 * 0.6
    sx, sy = ox + 2, oy + 2
    out[sy:sy + h, sx:sx + w, :3] *= (1 - sh)
    reg = out[oy:oy + h, ox:ox + w, :3]
    out[oy:oy + h, ox:ox + w, :3] = reg * (1 - alpha) + g * alpha
    out[..., 3] = frame[..., 3]
    Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA").save(a.out)
    print("saved", a.out, "gun %dx%d at %d,%d" % (w, h, ox, oy))

if __name__ == "__main__":
    main()
