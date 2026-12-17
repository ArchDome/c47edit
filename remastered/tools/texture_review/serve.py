r"""Local texture review server (offline): 127.0.0.1 only, serves tools/texture_review/index.html, the candidate images of
source-art/textures/review/ and saves the owner's answers to source-art/textures/labels.json.

    python tools/texture_review/serve.py [--port 8048] [--root J:\GameDev\C47\source-art\textures] [--round revised]
Anything else on the command line is refused (prints this text, does nothing). Nothing is sent anywhere: the images are game data and
only this PC's browser (the address above) can reach them.

API: GET /api/queue -> {items: [{id, name, score, why, cls, w, h, levels, cands: [files]}], labels: {name: {...}}}
     GET /img/<id>/<candidate>.png   (id like t0001, candidate one of original x4plus anime animevideo lanczos owner v2)
     POST /api/label {name, choice, category, text}   choice: "" (clear) | candidate | original | redo | skip
labels.json: {name: {choice, category, text, ts}}; written immediately on every answer (atomic replace), so the owner can stop any time.
"""
import json, os, re, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
CANDS = ["original", "x4plus", "anime", "animevideo", "lanczos", "owner", "v2", "oldpick", "revised"]
CHOICES = set(CANDS) | {"", "redo", "skip"}
ID_RE = re.compile(r"^t\d{4}$")
EXTRA = ["context", "context_hl"]            # level screenshots (tools/c47_tex_context.py): shown as extra tiles, never a choice

class Handler(BaseHTTPRequestHandler):
    root = None; rnd = ""            # rnd 'revised': only the entries regenerated from the owner's descriptions; answers in labels_revised.json
    def log_message(self, *a): pass
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def paths(self):
        return os.path.join(self.root, "review"), os.path.join(self.root, "labels_revised.json" if self.rnd else "labels.json")
    def labels(self):
        try: return json.load(open(self.paths()[1]))
        except Exception: return {}
    def do_GET(self):
        path = self.path.split("?")[0]; rev, _ = self.paths()
        if path in ("/", "/index.html"):
            self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        elif path == "/api/queue":
            q = json.load(open(os.path.join(rev, "queue.json"))); man = json.load(open(os.path.join(self.root, "original_all", "manifest.json")))
            if self.rnd: q = [e for e in q if e.get("revised")]
            for e in q:
                m = man.get(e["name"], {}); e.update(w=m.get("w"), h=m.get("h"), levels=m.get("levels", []), alpha=m.get("alpha", False))
                e["cands"] = [c for c in CANDS if os.path.exists(os.path.join(rev, e["id"], c + ".png"))]
                R = ("oldpick", "revised")
                e["cands"] = ([c for c in R if c in e["cands"]] + [c for c in e["cands"] if c not in R]) if self.rnd else [c for c in e["cands"] if c not in R]
                e["extra"] = [c for c in EXTRA if os.path.exists(os.path.join(rev, e["id"], c + ".png"))]
                try: e["context"] = json.load(open(os.path.join(rev, e["id"], "context.json")))
                except Exception: e["context"] = None
            self._send(200, json.dumps({"items": q, "labels": self.labels()}).encode(), "application/json")
        elif path.startswith("/img/"):
            parts = path.split("/")[2:]
            if len(parts) == 2 and ID_RE.match(parts[0]) and parts[1].endswith(".png") and parts[1][:-4] in CANDS + EXTRA:
                p = os.path.join(rev, parts[0], parts[1])
                if os.path.isfile(p): return self._send(200, open(p, "rb").read(), "image/png")
            self._send(404, b"not found", "text/plain")
        else:
            self._send(404, b"not found", "text/plain")
    def do_POST(self):
        if self.path != "/api/label": return self._send(404, b"not found", "text/plain")
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            name = str(d["name"]); choice = str(d.get("choice", "")); cat = str(d.get("category", ""))[:40]; text = str(d.get("text", ""))[:2000]
            if choice not in CHOICES: raise ValueError("bad choice")
            q = json.load(open(os.path.join(self.paths()[0], "queue.json")))
            if name not in {e["name"] for e in q}: raise ValueError("unknown texture")
        except Exception as e:
            return self._send(400, ("bad request: %s" % e).encode(), "text/plain")
        lab = self.labels()
        if not choice and not cat and not text: lab.pop(name, None)
        else: lab[name] = dict(choice=choice, category=cat, text=text, ts=int(time.time()))
        p = self.paths()[1]; t = p + ".tmp"
        with open(t, "w") as f: json.dump(lab, f, indent=1)
        os.replace(t, p)
        self._send(200, json.dumps({"ok": True, "labeled": len(lab)}).encode(), "application/json")

def make_server(port, root, rnd=""):
    Handler.root = root; Handler.rnd = rnd
    return HTTPServer(("127.0.0.1", port), Handler)         # localhost only

def main():
    a = sys.argv[1:]; port = 8048; root = r"J:\GameDev\C47\source-art\textures"; rnd = ""
    i = 0
    while i < len(a):
        if a[i] == "--port" and i + 1 < len(a): port = int(a[i + 1]); i += 2
        elif a[i] == "--root" and i + 1 < len(a): root = a[i + 1]; i += 2
        elif a[i] == "--round" and i + 1 < len(a) and a[i + 1] == "revised": rnd = "revised"; i += 2
        else: print(__doc__); return 2
    srv = make_server(port, root, rnd)
    print("texture review on http://127.0.0.1:%d/  (root %s; answers -> labels.json; Ctrl+C to stop)" % (srv.server_address[1], root), flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__":
    sys.exit(main() or 0)
