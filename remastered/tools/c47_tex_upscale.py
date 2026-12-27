r"""Reproducible, resumable texture upscale pipeline -> mod/assets/textures_v2 (git-ignored: upscaled game data).

  python tools/c47_tex_upscale.py classify            read the extract manifest, write classes.json (class + model per texture)
  python tools/c47_tex_upscale.py run [--limit N] [--batch N] [--only PATTERN] [--force]
                                                      upscale pending textures in batches of N (default 120); resumable via
                                                      done.json (a texture is done once it has a status); stops cleanly on STOP file
  python tools/c47_tex_upscale.py status              counts per class / status
  python tools/c47_tex_upscale.py fixalpha [FOLDER]   rebuild alpha channels without Lanczos ringing (the canopy 'white outline'), then dilate
  python tools/c47_tex_upscale.py dilate [FOLDER]     alpha-fringe fix on every RGBA PNG of a pack folder (default textures_v2); new runs do it themselves

Inputs : source-art/textures/original_all/<name>.png + manifest.json   (tools/c47_tex_extract.py)
Work   : source-art/textures/v2_work/{classes.json, done.json, tmp/}
Output : mod/assets/textures_v2/<name>.png       (what c47_textures.py --pack v2 copies into mod/assets/textures)
Tool   : J:\Tools\realesrgan\realesrgan-ncnn-vulkan.exe (Real-ESRGAN, ncnn/Vulkan). Runs at idle CPU priority in 128 px tiles and
         waits while tools/test-results/ship.lock of the main checkout exists (the GPU is shared with the game tests).

Classes and what is done for them (see CLASS_MODEL):
  keep      tiny (<= 16 px side) or <= 4 colour textures, and lightmaps: no output (the hook falls back to the original)
  photo     skin / cloth / metal / gun / wall photos: realesrgan-x4plus
  flat      painted / low-colour (<= 64 colours) surfaces: realesrgan-x4plus-anime
  ui        HUD icons, map symbols, text, numbers: realesr-animevideov3 x4 (<= 2 colour images: nearest x4, pixel exact)
  tiling    wall / floor / ground textures whose edges wrap (manifest tile_score): wrap-padded, upscaled, cropped (no seams)
  sprite    alpha textures: RGB upscaled after bleeding the opaque colour into the transparent area, alpha upscaled
            separately (Lanczos); smoke / fire / caustic frames use the same path
Every result is checked against the original: the alpha-weighted mean colour of the output shrunk back to the original size must be within
MAX_SHIFT (per channel, 0..255) or the next model in the fallback chain is tried (last resort: Lanczos + mild unsharp). Small shifts
are corrected by adding the mean difference. Output size is capped at 2048 on the long side.
"""
import json, os, re, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageFilter

ROOT = r"J:\GameDev\C47"
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "source-art", "textures", "original_all")
WORK = os.path.join(ROOT, "source-art", "textures", "v2_work")
OUT = os.path.join(WT, "mod", "assets", "textures_v2")
EXE = r"J:\Tools\realesrgan\realesrgan-ncnn-vulkan.exe"; MODELS = r"J:\Tools\realesrgan\models"
LOCK = os.path.join(ROOT, "tools", "test-results", "ship.lock")
MAX_SHIFT = 10.0; CAP = 2048

UI_RE = re.compile(r"mapsymbol|ingamemap|hud|icon|font|number|overlay|menu|button|cursor|logo|digit|crosshair|_map|laptop|screen|letter|text", re.I)
EFFECT_RE = re.compile(r"#\d+$|smoke|fire_|caustic|glow|bloodburst|spark|flare|steam|splash|streak", re.I)
IGNORE_RE = re.compile(r"lightmap|^lm_|shadowmap", re.I)
# class -> fallback chain of methods
CLASS_MODEL = {"photo": ["realesrgan-x4plus", "realesrgan-x4plus-anime", "lanczos"],
               "flat": ["realesrgan-x4plus-anime", "realesr-animevideov3", "lanczos"],
               "ui": ["realesr-animevideov3", "realesrgan-x4plus-anime", "lanczos"],
               "tiling": None, "sprite": None}    # tiling / sprite choose photo or flat chain by colour count

def classify(name, m):
    w, h, nc = m["w"], m["h"], m["n_colors"]
    if IGNORE_RE.search(name): return "keep", "lightmap name"
    if min(w, h) <= 16 and max(w, h) <= 32 or 0 <= nc <= 4: return "keep", "tiny / few colours"
    if 0 <= nc <= 2 and UI_RE.search(name): return "ui", "nearest"
    if m["alpha"] or EFFECT_RE.search(name): return "sprite", "alpha / effect frame"
    if UI_RE.search(name): return "ui", "name"
    if m["tile_score"] >= 0.9 and w >= 32 and h >= 32 and not m["alpha"]: return "tiling", "tile_score %.2f" % m["tile_score"]
    if 0 <= nc <= 64: return "flat", "%d colours" % nc
    return "photo", "default"

BOOST_KEEP = 0.3
BOOST_KEEP_OVER = {"Wall_56": 0.5}      # the brick wall turns into planks / pallets at 0.3 (checked in game): keep more of the original
FORCE = {}          # name -> [methods] overriding the class chain (used by c47_tex_apply_labels.py); extra methods: nearest, gentle (x4plus blended 50% with Lanczos)

def chain_for(n, cls_info, man):
    return FORCE[n] if n in FORCE else chain(cls_info[n]["cls"], man[n])

def chain(cls, m):
    if cls in ("tiling", "sprite"):
        return CLASS_MODEL["flat"] if 0 <= m["n_colors"] <= 64 else CLASS_MODEL["photo"]
    return CLASS_MODEL[cls]

def jload(p, d):
    try: return json.load(open(p))
    except Exception: return d

def jsave(p, o):
    t = p + ".tmp"; json.dump(o, open(t, "w"), indent=0); os.replace(t, p)

def cmd_classify():
    man = json.load(open(os.path.join(SRC, "manifest.json"))); os.makedirs(WORK, exist_ok=True)
    cl = {}
    for n, m in man.items():
        c, why = classify(n, m); cl[n] = dict(cls=c, why=why, w=m["w"], h=m["h"], alpha=m["alpha"])
    jsave(os.path.join(WORK, "classes.json"), cl)
    import collections
    print(collections.Counter(v["cls"] for v in cl.values()))

# ------------------------------------------------------------------ image helpers
def bleed(rgb, a, iters=12, thr=1):
    """Fill pixels with alpha < thr with the colour of neighbouring pixels (alpha >= thr) so the resampler has no fringes."""
    rgb = rgb.astype(np.float32).copy(); known = a >= thr
    for _ in range(iters):
        if known.all(): break
        acc = np.zeros_like(rgb); cnt = np.zeros(a.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            k = np.roll(known, (dy, dx), (0, 1)); v = np.roll(rgb, (dy, dx), (0, 1))
            acc += v * k[..., None]; cnt += k
        fill = (~known) & (cnt > 0)
        rgb[fill] = acc[fill] / cnt[fill][:, None]; known = known | fill
    return np.clip(rgb, 0, 255).astype(np.uint8)

def alpha_up(al, size):
    """Upscale an alpha channel (L image or array) to `size` WITHOUT ringing. Lanczos / bicubic have negative lobes: on a cut-out mask they dip below
    255 just inside the edge, and that thin semi-transparent line lets the bright sky show through as a light contour round every leaf cluster
    (the 'white outline' on the jungle canopy, C4_Treetop_04). Bilinear is monotone; a binary source (<= 2 alpha values: 1-bit cut-outs, the
    game's usual alpha) is then re-sharpened with a smoothstep round 0.5 so the edge stays crisp but anti-aliased."""
    im = al if isinstance(al, Image.Image) else Image.fromarray(al)
    a = np.asarray(im)
    up = np.asarray(im.resize(size, Image.BILINEAR)).astype(np.float32) / 255.0
    if len(np.unique(a)) <= 2:
        lo, hi = np.unique(a)[0] / 255.0, np.unique(a)[-1] / 255.0
        t = np.clip((up - lo) / max(hi - lo, 1e-3), 0, 1); t = np.clip((t - 0.35) / 0.3, 0, 1); t = t * t * (3 - 2 * t)
        up = lo + t * (hi - lo)
    return Image.fromarray((np.clip(up, 0, 1) * 255 + 0.5).astype(np.uint8), "L")

def cmd_fixalpha(folder):
    """Rebuild the alpha channel of every alpha texture in a pack folder from the extracted original with alpha_up (RGB kept), then dilate."""
    man = json.load(open(os.path.join(SRC, "manifest.json"))); n = 0
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".png") or f[:-4] not in man or not man[f[:-4]]["alpha"]: continue
        p = os.path.join(folder, f); im = Image.open(p).convert("RGBA")
        o = Image.open(os.path.join(SRC, f)).convert("RGBA")
        if im.size[0] * o.size[1] != im.size[1] * o.size[0]: continue
        a = alpha_up(o.split()[3], im.size); im = Image.merge("RGBA", (*im.split()[:3], a)); im, _ = dilate_rgba(im); im.save(p); n += 1
    print("fixalpha: %d alpha textures rebuilt in %s" % (n, folder))

def dilate_rgba(img, thr=128, iters=24):
    """Alpha-fringe fix: the colour of every texel with alpha < thr (fully AND partly transparent edge texels) is replaced by the nearest
    solid (alpha >= thr) colour, up to `iters` px away; alpha is untouched. Filtering / mip-mapping (TextureFilter, TextureFilterAll,
    trilinear + aniso) blends neighbouring texels' RGB regardless of alpha, so a white or dark halo under the edge shows as an outline
    round leaves / sprites. Returns (image, changed)."""
    a = np.asarray(img.convert("RGBA")); al = a[..., 3]
    if al.min() >= thr or al.max() < thr: return img, False
    if ((al >= 8) & (al < 248)).mean() > 0.35: return img, False        # soft sprites (smoke, clouds, glows): their colour under low alpha is content
    out = bleed(a[..., :3], al, iters, thr)
    new = a.copy(); m = al < thr; new[m, :3] = out[m]
    return Image.fromarray(new, "RGBA"), bool((new != a).any())

def cmd_dilate(folder):
    n = ch = 0
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".png"): continue
        p = os.path.join(folder, f); im = Image.open(p)
        if im.mode != "RGBA": continue
        im2, changed = dilate_rgba(im); n += 1
        if changed: im2.save(p); ch += 1
    print("dilate: %d alpha-capable PNGs checked in %s, %d changed" % (n, folder, ch))

def lanczos(img, s):
    return img.resize((img.size[0] * s, img.size[1] * s), Image.LANCZOS)

def mean_shift(orig_rgb, orig_a, out_rgb):
    """Alpha-weighted mean colour of out (shrunk to the original size) minus the original's, per channel."""
    h, w = orig_rgb.shape[:2]
    small = np.asarray(Image.fromarray(out_rgb).resize((w, h), Image.BOX)).astype(np.float32)
    wt = (orig_a.astype(np.float32) / 255.0 + 1e-3)[..., None]
    return (small * wt).sum((0, 1)) / wt.sum() - (orig_rgb.astype(np.float32) * wt).sum((0, 1)) / wt.sum()

# ------------------------------------------------------------------ tool runs
def run_exe(inp, outp, model, scale=4, tile=128):
    args = [EXE, "-i", inp, "-o", outp, "-n", model, "-s", str(scale), "-t", str(tile), "-m", MODELS, "-g", "0", "-j", "1:1:1", "-f", "png"]
    p = subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=0x00000040, text=True)   # IDLE_PRIORITY_CLASS
    if p.returncode != 0: raise RuntimeError("realesrgan failed: " + p.stderr[-300:])

def wait_gpu():
    while os.path.exists(LOCK) and not os.path.exists(os.path.join(WORK, "STOP")):
        print("ship.lock held: waiting", flush=True); time.sleep(60)

def prepare(name, cls, m):
    """-> (padded RGB uint8 array fed to the model, alpha or None, pad px)."""
    im = Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"); a = np.asarray(im)
    rgb, al = a[..., :3], a[..., 3]
    if cls == "sprite" or m["alpha"]: rgb = bleed(rgb, al)
    pad = 0
    if cls == "tiling":
        pad = max(4, min(16, rgb.shape[0] // 4, rgb.shape[1] // 4))
        rgb = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)), mode="wrap")
    return rgb, al, pad

def finish(name, cls, m, rgb_up, al, pad, scale_used, method, cap=CAP):
    """Crop pad, apply alpha, enforce the size cap + the colour check. -> (RGBA image, shift) or None when rejected."""
    orig = np.asarray(Image.open(os.path.join(SRC, name + ".png")).convert("RGBA"))
    H, W = orig.shape[:2]
    if pad: rgb_up = rgb_up[pad * scale_used:rgb_up.shape[0] - pad * scale_used, pad * scale_used:rgb_up.shape[1] - pad * scale_used]
    img = Image.fromarray(rgb_up)
    f = min(1.0, cap / max(img.size))
    if f < 1.0: img = img.resize((max(1, round(img.size[0] * f)), max(1, round(img.size[1] * f))), Image.LANCZOS)
    out = np.asarray(img).astype(np.float32)
    sh = mean_shift(orig[..., :3], orig[..., 3], out.astype(np.uint8))
    if np.abs(sh).max() > (MAX_SHIFT * 6 if method in ("x4plus2", "boost") else MAX_SHIFT): return None, sh      # two passes drift more; the mean shift is removed below
    if np.abs(sh).max() > 1.0: out = np.clip(out - sh, 0, 255)          # remove the small drift
    res = Image.fromarray(out.astype(np.uint8))
    if m["alpha"]:
        a = alpha_up(al, res.size)
        res = Image.merge("RGBA", (*res.split(), a))
        res, _ = dilate_rgba(res)
    return res, sh

def process_chunk(names, cls_info, man, state):
    """Group by first model of the chain, run each group, fall back per texture."""
    todo = {n: 0 for n in names}                           # index in the fallback chain
    tmp = os.path.join(WORK, "tmp"); results = {}
    while todo:
        groups = {}
        for n, k in todo.items():
            ch = chain_for(n, cls_info, man); groups.setdefault(ch[k], []).append(n)
        todo_next = {}
        for method, ns in groups.items():
            shutil.rmtree(tmp, ignore_errors=True); ti, to = os.path.join(tmp, "in"), os.path.join(tmp, "out"); os.makedirs(ti); os.makedirs(to)
            meta = {}
            scale_used = 16 if method in ("x4plus2", "boost") else 4          # x4plus2: two Real-ESRGAN passes (tiny ground textures), capped at 1024
            for i, n in enumerate(ns):
                c = cls_info[n]["cls"]
                try: rgb, al, pad = prepare(n, c, man[n])
                except Exception as e: results[n] = dict(status="error", why="read: %s" % e); continue
                meta[i] = (n, al, pad, rgb)
            if not meta: continue
            if method == "nearest":
                for i, (n, al, pad, rgb) in meta.items():
                    meta[i] = (n, al, pad, np.asarray(Image.fromarray(rgb).resize((rgb.shape[1] * 4, rgb.shape[0] * 4), Image.NEAREST)))
            elif method == "lanczos":
                for i, (n, al, pad, rgb) in meta.items():
                    up = np.asarray(lanczos(Image.fromarray(rgb), 4).filter(ImageFilter.UnsharpMask(1.2, 40, 2)))
                    meta[i] = (n, al, pad, up)
            elif cls_info[ns[0]]["cls"] == "ui" and cls_info[ns[0]]["why"] == "nearest" and False: pass
            else:
                for i, (n, al, pad, rgb) in meta.items(): Image.fromarray(rgb).save(os.path.join(ti, "%06d.png" % i))
                wait_gpu()
                if os.path.exists(os.path.join(WORK, "STOP")): return results, True
                run_exe(ti, to, "realesrgan-x4plus" if method in ("gentle", "x4plus2", "boost") else method)
                if method in ("x4plus2", "boost"):
                    to2 = os.path.join(tmp, "out2"); os.makedirs(to2); run_exe(to, to2, "realesrgan-x4plus"); to = to2
                for i in list(meta):
                    n, al, pad, rgb = meta[i]; p = os.path.join(to, "%06d.png" % i)
                    if not os.path.exists(p): results[n] = dict(status="error", why="no output"); del meta[i]; continue
                    up = np.asarray(Image.open(p).convert("RGB"))
                    if method == "gentle":
                        lz = np.asarray(lanczos(Image.fromarray(rgb), 4)).astype(np.float32); up = ((up.astype(np.float32) + lz) / 2).astype(np.uint8)
                    meta[i] = (n, al, pad, up)
            for i, (n, al, pad, up) in meta.items():
                if cls_info[n]["why"] == "nearest" and cls_info[n]["cls"] == "ui":      # <= 2 colours: pixel exact
                    o = Image.open(os.path.join(SRC, n + ".png")).convert("RGBA"); res = o.resize((o.size[0] * 4, o.size[1] * 4), Image.NEAREST); sh = np.zeros(3)
                    method_used = "nearest"
                else:
                    res, sh = finish(n, cls_info[n]["cls"], man[n], up, al, pad, scale_used, method, 1024 if method in ("x4plus2", "boost") else CAP); method_used = method
                if res is None:
                    k = todo[n] + 1
                    if k < len(chain_for(n, cls_info, man)): todo_next[n] = k
                    else: results[n] = dict(status="rejected", why="colour shift %s" % np.round(sh, 1).tolist())
                    continue
                if method == "boost" and res.mode in ("RGB", "RGBA"):      # 30 % plain bicubic original mixed back: pure x4plus2 turns bricks into planks
                    o = Image.open(os.path.join(SRC, n + ".png")).convert(res.mode).resize(res.size, Image.BICUBIC); res = Image.blend(res, o, BOOST_KEEP_OVER.get(n, BOOST_KEEP))
                res.save(os.path.join(OUT, n + ".png"))
                results[n] = dict(status="ok", method=method_used, shift=np.round(sh, 2).tolist(), size=list(res.size), tries=todo[n] + 1)
        todo = todo_next
    shutil.rmtree(tmp, ignore_errors=True)
    return results, False

def cmd_run(args):
    def opt(n, d): return args[args.index(n) + 1] if n in args else d
    batch = int(opt("--batch", 120)); limit = int(opt("--limit", 10 ** 9)); pat = re.compile(opt("--only", ".")); force = "--force" in args
    man = json.load(open(os.path.join(SRC, "manifest.json")))
    cls_p = os.path.join(WORK, "classes.json")
    if not os.path.exists(cls_p): cmd_classify()
    cls_info = json.load(open(cls_p)); done_p = os.path.join(WORK, "done.json"); done = jload(done_p, {})
    os.makedirs(OUT, exist_ok=True)
    for n, c in cls_info.items():
        if c["cls"] == "keep" and n not in done: done[n] = dict(status="keep", why=c["why"])
    # biggest first would stall the GPU on single files; order by size so batches have similar cost
    pend = [n for n, c in sorted(cls_info.items(), key=lambda kv: (kv[1]["w"] * kv[1]["h"], kv[0])) if (force or n not in done) and pat.search(n)][:limit]
    print("%d pending of %d" % (len(pend), len(cls_info)), flush=True)
    t0 = time.time(); nd = 0
    for i in range(0, len(pend), batch):
        names = pend[i:i + batch]
        res, stopped = process_chunk(names, cls_info, man, done)
        done.update(res); jsave(done_p, done); nd += len(res)
        print("%d/%d done (%.0fs) last %s" % (min(i + batch, len(pend)), len(pend), time.time() - t0, names[-1]), flush=True)
        if stopped: print("STOP file: halted"); break

def cmd_status():
    import collections
    cl = json.load(open(os.path.join(WORK, "classes.json"))); done = jload(os.path.join(WORK, "done.json"), {})
    print("textures", len(cl), "done", len(done)); print(collections.Counter(d["status"] for d in done.values()))
    print(collections.Counter((cl[n]["cls"], d["status"]) for n, d in done.items()))

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "classify": cmd_classify()
    elif c == "run": cmd_run(sys.argv[2:])
    elif c == "status": cmd_status()
    elif c == "fixalpha": cmd_fixalpha(sys.argv[2] if len(sys.argv) > 2 else OUT)
    elif c == "dilate": cmd_dilate(sys.argv[2] if len(sys.argv) > 2 else OUT)
    else: print(__doc__)
