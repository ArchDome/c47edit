r"""Same-camera before / after shots of textures in their level, with a camera of its own (game runs headless: hidden desktop, muted).
  python tools/c47_tex_spots.py SPOTS.json
SPOTS.json = {"level": "C1_2", "out": folder, "intro": seconds to let the level's opening play,
  "variants": {tag: texture folder ("" = the game's own textures only)},
  "cams": [{"tag": name, "pos": [x, y, z], "at": [x, y, z]}],              a fixed camera
  "textures": [{"name": texture, "dist": cm (optional)}]}                   straight in front of the largest piece of that texture, both sides
Writes <out>/<level>_<tag>_<variant>.png (1280x720, HUD off). One game start per variant.
Camera: the engine's camera set call (HitmanDlc 0xfce7ea1, plugins/c47menu/src/first_person.rs FP_HOOK) runs a small stub of ours that puts our
matrix (rows forward / up / right) and position over the frame's own; no c47menu here, so nobody else sits on that spot. 47 is moved near, out of view."""
import json, math, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "re"), os.path.join(HERE, "tests")]
import c47_tex_context as X, c47spk as S, c47mesh as M, c47_head_textures as HT
HOOK = 0xfce7ea1 - 0xfcc0000; ORIG = bytes.fromhex("8b4e088b118d4598")

def names(level):
    """texture id -> name of the level's pack."""
    return {t: d[20:d.index(b"\0", 20)].decode("latin-1") for t, d in HT.pack_textures(X.level_zip(level)).items()}

def faces(level, up=False):
    """every textured face: (texture name, object name, world corners[, its object and all the groups above it])."""
    lv = S.Level(X.level_zip(level)); nm = names(level); parent = {}; out = []
    for o in lv.objects:
        for sc in o.chunk.subchunks: parent[id(sc)] = o
    for o in lv.objects:
        try:
            if not M.has_mesh(lv, o): continue
            m = M.mesh_raw(lv, o)
        except Exception: continue
        if not m["ftx"]: continue
        V = np.frombuffer(m["verts"], np.float32).reshape(-1, 3); P = np.c_[V, np.ones(len(V))]; c = o; above = []
        F = [[x // 2 for x in struct.unpack_from("<3H", m["tris"], i * 6)] for i in range(m["p"][12])] + \
            [[x // 2 for x in struct.unpack_from("<4H", m["quads"], i * 8)] for i in range(m["p"][11])]
        if len(m["ftx"]) // 12 != len(F): continue
        while c is not None: above.append(c); P = P @ X.matrix(lv, lv.header(c.hoff)); c = parent.get(id(c.chunk))
        for i, f in enumerate(F):
            r = struct.unpack_from("<6H", m["ftx"], i * 12)
            if r[0] & 0x30 and max(f) < len(P): out.append((nm.get(r[2], "?"), o.name, P[f, :3]) + ((above,) if up else ()))
    return out

def front(fs, name, dist=None):
    """two cameras (one per side) straight in front of the largest flat upright piece of a texture."""
    best = None
    for n, o, q in fs:
        if n.lower() != name.lower(): continue
        nn = np.cross(q[1] - q[0], q[2] - q[0]); a = np.linalg.norm(nn)
        if a < 1 or abs(nn[1] / a) > 0.5: continue
        if best is None or a > best[0] * 1.001: best = (a, o, nn / a, q)
    if not best: return []
    _, o, nn, q = best; c = (q.min(0) + q.max(0)) / 2; size = float(np.linalg.norm(q.max(0) - q.min(0)))
    h = np.array([nn[0], 0, nn[2]]); h /= np.linalg.norm(h); d = dist or max(45.0, 1.5 * size)
    side = np.array([-h[2], 0, h[0]])
    print("  %s: %s at %s, %.0f cm across, seen from %.0f cm" % (name, o, c.round().tolist(), size, d), flush=True)
    return [dict(tag=name + t, pos=(c + s * h * d + side * d * 0.12).tolist(), at=c.tolist()) for t, s in (("_a", 1), ("_b", -1))]

def rows(pos, at, sign):
    f = np.array(at, float) - np.array(pos, float); f /= np.linalg.norm(f); hl = math.hypot(f[0], f[2])
    if hl < 1e-3: raise ValueError("camera straight up / down")
    dx, dz = f[0] / hl, f[2] / hl; r = np.array([-sign * dz, 0, sign * dx])
    return [f.tolist(), [-dx * f[1], hl, -dz * f[1]], r.tolist()]

class Cam:
    def __init__(self, g):
        self.g = g; base = g.p.modules()["hitmandlc.dlc"]; site = base + HOOK
        if g.p.read(site, 8) != ORIG: raise RuntimeError("the camera set call looks different: %s" % g.p.read(site, 8).hex())
        self.data = g.remote.alloc(bytes(64 + 48)); code = g.remote.alloc(bytes(128)); self.back = self.data + 64
        d = struct.pack
        c = b"\x60\x9c\xfc"                                                                     # pushad pushfd cld
        c += b"\x8d\xb5" + d("<i", -0x104) + b"\xbf" + d("<I", self.back) + b"\xb9" + d("<I", 9) + b"\xf3\xa5"       # keep the engine's matrix (its handedness)
        c += b"\x83\x3d" + d("<I", self.data) + b"\x00"                                         # cmp [data], 0
        body = b"\xbe" + d("<I", self.data + 4) + b"\x8d\xbd" + d("<i", -0x104) + b"\xb9" + d("<I", 9) + b"\xf3\xa5" \
             + b"\x8d\x7d\x98" + b"\xb9" + d("<I", 3) + b"\xf3\xa5"
        c += b"\x74" + bytes([len(body)]) + body + b"\x9d\x61" + ORIG
        c += b"\xe9" + d("<i", site + 8 - (code + len(c) + 5))
        g.p.write(code, c); g.step(1); g.p.write(site, b"\xe9" + d("<i", code - (site + 5)) + b"\x90" * 3); g.step(2)
        for _ in range(45):                                  # an opening cutscene has its own camera path: wait until this call runs
            m = struct.unpack("<9f", g.p.read(self.back, 36)); s = m[0] * m[8] - m[2] * m[6]
            if abs(s) >= 0.05: break
            g.advance(2)
        if abs(s) < 0.05: raise RuntimeError("no camera matrix seen: %s" % (m,))
        self.sign = 1 if s > 0 else -1
    def put(self, pos, at):
        r = rows(pos, at, self.sign); self.g.p.write(self.data, struct.pack("<I9f3f", 1, *r[0], *r[1], *r[2], *pos))

def shoot(cfg):
    import headless
    from gfx_common import GFX, start_early, SCRIPTS
    headless.SKIP_SCRIPTS = set(headless.SKIP_SCRIPTS) | {"c47menu.asi"}      # it hooks the same camera call
    lv = cfg["level"]; out = cfg["out"]; os.makedirs(out, exist_ok=True); cams = list(cfg.get("cams", []))
    if cfg.get("textures"):
        fs = faces(lv)
        for t in cfg["textures"]:
            two = front(fs, t["name"], t.get("dist")); cams += two
            if not two: print("  %s: no upright face in %s" % (t["name"], lv), flush=True)
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".spots_bak"
    for tag, folder in cfg["variants"].items():
        shutil.copy2(ini, bak)
        try:
            t = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace("\r\n", "\n")
            t = t.replace("TextureFolder=textures", "TextureFolder=" + folder) if folder else t.replace("TextureReplace=1", "TextureReplace=0")
            with open(ini, "w", newline="") as f: f.write(t.replace("\n", "\r\n"))
            g = start_early("%s/%s.zip" % (X.DIRS[lv[:2]], lv), GFX, False, lock=True, cmds=["god 1", "invisible 1"], timeout=240, res="1280x720")
            try:
                g.step(30); g.advance(float(cfg.get("intro", 5))); cam = Cam(g)
                for c in cams:
                    cam.put(c["pos"], c["at"]); g.step(20)
                    a = g.sysinterface() + 0xa75; old = g.p.read(a, 4); g.p.write(a, bytes(4)); g.step(2)
                    try: g.shot(os.path.join(out, "%s_%s_%s.png" % (lv, c["tag"], tag)), blank_ok=True)
                    finally: g.p.write(a, old)
                print(lv, tag, len(cams), "shots", flush=True)
            finally: g.close()
        finally: shutil.copy2(bak, ini); os.remove(bak)

if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]): print(__doc__); sys.exit(2)
    shoot(json.load(open(sys.argv[1])))
