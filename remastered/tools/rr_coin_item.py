"""Remastered and Restored: the coin as a real item, sold in the laptop shop (feature `coin`; c47menu coin.rs throws it).

Owner, 2026-12-25: "let's add the coin the laptop shop, it's unlimited in game". Bought once, 47 carries ONE item called
"Coin" and throws as many as he likes (coin.rs only asks whether the item is in his inventory). It is an item like the
compass, so the shop, the item menu, the saves and the loadout the profile remembers all treat it by the game's rules.

Everything the player sees or hears of it is made here, from numbers: the mesh, the texture, the item-menu picture (the
coin drawn over the level's own compass picture's frame) and the sound. Nothing comes from another game.

mission_zip(src, dst, repeat_dir)   the item group "Coin" (a clone of the Compass group: own model, sound, price), its
                                    item-menu button LAST in the list (so no other row moves) with its own picture, and
                                    RRCoinFly, the loose coin coin.rs shows in flight and on the floor.
laptop_zip(src, dst, repeat_dir)    the item group (price, name), the shop bit 0x100 in the equipment mask (the row is
                                    shop_rows.rs's) and the (i) preview group Items/Coin_Hires.
locale(xml)                         the names and the (i) page's text.

python rr_coin_item.py mission|laptop LEVEL.zip OUT.zip
"""
import copy, io, json, math, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
import c47spk as S, c47lvl as L

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
ITEM, LIKE = "Coin", "Compass"
BIT = 0x100                                   # equipment section (0x0080_xxxx): stock uses 1, 4, 8, 0x10 .. 0x80
MASK_INDEX = 3 + 7                            # after "<end ZWINGROUP_StateEquipment>": money x3, then a mask per section
PRICE = 25.0                                  # the item's own; [Coin] Price in c47menu.ini wins in the shop
MODEL, STATE, FLY = "RRCoin_Model", "RRCoin_State", "RRCoinFly"
HIRES = "Coin_Hires"
PICTURE = "Items_Monitor_Coin"
SOUND = "RR_Coin_Land"
SOUND_PARAMS = (85.0, 4.0, 0.0)               # volume, near range m, as the stock hits (Metal_Impact_*: 68-93, 2.5)
R_HAND, R_FLY, R_HIRES = 1.8, 3.0, 13.0       # cm; the flying one is bigger than life, a real coin can't be seen at 9 m
TEXT_LONG, TEXT_SHORT = b"Coin, unlimited", b"Coin"
TEXT_TYPE = b"Ordinary pocket change. Throw one and people go to look where it fell. You never run out."
TEXT_WEIGHT = b"8 grams each"

# ---------------------------------------------------------------- the coin's own model, texture, picture, sound
def _faces(n=256):
    """(front, back) heights 0..1 on an n x n square: rim, bead ring, a "1" / a star."""
    a = (np.arange(n) + 0.5) / n * 2 - 1
    x, y = np.meshgrid(a, a); r = np.hypot(x, y); t = np.arctan2(y, x)
    soft = lambda d, w=0.02: np.clip(0.5 - d / w, 0, 1)                     # d < 0 inside
    rim = soft(0.90 - r) * soft(r - 0.985)
    k = np.round(t / (2 * np.pi) * 40) / 40 * 2 * np.pi
    beads = soft(np.hypot(x - 0.79 * np.cos(k), y - 0.79 * np.sin(k)) - 0.035)
    one = np.maximum(soft(np.maximum(abs(x - 0.03) - 0.10, abs(y) - 0.50)),               # stem, foot, flag
                     np.maximum(soft(np.maximum(abs(x - 0.03) - 0.28, abs(y - 0.44) - 0.07)),
                                soft(np.maximum(abs((x + 0.12) * 0.75 + (y + 0.36) * 0.66) - 0.075,
                                                abs(-(x + 0.12) * 0.66 + (y + 0.36) * 0.75) - 0.20))))
    q = (t + np.pi / 2) % (2 * np.pi / 5) - np.pi / 5                        # five-pointed star, one point up
    p = np.pi / 5 - np.abs(q)                                               # 0 at a point, pi/5 in a notch
    R, rr = 0.60, 0.235
    A = np.array([R, 0.0]); B = rr * np.array([math.cos(math.pi / 5), math.sin(math.pi / 5)])
    n_ = np.array([B[1] - A[1], A[0] - B[0]]); n_ = n_ / np.hypot(*n_)
    star = soft(r * np.cos(p) * n_[0] + r * np.sin(p) * n_[1] - A @ n_)
    base = np.maximum(rim, beads * 0.6)
    return np.maximum(base, one * 0.9), np.maximum(base, star * 0.9)

def _shade(h, light=(-0.5, -0.6, 0.62), depth=7.0):
    gy, gx = np.gradient(h); n = np.dstack([-gx * depth, -gy * depth, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array(light) / np.linalg.norm(light)
    return np.clip((n * l).sum(2), 0, 1)

def texture(n=128):
    """The coin's 2n x n picture: front left, back right; brass."""
    out = []
    for h in _faces(n * 2):
        s = _shade(h); s = 0.42 + 0.62 * s + 0.10 * h
        g = np.random.RandomState(47).normal(0, 0.018, s.shape); s = np.clip(s + g, 0, 1.25)
        rgb = np.clip(np.dstack([s * 214, s * 172, s * 88]), 0, 255).astype(np.uint8)
        out.append(Image.fromarray(rgb, "RGB").resize((n, n), Image.LANCZOS))
    im = Image.new("RGBA", (2 * n, n)); im.paste(out[0], (0, 0)); im.paste(out[1], (n, 0))
    im.putalpha(255)
    return im

def glb(path, radius, segments=24):
    """A flat coin (axis y, middle at 0,0,0) as a .glb for c47_glb."""
    th = radius * 0.075; pos, uv, tri = [], [], []
    ang = [2 * math.pi * k / segments for k in range(segments)]
    for side, u0 in ((1, 0.25), (-1, 0.75)):
        c = len(pos); pos.append((0, side * th, 0)); uv.append((u0, 0.5))
        for a in ang:
            pos.append((radius * math.cos(a), side * th, radius * math.sin(a)))
            uv.append((u0 + side * 0.246 * math.cos(a), 0.5 + 0.492 * math.sin(a)))
        for k in range(segments):
            a, b = c + 1 + k, c + 1 + (k + 1) % segments
            tri.append((c, b, a) if side > 0 else (c, a, b))
    c = len(pos)
    for a in ang + ang[:1]:
        for y in (th, -th): pos.append((radius * math.cos(a), y, radius * math.sin(a))); uv.append((0.25 + 0.235 * math.cos(a), 0.5 + 0.47 * math.sin(a)))
    for k in range(segments):
        i = c + 2 * k; tri += [(i, i + 2, i + 1), (i + 1, i + 2, i + 3)]
    b = io.BytesIO(); texture().save(b, "PNG"); png = b.getvalue()
    parts = [np.array(pos, "<f4").tobytes(), np.array(uv, "<f4").tobytes(), np.array(tri, "<u2").tobytes(), png]
    views, blob = [], b""
    for p in parts:
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(p)}); blob += p + b"\0" * (-len(p) % 4)
    P = np.array(pos)
    js = {"asset": {"version": "2.0", "generator": "rr_coin_item.py"}, "scene": 0, "scenes": [{"nodes": [0]}],
          "nodes": [{"mesh": 0, "name": "Coin"}], "buffers": [{"byteLength": len(blob)}], "bufferViews": views,
          "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": P.min(0).tolist(), "max": P.max(0).tolist()},
                        {"bufferView": 1, "componentType": 5126, "count": len(uv), "type": "VEC2"},
                        {"bufferView": 2, "componentType": 5123, "count": 3 * len(tri), "type": "SCALAR"}],
          "images": [{"bufferView": 3, "mimeType": "image/png", "name": "RR_Coin"}], "textures": [{"source": 0}],
          "materials": [{"name": "RR_Coin", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
          "meshes": [{"name": "Coin", "primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1}, "indices": 2, "material": 0}]}]}
    j = json.dumps(js, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(blob)))
        f.write(struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob)

def picture(frame):
    """The item menu's picture: the coin, seen from a little above, over `frame` (the level's own compass picture, RGBA
    166 x 64) with the compass painted out."""
    a = np.asarray(frame.convert("RGBA")).astype(float).copy()
    x0, x1, y0, y1 = 9, 79, 9, 50                                             # inside the picture's corner marks
    f = np.linspace(0, 1, x1 - x0)[:, None]
    for y in range(y0, y1): a[y, x0:x1, :3] = a[y, x0 - 1, :3] * (1 - f) + a[y, x1, :3] * f
    k = 8; W, H = (x1 - x0) * k, (y1 - y0) * k
    yy, xx = np.mgrid[0:H, 0:W]; cx, cy = 36 * k, 19 * k; rx, ry, th = 17 * k, 14.5 * k, 2.6 * k
    face = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    side = (((xx - cx) / rx) ** 2 + ((yy - cy - th) / ry) ** 2 <= 1) | ((abs(xx - cx) <= rx) & (yy > cy) & (yy < cy + th))
    h = _faces(256)[0]; s = 0.40 + 0.55 * _shade(h) + 0.10 * h
    u = np.clip(((xx - cx) / rx + 1) * 128, 0, 255).astype(int); v = np.clip(((yy - cy) / ry + 1) * 128, 0, 255).astype(int)
    ridge = 0.32 + 0.12 * (np.sin(np.arcsin(np.clip((xx - cx) / rx, -1, 1)) * 40) > 0)
    val = np.where(face, s[v, u], ridge); m = (face | side).astype(float)
    val = np.clip(val, 0, 1); rgb = np.dstack([val ** 1.6 * 200, val * 250, val ** 1.5 * 195])
    sm = lambda z: z.reshape(y1 - y0, k, x1 - x0, k, -1).mean((1, 3))
    M = sm(m); C = sm(rgb * m[..., None]) / np.maximum(M, 1e-6)
    shadow = sm(np.exp(-np.maximum(0, ((xx - cx) / (rx * 1.25)) ** 2 + ((yy - cy - th * 2) / (ry * 1.25)) ** 2 - 0.6) * 3.0))
    reg = a[y0:y1, x0:x1, :3]; reg = reg * (1 - 0.55 * shadow); a[y0:y1, x0:x1, :3] = reg * (1 - M) + C * M
    return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA")

RATE = 22050
def samples():
    """A small coin landing on a hard floor: four bounces, closer and quieter, each a few ringing partials; then it settles."""
    rs = np.random.RandomState(47); n = int(RATE * 0.95); out = np.zeros(n)
    def hit(at, amp, ring, seed):
        m = int(RATE * min(ring * 5, 0.5)); t = np.arange(m) / RATE; s = np.zeros(m); q = np.random.RandomState(seed)
        for f, g, d in ((4310, 1.0, 1.0), (5870, 0.7, 0.8), (7420, 0.55, 0.55), (9150, 0.3, 0.35), (2630, 0.28, 0.5)):
            s += g * np.sin(2 * np.pi * f * (1 + q.uniform(-0.004, 0.004)) * t + q.uniform(0, 6)) * np.exp(-t / (ring * d))
        s += q.normal(0, 0.9, m) * np.exp(-t / 0.0016)                         # the knock itself
        i = int(at * RATE); e = min(n, i + m); out[i:e] += amp * s[:e - i]
    for at, amp, ring in ((0.0, 1.0, 0.075), (0.21, 0.55, 0.06), (0.345, 0.33, 0.05), (0.43, 0.20, 0.04)): hit(at, amp, ring, int(at * 1000) + 1)
    at, gap, amp = 0.49, 0.042, 0.13
    while gap > 0.012 and at < 0.85: hit(at, amp, 0.022, int(at * 1000)); at += gap; gap *= 0.88; amp *= 0.90
    out[-400:] *= np.linspace(1, 0, 400); out *= 0.80 * 32767 / np.abs(out).max()
    return [int(round(v)) for v in out]

def game_wave():
    """The sound as the game's wave: 22050 Hz mono IMA ADPCM (rr_voice)."""
    import rr_voice as V
    data, n = V.adpcm_encode(samples())
    fmt = struct.pack("<HHIIHHHH", 17, 1, RATE, 11100, V.BLOCK, 4, 2, V.PER_BLOCK)
    body = (b"WAVEfmt " + struct.pack("<I", 20) + fmt + b"fact" + struct.pack("<II", 4, n) + b"data" + struct.pack("<I", len(data)) + data)
    return b"RIFF" + struct.pack("<I", len(body)) + body

# ---------------------------------------------------------------- level objects
def _kids(lv, o): return [x for x in lv.objects if any(x.chunk is sc for sc in o.chunk.subchunks)]

def group(lv, name=ITEM):
    g = [o for o in lv.objects if o.name == name and o.classname == "ZITEMGROUP" and o.path[-1:] == ["Items"]]
    return g[0] if len(g) == 1 else None

def _shallow(lv, src, name, parent, pos=None, unit=False):
    """A copy of `src` alone (no children) as the last child of `parent`; its reference numbers follow the insert."""
    h = lv.header(src.hoff); m = lv.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]
    if unit: m = L.rot_words([[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    return lv.insert_object(parent, name, h, copy.deepcopy(src.dbl), pos if pos is not None else L.get_pos(lv, src), m, keep_exc=True)

def _clone_group(lv):
    src = group(lv, LIKE)
    if src is None or group(lv) is not None: return None
    kids = _kids(lv, src)
    state = [k for k in kids if k.classname == "ZGROUP"]; mesh = [k for k in kids if k.classname == "ZSTDOBJ"]
    if kids and (len(state) != 1 or len(mesh) != 1 or len(kids) != 2): raise ValueError("Compass group: %r" % [(k.classname, k.name) for k in kids])
    parent = L.parent_of(lv, src)
    g = _shallow(lv, src, ITEM, parent)
    # the model's name must be the coin's alone: the saves find an item's template by it (checkpoint.rs template_of)
    for k in kids: _shallow(lv, k, STATE if k is state[0] else MODEL, g)
    for e in g.dbl.entries:
        if isinstance(e[2], str) and e[2] == LIKE: e[2] = ITEM
    g.set("Price", PRICE); lv.dirty.add(g)
    return g

def _button(lv):
    """The item menu's row and its picture (rr_new_pistols.clone_button for a plain item). Appended last."""
    from c47_icon_patch import encode_like
    import c47_pics as P
    def link(o, name):
        es = o.dbl.entries
        return next((k for k in range(len(es) - 1) if es[k][2] == name and isinstance(es[k][2], str) and es[k + 1][0] == S.T_REF), None)
    btn = [o for o in lv.objects if o.classname == "ZBUTTON" and o.path[-1:] == ["InventoryListItems"] and link(o, LIKE) is not None]
    if len(btn) != 1: return False
    pic = lv.byid.get(btn[0].dbl.entries[link(btn[0], LIKE) - 1][2])
    if pic is None or pic.classname != "ZWINOBJ": return False
    b = lv.clone_subtree(btn[0], ITEM); p = lv.clone_subtree(pic, PICTURE)
    k = link(b, LIKE)
    b.dbl.entries[k][2] = ITEM; b.dbl.entries[k + 1][2] = group(lv).id; b.dbl.entries[k - 1][2] = p.id
    w, h = p.get("PicSize[0]"), p.get("PicSize[1]")
    if (w, h) == (166, 64) and p.get("PictureFormat") == 2:
        old = P.unsplit(p.get("Squares"), 2, w, h, p.get("Opacity"))
        p.set("Squares", encode_like(p.get("Squares"), picture(Image.fromarray(old, "RGBA")), p.get("Opacity")))
    lv.dirty.add(b); lv.dirty.add(p)
    return True

def _loose(lv):
    """RRCoinFly: a mesh object of its own in the level (coin.rs moves it into 47's room when he throws). It starts where
    another mesh of the level's fullest room stands, so the room's box does not grow; coin.rs hides it when the mission starts."""
    by = {id(o.chunk): o for o in lv.objects}
    best = None
    for o in lv.objects:
        if o.path[:1] == ["<clip>"] or o.classname not in ("ZROOM", "ZGROUP") or "backdrop" in o.name.lower(): continue
        k = [by[id(c)] for c in o.chunk.subchunks if by[id(c)].classname == "ZSTDOBJ"]
        rank = (o.classname == "ZROOM", len(k))                                # a real room if there is one, the fullest
        if k and (best is None or rank > best[0]): best = (rank, o, k[0])
    if best is None: return False
    _, r, at = best
    mesh = next(k for k in _kids(lv, group(lv)) if k.name == MODEL)
    o = _shallow(lv, mesh, FLY, r, pos=L.get_pos(lv, at), unit=True)
    return o is not None

def _own_packs(path, repeat_dir):
    if "Pack.PAL" in zipfile.ZipFile(path).namelist(): return
    import c47_unrepeat
    c47_unrepeat.convert(path, path + ".up", repeat_dir); os.replace(path + ".up", path)

def _models(path, jobs):
    import c47_glb
    files = []
    try:
        js = []
        for k, (suf, radius) in enumerate(jobs):
            p = "%s.coin%d.glb" % (path, k); glb(p, radius); files.append(p); js.append((suf, p, None))
        c47_glb.apply(path, path + ".glb.zip", js, log=lambda m: None); os.replace(path + ".glb.zip", path)
    finally:
        for p in files: os.remove(p)

def mission_zip(src, dst, repeat_dir=FRESH):
    """Returns a note, '' = nothing to do (no compass here: the training level). dst may be src."""
    lv = L.open_level(src, repeat_dir)
    if _clone_group(lv) is None: return ""
    btn = _button(lv); fly = _loose(lv)
    work = dst + ".coin.tmp"
    try:
        L.build_zip(lv, work)
        _own_packs(work, repeat_dir)
        _models(work, [("Items/%s/%s" % (ITEM, MODEL), R_HAND)] + ([(FLY, R_FLY)] if fly else []))
        snd = _sound(work, repeat_dir)
        os.replace(work, dst)
    finally:
        if os.path.exists(work): os.remove(work)
    return "coin item (%s)" % ", ".join(n for n, x in (("item menu", btn), ("in flight", fly), ("sound", snd)) if x)

def _sound(path, repeat_dir):
    import rr_extra_sounds as X
    lv, types, sndr, wav, snds, nid, names = X._open(path, repeat_dir)
    if wav is None or any(n == SOUND for _, n, _ in snds): return False
    nid, sid = X.add_sound(lv, types, sndr, wav, nid, SOUND, game_wave(), [struct.pack("<f", v) for v in SOUND_PARAMS] + [struct.pack("<I", 0)])
    g = group(lv); e = [k for k, p in enumerate(g.props()) if p[0] == "DropSound"]
    g.dbl.entries[e[0]][2] = sid; lv.dirty.add(g)
    X._write(path, lv, wav, names)
    return True

def mask(lv):
    """(StateEquipment, the entry of its equipment mask) or (None, None)."""
    for o in lv.objects:
        if o.name != "StateEquipment": continue
        names = [n for n, t, v in o.props()]
        if "<end ZWINGROUP_StateEquipment>" not in names: continue
        i = names.index("<end ZWINGROUP_StateEquipment>") + 1 + MASK_INDEX
        if i < len(o.dbl.entries) and isinstance(o.dbl.entries[i][2], int): return o, o.dbl.entries[i]
    return None, None

def laptop_zip(src, dst, repeat_dir=FRESH):
    lv = L.open_level(src, repeat_dir)
    if _clone_group(lv) is None: return ""
    notes = ["item"]; model = bool(_kids(lv, group(lv)))             # (half the laptops' groups are bare: name and price)
    o, e = mask(lv)
    if o is not None and e[2]:                                       # 0 = C4_2 / C4_3: no shop, 47 keeps what he carries
        e[2] |= BIT; lv.dirty.add(o); notes.append("shop bit")
    hi = [x for x in lv.objects if x.name == LIKE + "_Hires" and x.classname == "ZGROUP" and x.path[-1:] == ["Items"]]
    jobs = []
    if len(hi) == 1:
        sub = _kids(lv, hi[0])[0]; mesh = next(k for k in _kids(lv, sub) if k.classname == "ZSTDOBJ")
        a = _shallow(lv, hi[0], HIRES, L.parent_of(lv, hi[0])); b = _shallow(lv, sub, HIRES + "01", a, pos=(0, 0, 0), unit=True)
        _shallow(lv, mesh, "RRCoin_Hires", b, pos=(0, 0, 0), unit=True)
        jobs.append(("%s/%s01/RRCoin_Hires" % (HIRES, HIRES), R_HIRES)); notes.append("preview")
    work = dst + ".coin.tmp"
    try:
        L.build_zip(lv, work)
        _own_packs(work, repeat_dir)
        if model: jobs.append(("Items/%s/%s" % (ITEM, MODEL), R_HAND))
        if jobs: _models(work, jobs)
        os.replace(work, dst)
    finally:
        if os.path.exists(work): os.remove(work)
    return "coin (%s)" % ", ".join(notes)

def locale(x):
    """resources.xml with the coin's long name (shop, item menu), short name (HUD) and (i) page; (xml, how many added)."""
    if b'<resource id="Coin">' in x: return x, 0
    n = 0
    for folder, text in ((b"LongNames", TEXT_LONG), (b"ShortNames", TEXT_SHORT)):
        i = x.find(b'<folder id="' + folder + b'">'); j = x.find(b'<resource id="Compass">', i); k = x.find(b"</folder>", i)
        if i < 0 or not i < j < k: continue
        x = x[:j] + b'<resource id="Coin">\n<string>' + text + b"</string>\n</resource>\n" + x[j:]; n += 1
    i = x.find(b'<folder id="WeaponData">'); j = x.find(b'<folder id="Compass">', i)
    if 0 <= i < j:
        x = (x[:j] + b'<folder id="Coin"><resource id="Type">\n<string>' + TEXT_TYPE + b'</string>\n</resource>\n<resource id="Weight">\n<string>'
             + TEXT_WEIGHT + b"</string>\n</resource>\n</folder>\n" + x[j:]); n += 1
    return x, n

if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("mission", "laptop"): raise SystemExit(__doc__)
    print({"mission": mission_zip, "laptop": laptop_zip}[sys.argv[1]](sys.argv[2], sys.argv[3]) or "nothing to do")
