r"""Pick the UNCERTAIN textures and generate review candidates for tools/texture_review/ (offline; images stay git-ignored).

  python tools/c47_tex_candidates.py rank [--n 150]      rank every texture by uncertainty; the first N go to the review queue
  python tools/c47_tex_candidates.py extend [--n 100]    add the next N of the ranking to the queue (existing ids / labels stay)
  python tools/c47_tex_candidates.py make [--limit N]    generate the candidate images of queued textures that lack them (resumable)

Folder: source-art/textures/review/   ranking.json (all textures, best-first), queue.json (the review order: [{id, name, score, why}]),
        <id>/{original,x4plus,anime,animevideo,lanczos,owner,v2}.png  at one common display size (4x the source, long side <= 1024)
        original = nearest-neighbour zoom of the extracted source. x4plus / anime / animevideo = realesrgan-x4plus / -x4plus-anime /
        realesr-animevideov3 (x4); lanczos = Lanczos + unsharp. owner = the owner's Upscayl file, v2 = the first pipeline's pack file (when present).
        Alpha is kept (Lanczos alpha), colour bled into transparent pixels before the models.
Uncertainty score (higher = review first), see score_of():
  disagree  1 - SSIM between the owner's Upscayl and the v2 result (after resizing to one size; missing owner file: neutral 0.35)  x 4
  tiny      source <= 64x64 +1.0 (<= 32x32 +1.5)           low contrast (luma std < 25) +0.8           alpha sprite +0.7
  name hints: text / sign / number / map symbol / letter +1.2; face / head / skin / nude +1.0; laptop / screen / logo +0.8
  effect / smoke / fire / caustic frames -1.5 (they are blurry by nature)
  textures of class `keep` and animation frames after the first (#2, #3, ... of one sequence) are left out of the ranking.
"""
import json, os, re, shutil, sys
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47_tex_upscale as U
import c47_tex_compare as C

REV = os.path.join(U.ROOT, "source-art", "textures", "review")
MODELS = [("x4plus", "realesrgan-x4plus"), ("anime", "realesrgan-x4plus-anime"), ("animevideo", "realesr-animevideov3")]
CAP = 1024
TEXT_RE = re.compile(r"text|sign|number|mapsymbol|letter|ingamemap|label|poster|newspaper|paper|note|book|menu|card|document|scrib", re.I)
FACE_RE = re.compile(r"face|head|skin|nude|hand(?!le)|beard", re.I)
SCREEN_RE = re.compile(r"laptop|screen|logo|monitor|tv_", re.I)
FRAME_RE = re.compile(r"^(.*)#(\d+)$")

def jload(p, d):
    try: return json.load(open(p))
    except Exception: return d

def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + ".tmp"; json.dump(o, open(t, "w"), indent=0); os.replace(t, p)

def ssim(a, b):
    """Mean SSIM of two equal-size luma float arrays (box window 7)."""
    def blur(x, r=3):
        p = np.pad(x.astype(np.float64), r + 1, mode="edge"); c = p.cumsum(0).cumsum(1); k = 2 * r + 1
        c = np.pad(c, ((1, 0), (1, 0))); H, W = x.shape
        return (c[k:k + H, k:k + W] - c[:H, k:k + W] - c[k:k + H, :W] + c[:H, :W])[:H, :W] / (k * k)
    c1, c2 = 6.5025, 58.5225
    ma, mb = blur(a), blur(b); va = blur(a * a) - ma * ma; vb = blur(b * b) - mb * mb; cab = blur(a * b) - ma * mb
    return float((((2 * ma * mb + c1) * (2 * cab + c2)) / ((ma * ma + mb * mb + c1) * (va + vb + c2))).mean())

def display_size(w, h):
    f = min(4.0, CAP / max(w, h)); return max(1, round(w * f)), max(1, round(h * f))

def score_of(name, m, cls, own, v2p):
    why = []; s = 0.0
    if own and os.path.exists(v2p):
        sz = display_size(m["w"], m["h"])
        a = np.asarray(Image.open(own).convert("L").resize(sz, Image.LANCZOS), np.float32); b = np.asarray(Image.open(v2p).convert("L").resize(sz, Image.LANCZOS), np.float32)
        d = 1 - ssim(a, b)
    else: d = 0.35
    s += 4 * d; why.append("disagree %.2f%s" % (d, "" if own else " (no owner file)"))
    if m["w"] * m["h"] <= 32 * 32: s += 1.5; why.append("tiny")
    elif m["w"] * m["h"] <= 64 * 64: s += 1.0; why.append("small")
    g = np.asarray(Image.open(os.path.join(U.SRC, name + ".png")).convert("L"), np.float32)
    if g.std() < 25: s += 0.8; why.append("low contrast")
    if m["alpha"]: s += 0.7; why.append("alpha")
    if TEXT_RE.search(name): s += 1.2; why.append("text/sign name")
    if FACE_RE.search(name): s += 1.0; why.append("face/skin name")
    if SCREEN_RE.search(name): s += 0.8; why.append("screen/logo name")
    if U.EFFECT_RE.search(name): s -= 1.5; why.append("effect frame (-1.5)")
    return round(s, 3), ", ".join(why)

def cmd_rank():
    man = json.load(open(os.path.join(U.SRC, "manifest.json"))); cls = json.load(open(os.path.join(U.WORK, "classes.json")))
    own = C.owner_files(); rk = []; seen_seq = set()
    for n in sorted(man):
        if cls[n]["cls"] == "keep": continue
        mm = FRAME_RE.match(n)
        if mm:
            if mm.group(1) in seen_seq: continue
            seen_seq.add(mm.group(1))
        v2p = os.path.join(U.OUT, n + ".png")
        if not os.path.exists(v2p): continue
        sc, why = score_of(n, man[n], cls[n]["cls"], own.get(n.lower()), v2p); rk.append(dict(name=n, score=sc, why=why, cls=cls[n]["cls"]))
    rk.sort(key=lambda r: -r["score"]); jsave(os.path.join(REV, "ranking.json"), rk)
    print("ranked %d textures; top: %s" % (len(rk), [(r["name"], r["score"]) for r in rk[:5]]))

def cmd_queue(n, fresh):
    rk = jload(os.path.join(REV, "ranking.json"), None)
    if rk is None: cmd_rank(); rk = jload(os.path.join(REV, "ranking.json"), [])
    qp = os.path.join(REV, "queue.json"); q = [] if fresh else jload(qp, [])
    have = {e["name"] for e in q}; nxt = max([int(e["id"][1:]) for e in q] + [0])
    add = [r for r in rk if r["name"] not in have][:n]
    for r in add: nxt += 1; q.append(dict(id="t%04d" % nxt, name=r["name"], score=r["score"], why=r["why"], cls=r["cls"]))
    jsave(qp, q); print("queue now %d textures (+%d)" % (len(q), len(add)))

def save_rgba(rgb, al, size, path):
    im = Image.fromarray(np.ascontiguousarray(rgb[..., :3]))
    if im.size != size: im = im.resize(size, Image.LANCZOS)
    if al is not None: im = Image.merge("RGBA", (*im.split(), U.alpha_up(al, size)))
    im.save(path)

def cmd_make(limit):
    man = json.load(open(os.path.join(U.SRC, "manifest.json"))); q = jload(os.path.join(REV, "queue.json"), []); own = C.owner_files()
    todo = [e for e in q if not os.path.exists(os.path.join(REV, e["id"], "done"))][:limit]
    print("%d textures need candidates" % len(todo), flush=True)
    if not todo: return
    ti = os.path.join(REV, "_in"); shutil.rmtree(ti, ignore_errors=True); os.makedirs(ti)
    meta = {}
    for e in todo:
        n = e["name"]; m = man[n]; img = Image.open(os.path.join(U.SRC, n + ".png")).convert("RGBA"); a = np.asarray(img)
        al = Image.fromarray(a[..., 3]) if m["alpha"] else None
        rgb = U.bleed(a[..., :3], a[..., 3]) if m["alpha"] else a[..., :3]
        meta[e["id"]] = (n, rgb, al, display_size(*img.size)); os.makedirs(os.path.join(REV, e["id"]), exist_ok=True)
        Image.fromarray(rgb).save(os.path.join(ti, e["id"] + ".png"))
        sz = meta[e["id"]][3]; zoom = img.resize(sz, Image.NEAREST); zoom.save(os.path.join(REV, e["id"], "original.png"))
        lz = Image.fromarray(rgb).resize(sz, Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 40, 2))
        save_rgba(np.asarray(lz), al, sz, os.path.join(REV, e["id"], "lanczos.png"))
        for tag, p in (("owner", own.get(n.lower())), ("v2", os.path.join(U.OUT, n + ".png"))):
            if p and os.path.exists(p):
                im = Image.open(p).convert("RGBA")
                if im.size[0] * img.size[1] == im.size[1] * img.size[0]: im.resize(sz, Image.LANCZOS).save(os.path.join(REV, e["id"], tag + ".png"))
    for tag, model in MODELS:
        to = os.path.join(REV, "_out_" + tag); shutil.rmtree(to, ignore_errors=True); os.makedirs(to)
        U.wait_gpu(); U.run_exe(ti, to, model)
        for i, (n, rgb, al, sz) in meta.items():
            p = os.path.join(to, i + ".png")
            if os.path.exists(p): save_rgba(np.asarray(Image.open(p).convert("RGB")), al, sz, os.path.join(REV, i, tag + ".png"))
        shutil.rmtree(to, ignore_errors=True); print("model", tag, "done", flush=True)
    shutil.rmtree(ti, ignore_errors=True)
    for i in meta: open(os.path.join(REV, i, "done"), "w").write("1")

if __name__ == "__main__":
    a = sys.argv[1:]; c = a[0] if a else ""
    def opt(k, d): return int(a[a.index(k) + 1]) if k in a else d
    if c == "rank": cmd_rank(); cmd_queue(opt("--n", 150), not os.path.exists(os.path.join(REV, "queue.json")))
    elif c == "extend": cmd_queue(opt("--n", 100), False)
    elif c == "make": cmd_make(opt("--limit", 10 ** 9))
    else: print(__doc__)
