"""Level editor: local web server (tasks/notes/level-editor.md, milestones 3-4). Listens on 127.0.0.1 only; level data
never leaves this machine.

    python tools/c47ed_server.py NAME [PORT]     NAME = a journal in mod/levels (see c47ed.py), default port 8747
    then open http://127.0.0.1:8747/

All level logic is c47lvl / c47ed (the same code the CLI and tests use). The page (tools/c47ed_web/) asks for:
  GET  /api/state            journal name, base, ops, warnings
  GET  /api/tree             every object: id, name, class, parent, mesh index, world matrix
  GET  /api/geom             all distinct meshes, binary (see geom_blob)
  GET  /api/tex/<id>         one texture as PNG (Pack.PAL paletted / RGBA, or Pack.LGT)
  GET  /api/obj/<id>         one object's properties, local position, rotation
  POST /api/op               {op...} -> applied + appended to the journal (milestone 4)
  POST /api/undo, /api/save, /api/boot
Mesh format knowledge from c47edit (AdrienTD, GPL-3.0) video.cpp / texture.cpp: face index values are 2 x the vertex
index; triangles come before quads; each textured face takes 8 UV floats (4 corners, triangles ignore the 4th).
"""
import io, json, os, struct, sys, threading, time, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47lvl as L, c47ed as E, c47spk as S, c47mesh as M

WEB = os.path.join(HERE, "c47ed_web")
LOCK = threading.Lock()


class Session:
    def __init__(self, name):
        self.name = name
        self.reload()

    def reload(self):
        self.j = E.load(self.name)
        self.lv = E.replay(self.j)
        self.cache = {}
        self.src_cache = {}
        self.geom = None; self.meshidx = None; self.tex = {}
        self.parent = {}; self.world = {}
        if not hasattr(self, "meshblob"): self.meshblob = {}   # mesh key -> bytes (offsets survive inserts/deletes)

    # -------------------------------------------------------------- tree
    def _local(self, o):
        r = L.get_rot(self.lv, o); p = L.get_pos(self.lv, o)
        return [r[0] + [0.0], r[1] + [0.0], r[2] + [0.0], list(p) + [1.0]]

    @staticmethod
    def _mul(a, b):
        return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

    def _entry(self, o):
        w = self.world[o.id]
        return {"id": o.id, "n": o.name, "c": o.classname, "p": self.parent[o.id],
                "m": self.meshidx.get(o.id, -1), "clip": o.path[:1] == ["<clip>"],
                "w": [round(v, 5) for row in w for v in row]}

    def tree(self):
        lv = self.lv
        self.parent = {}
        byc = {id(o.chunk): o for o in lv.objects}
        def walk(ch, pid):
            for sc in ch.subchunks:
                o = byc[id(sc)]; self.parent[o.id] = pid; walk(sc, o.id)
        for t in ("PLCP", "TORP"):
            c = lv.root.find(t)
            if c is not None: walk(c, 0)
        self.mesh_index()
        self.world = {}
        for o in lv.objects:                         # depth-first: parents come first
            loc = self._local(o); pw = self.world.get(self.parent[o.id])
            self.world[o.id] = loc if pw is None else self._mul(loc, pw)
        return [self._entry(o) for o in lv.objects]

    def refresh_subtree(self, o):
        """World matrices of o's subtree after a move/rotate (ids unchanged) -> tree entries."""
        out = []
        for x in L.subtree(self.lv, o):
            loc = self._local(x); pw = self.world.get(self.parent[x.id])
            self.world[x.id] = loc if pw is None else self._mul(loc, pw)
            out.append(self._entry(x))
        return out

    # -------------------------------------------------------------- geometry
    def mesh_index(self):
        if self.meshidx is not None: return
        self.meshidx = {}; self.meshkeys = []; keyidx = {}
        for o in self.lv.objects:
            if not M.has_mesh(self.lv, o): continue
            p = self.lv.header(o.hoff)
            if not p[10] or not (p[11] or p[12]): continue
            k = (p[6], p[7], p[8], p[9], p[10], p[11], p[12])
            if k not in keyidx: keyidx[k] = len(self.meshkeys); self.meshkeys.append((k, o))
            self.meshidx[o.id] = keyidx[k]

    def geom_blob(self):
        """u32 n meshes; per mesh: u32 corners, u32 color, then corners x 3 f32 positions, corners x 2 f32 uvs,
        corners/3 x u16 texture id per triangle (0xFFFF = untextured), padded to 4 bytes."""
        if self.geom is not None: return self.geom
        self.mesh_index()
        out = bytearray(struct.pack("<I", len(self.meshkeys)))
        for k, o in self.meshkeys:
            if k in self.meshblob: out += self.meshblob[k]; continue
            start = len(out)
            m = M.mesh_raw(self.lv, o); p = m["p"]
            verts = struct.unpack("<%df" % (len(m["verts"]) // 4), m["verts"])
            tris = struct.unpack("<%dH" % (len(m["tris"]) // 2), m["tris"])
            quads = struct.unpack("<%dH" % (len(m["quads"]) // 2), m["quads"])
            faces = [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]
            uv = struct.unpack("<%df" % (len(m["uv1"]) // 4), m["uv1"]) if m["uv1"] else ()
            pos, uvs, tex = [], [], []
            fi = 0; ui = 0
            shapes = [(3, tris[i:i + 3]) for i in range(0, len(tris), 3)] + [(4, quads[i:i + 4]) for i in range(0, len(quads), 4)]
            nv = len(verts) // 3
            for n, idx in shapes:
                f = faces[fi] if fi < len(faces) else (0, 0, 0xFFFF, 0, 0, 0); fi += 1
                textured = bool(f[0] & 0x30) and ui + 8 <= len(uv)
                cu = uv[ui:ui + 8] if textured else (0, 0, 0, 1, 1, 1, 1, 0)
                if textured: ui += 8
                for tri in ((0, 1, 2),) if n == 3 else ((0, 1, 2), (0, 2, 3)):
                    for c in tri:
                        vi = min(idx[c] // 2, nv - 1)
                        pos += verts[vi * 3:vi * 3 + 3]; uvs += cu[c * 2:c * 2 + 2]
                    tex.append(f[2] if textured else 0xFFFF)
            nc = len(pos) // 3
            out += struct.pack("<II", nc, p[13] & 0xFFFFFFFF)
            out += struct.pack("<%df" % len(pos), *pos) + struct.pack("<%df" % len(uvs), *uvs)
            tb = struct.pack("<%dH" % len(tex), *tex)
            out += tb + b"\0" * (-len(tb) % 4)
            self.meshblob[k] = bytes(out[start:])
        self.geom = bytes(out)
        return self.geom

    # -------------------------------------------------------------- textures
    def texture_png(self, tid):
        if tid in self.tex: return self.tex[tid]
        from PIL import Image
        packs = L.packs(self.lv)
        chunk = None
        for k in ("PAL", "LGT"):
            if k in packs:
                for c in packs[k].subchunks:
                    if len(c.maindata) >= 4 and struct.unpack_from("<I", c.maindata, 0)[0] == tid: chunk = c; break
            if chunk: break
        if chunk is None: return None
        d = chunk.maindata
        h, w, nmip = struct.unpack_from("<3H", d, 4)
        p = d.index(b"\0", 20) + 1
        size = struct.unpack_from("<I", d, p)[0]; px = d[p + 4:p + 4 + size]
        if chunk.tag == S.tag("PALN"):
            q = p
            for _ in range(nmip): q += struct.unpack_from("<I", d, q)[0] + 4
            npal = min(256, struct.unpack_from("<I", d, q)[0]); pal = d[q + 4:q + 4 + 4 * npal]
            pal = pal + b"\0" * (1024 - len(pal))
            img = Image.frombytes("P", (w, h), px[:w * h]); img.putpalette(pal, rawmode="RGBA")
            img = img.convert("RGBA")
        else:
            img = Image.frombytes("RGBA", (w, h), px[:w * h * 4])
        b = io.BytesIO(); img.save(b, "PNG"); self.tex[tid] = b.getvalue()
        return self.tex[tid]

    # -------------------------------------------------------------- one object
    def obj(self, oid):
        o = self.lv.byid[oid]
        props = []
        for name, t, v in o.props():
            if t == S.T_SCRIPT: v = "<script, %d entries>" % len(v.entries)
            elif t == S.T_DATA: v = "<%d bytes>" % len(v)
            elif isinstance(v, bytes): v = v.decode("latin-1")
            props.append([name, t, v])
        return {"id": o.id, "name": o.name, "class": o.classname, "path": L.path_of(o), "pos": L.get_pos(self.lv, o),
                "euler": L.rows_to_euler(L.get_rot(self.lv, o)), "props": props,
                "refby": [list(r) for r in L.referrers(self.lv, {o.id})[:20]]}

    # -------------------------------------------------------------- edits (milestone 4)
    def op(self, op):
        """Apply op, append it to the journal (a move/rotate right after the same op on the same object replaces it:
        dragging writes one op, not hundreds). -> response for the page."""
        k = op.get("op")
        light = k in ("move", "rotate", "set")
        r = E.apply_op(self.lv, op, E.FRESH, self.src_cache)
        ops = self.j["ops"]
        if k in ("move", "rotate") and ops and ops[-1].get("op") == k and ops[-1].get("obj") == op.get("obj"):
            ops[-1] = op
        else:
            ops.append(op)
        E.store(self.name, self.j)
        res = {"result": r, "ops": len(ops), "warnings": self.lv.lvl_warnings}
        if light and self.world:
            res["changed"] = self.refresh_subtree(E.resolve(self.lv, op["obj"]))
        else:
            self.geom = None; self.meshidx = None; res["structure"] = True
        return res

    def levels(self):
        out = []
        for root, dirs, files in os.walk(E.FRESH):
            for f in files:
                if f.lower().endswith(".zip") and f[:1] == "C" and "_" in f:
                    out.append(os.path.relpath(os.path.join(root, f), E.FRESH).replace("\\", "/"))
        return sorted(out)

    def src(self, rel):
        if rel not in self.src_cache: self.src_cache[rel] = L.open_level(os.path.join(E.FRESH, rel))
        return self.src_cache[rel]

    def src_search(self, rel, q):
        lv = self.src(rel); q = q.lower(); out = []
        for o in lv.objects:
            p = L.path_of(o)
            if q in p.lower() and o.path[:1] != ["<clip>"]:
                out.append({"path": p, "c": o.classname, "n": len(L.subtree(lv, o))})
                if len(out) >= 60: break
        return out

    def templates(self):
        """Characters (groups holding a ZTRACKLNKOBJ / ZT1OBJ body) and placed items, for "place NPC / item"."""
        lv = self.lv; chars, items = [], []
        for o in lv.objects:
            if o.path[:1] == ["<clip>"]: continue
            if o.classname in ("ZTRACKLNKOBJ", "ZT1OBJ") and o.name == "Ground":
                pid = self.parent.get(o.id)
                if pid: chars.append(L.path_of(lv.byid[pid]))
            elif o.classname == "ZITEM":
                items.append(L.path_of(o))
        return {"characters": chars, "items": items}

SESSION = None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        elif isinstance(body, str): body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path).path
        try:
            if u in ("/", "/index.html"): return self.file("index.html", "text/html; charset=utf-8")
            if u in ("/viewer.js", "/edit.js"): return self.file(u[1:], "text/javascript")
            with LOCK:
                s = SESSION
                if u == "/api/state":
                    return self.send(200, {"name": s.name, "base": s.j["base"], "out": s.j["out"], "ops": s.j["ops"],
                                           "warnings": s.lv.lvl_warnings, "objects": len(s.lv.objects)})
                if u == "/api/tree": return self.send(200, s.tree())
                if u == "/api/geom": return self.send(200, s.geom_blob(), "application/octet-stream")
                if u.startswith("/api/tex/"):
                    png = s.texture_png(int(u.rsplit("/", 1)[1]))
                    return self.send(200, png, "image/png") if png else self.send(404, {"error": "no texture"})
                if u.startswith("/api/obj/"): return self.send(200, s.obj(int(u.rsplit("/", 1)[1])))
                if u == "/api/levels": return self.send(200, s.levels())
                if u == "/api/templates": return self.send(200, s.templates())
                if u == "/api/srcsearch":
                    q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                    return self.send(200, s.src_search(q["lvl"][0], q.get("q", [""])[0]))
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(500, {"error": "%s: %s" % (type(e).__name__, e)})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path).path
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        try:
            with LOCK:
                s = SESSION
                if u == "/api/op": return self.send(200, s.op(body))
                if u == "/api/undo":
                    if s.j["ops"]: s.j["ops"].pop(); E.store(s.name, s.j)
                    s.reload(); return self.send(200, {"ok": True})
                if u == "/api/save":
                    out = os.path.join(E.TEST, s.j["out"])
                    E.build(s.j, out); return self.send(200, {"ok": True, "out": out})
                if u == "/api/boot":
                    tmp = E._tmpzip("web", s.j); E.build(s.j, tmp)
            if u == "/api/boot":                     # outside the lock: the game run takes ~30 s
                ok, text = E.boot(tmp, int(body.get("secs", 20))); os.remove(tmp)
                return self.send(200, {"ok": ok, "text": text})
            self.send(404, {"error": "not found"})
        except L.SaveRefused as e:
            self.send(200, {"ok": False, "refused": e.errors})
        except Exception as e:
            self.send(400, {"error": "%s: %s" % (type(e).__name__, e)})

    def file(self, name, ctype):
        with open(os.path.join(WEB, name), "rb") as f: self.send(200, f.read(), ctype)


def main(argv):
    global SESSION
    if not argv or argv[0].startswith("-"):
        print(__doc__); return 2
    port = int(argv[1]) if len(argv) > 1 else 8747
    t = time.time(); SESSION = Session(argv[0])
    print("loaded %s (%d objects, %.1f s)" % (argv[0], len(SESSION.lv.objects), time.time() - t), flush=True)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("level editor: http://127.0.0.1:%d/" % port, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
