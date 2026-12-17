r"""Local colour-grade review server (offline): 127.0.0.1 only, serves tools/grade/review/index.html and the preview images
of <root>/review/ (tools/grade/make_review.py), and saves the owner's picks to <root>/picks.json.

    python tools/grade/review/serve.py [--port 8057] [--root J:\GameDev\C47\source-art\grades]
Anything else on the command line is refused (prints this text, does nothing). Nothing is sent anywhere: the frames are game
data and only this PC's browser can reach them.

API: GET /api/manifest -> {chapters: [{ch, name, brief, frames: [{id, where}], cands: [{id, label}]}], picks: {...}}
     GET /img/<ch>/<frame>__<cand>.jpg
     POST /api/pick {ch, choice, strength, text}   choice: "" (clear) | a candidate id | "redo"
picks.json: {"<ch>": {choice, strength (0..100), text, ts}}; written on every answer (atomic replace).
"""
import json, os, re, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
IMG_RE = re.compile(r"^/img/([1-5])/([A-Za-z0-9_]+__[a-z]+\.jpg)$")

class Handler(BaseHTTPRequestHandler):
    root = None
    def log_message(self, *a): pass
    def _send(self, code, body, ctype, cache=False):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store"); self.end_headers(); self.wfile.write(body)
    def man(self): return json.load(open(os.path.join(self.root, "review", "manifest.json")))
    def picks_path(self): return os.path.join(self.root, "picks.json")
    def picks(self):
        try: return json.load(open(self.picks_path()))
        except Exception: return {}
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if path == "/api/manifest":
            m = self.man(); m["picks"] = self.picks()
            return self._send(200, json.dumps(m).encode(), "application/json")
        mm = IMG_RE.match(path)
        if mm:
            p = os.path.join(self.root, "review", mm.group(1), mm.group(2))
            if os.path.isfile(p): return self._send(200, open(p, "rb").read(), "image/jpeg", cache=True)
        self._send(404, b"not found", "text/plain")
    def do_POST(self):
        if self.path != "/api/pick": return self._send(404, b"not found", "text/plain")
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
            ch = str(int(d["ch"])); choice = str(d.get("choice", "")); text = str(d.get("text", ""))[:2000]
            strength = max(0, min(100, int(d.get("strength", 100))))
            chap = {str(c["ch"]): c for c in self.man()["chapters"]}
            if ch not in chap: raise ValueError("unknown chapter")
            if choice not in {c["id"] for c in chap[ch]["cands"]} | {"", "redo"}: raise ValueError("bad choice")
        except Exception as e:
            return self._send(400, ("bad request: %s" % e).encode(), "text/plain")
        pk = self.picks()
        if not choice and not text: pk.pop(ch, None)
        else: pk[ch] = dict(choice=choice, strength=strength, text=text, ts=int(time.time()))
        p = self.picks_path(); t = p + ".tmp"
        with open(t, "w") as f: json.dump(pk, f, indent=1)
        os.replace(t, p)
        self._send(200, json.dumps({"ok": True, "picked": len(pk)}).encode(), "application/json")

class Server(ThreadingHTTPServer):
    allow_reuse_address = False      # Windows would let a second server bind a port already in use (the texture review)

def make_server(port, root):
    Handler.root = root
    return Server(("127.0.0.1", port), Handler)        # localhost only

def main():
    a = sys.argv[1:]; port = 8057; root = r"J:\GameDev\C47\source-art\grades"
    i = 0
    while i < len(a):
        if a[i] == "--port" and i + 1 < len(a) and a[i + 1].isdigit(): port = int(a[i + 1]); i += 2
        elif a[i] == "--root" and i + 1 < len(a): root = a[i + 1]; i += 2
        else: print(__doc__); return 2
    srv = make_server(port, root)
    print("colour-grade review on http://127.0.0.1:%d/  (root %s; picks -> picks.json; Ctrl+C to stop)" % (srv.server_address[1], root), flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__":
    sys.exit(main() or 0)
