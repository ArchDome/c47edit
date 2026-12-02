"""Local dashboard for the owner: python tools/dashboard/serve.py [--port 8047] [--root DIR]   ->  http://127.0.0.1:8047/

Serves tools/dashboard/index.html and one JSON endpoint, /api/state, that the page polls every 5 s. Localhost only (binds 127.0.0.1,
no network use, no outside requests, nothing is written anywhere). Cost per refresh: reads of a few small files (status.json, the
tail of the newest test log, the usage log tail, one directory listing of playtests) - no game, no test, no build. The git info
(branch + last commit of every worktree) is one `git log -1` per worktree and is re-read at most every 30 s, whatever the page does.
The page itself pauses polling while its browser tab is hidden.

Shown: ship / test status (tools/test-results/status.json, written by ship.py and tests/run_all.py of the ship-speed branch:
step, slots in use, tests done / total, last result, failures), the ship lock (tools/test-results/ship.lock) + the tail of the newest
log, the branch tips of the worktrees next to the main checkout (J:\\GameDev\\C47-wt) with their last commit time, the newest folder in
playtests/, and the usage log (video/USAGE_LOG.md) if present.
"""
import json, os, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
GIT_EVERY = 30.0          # seconds between git refreshes
_git_cache = {"t": 0.0, "data": []}

def main_root():
    """The main checkout: the parent of the common git dir of the repo this script sits in (a worktree finds the main one)."""
    try:
        r = subprocess.run(["git", "-C", HERE, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip(): return os.path.dirname(r.stdout.strip())
    except Exception: pass
    return os.path.normpath(os.path.join(HERE, "..", ".."))

def tail(path, n=20, maxbytes=16384):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2); size = f.tell(); f.seek(max(0, size - maxbytes))
            return f.read().decode("utf-8", "replace").splitlines()[-n:]
    except OSError:
        return None

def age(path):
    try: return round(time.time() - os.path.getmtime(path))
    except OSError: return None

def read_json(path):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None

def head_branch(d):
    """Branch of a checkout / worktree from its HEAD file (no process): a worktree's .git is a file pointing at its git dir."""
    try:
        g = os.path.join(d, ".git")
        if os.path.isfile(g):
            gd = open(g).read().strip()
            gd = gd[7:] if gd.startswith("gitdir:") else gd
            g = gd.strip() if os.path.isabs(gd.strip()) else os.path.join(d, gd.strip())
        head = open(os.path.join(g, "HEAD")).read().strip()
        return head[16:] if head.startswith("ref: refs/heads/") else head[:8] + " (detached)"
    except OSError:
        return "?"

def worktrees(root):
    wt = os.path.join(os.path.dirname(root), os.path.basename(root) + "-wt")
    dirs = [root]
    try: dirs += [os.path.join(wt, d) for d in sorted(os.listdir(wt)) if os.path.exists(os.path.join(wt, d, ".git"))]
    except OSError: pass
    out = []
    for d in dirs:
        try:
            r = subprocess.run(["git", "-C", d, "log", "-1", "--format=%h%x09%ct%x09%s"], capture_output=True, text=True, timeout=10)
            if r.returncode: continue
            h, ct, subj = (r.stdout.strip().split("\t") + ["", "", ""])[:3]
            out.append({"dir": os.path.basename(d), "branch": head_branch(d), "hash": h, "when": int(ct or 0), "subject": subj[:90]})
        except Exception: continue
    return out

def git_info(root):
    if time.time() - _git_cache["t"] > GIT_EVERY:
        _git_cache["data"] = worktrees(root); _git_cache["t"] = time.time()
    return _git_cache["data"]

def newest_log(res):
    best = None
    try:
        for f in os.listdir(res):
            if f.lower().endswith(".log"):
                p = os.path.join(res, f); m = os.path.getmtime(p)
                if best is None or m > best[0]: best = (m, p)
    except OSError: pass
    return best[1] if best else None

def state(root):
    res = os.path.join(root, "tools", "test-results")
    st = read_json(os.path.join(res, "status.json"))
    lock = os.path.join(res, "ship.lock"); lk = None
    if os.path.exists(lock):
        try: pid = open(lock).read().strip()
        except OSError: pid = "?"
        lk = {"pid": pid, "age": age(lock)}
    log = newest_log(res)
    pt = os.path.join(root, "playtests"); latest = None
    try:
        dirs = [d for d in os.listdir(pt) if os.path.isdir(os.path.join(pt, d))]
        if dirs: d = sorted(dirs)[-1]; latest = {"name": d, "age": age(os.path.join(pt, d))}
    except OSError: pass
    ul = os.path.join(root, "video", "USAGE_LOG.md")
    return {"now": time.strftime("%Y-%m-%d %H:%M:%S"), "root": root,
            "status": st, "status_age": age(os.path.join(res, "status.json")),
            "ship_lock": lk, "log": {"name": os.path.basename(log), "age": age(log), "tail": tail(log, 25)} if log else None,
            "worktrees": git_info(root), "playtest": latest,
            "usage": {"file": "video/USAGE_LOG.md", "age": age(ul), "tail": tail(ul, 14)} if os.path.exists(ul) else None}

class Handler(BaseHTTPRequestHandler):
    root = None
    def log_message(self, *a): pass
    def _send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            with open(os.path.join(HERE, "index.html"), "rb") as f: self._send(200, f.read(), "text/html; charset=utf-8")
        elif path == "/api/state":
            self._send(200, json.dumps(state(self.root)).encode("utf-8"), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

def make_server(port, root):
    Handler.root = root
    return HTTPServer(("127.0.0.1", port), Handler)         # localhost only

def main():
    a = sys.argv[1:]
    port = int(a[a.index("--port") + 1]) if "--port" in a else 8047
    root = a[a.index("--root") + 1] if "--root" in a else main_root()
    srv = make_server(port, root)
    print("dashboard on http://127.0.0.1:%d/  (root %s; Ctrl+C to stop)" % (srv.server_address[1], root), flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__":
    main()
