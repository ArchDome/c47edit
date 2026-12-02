"""Static test (no game): tools/dashboard/serve.py serves the page and /api/state on localhost only, reads a synthetic status.json / lock /
log / playtests / usage log correctly, and a refresh is cheap (the git part is cached). `--stock` = skip the server check (expected FAIL)."""
import json, os, sys, tempfile, threading, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "dashboard")))
import serve

def main():
    root = tempfile.mkdtemp(prefix="c47_dash_")
    res = os.path.join(root, "tools", "test-results"); os.makedirs(res)
    os.makedirs(os.path.join(root, "playtests", "001 a")); os.makedirs(os.path.join(root, "playtests", "002 b")); os.makedirs(os.path.join(root, "video"))
    json.dump({"updated": "x", "pid": 1, "ship": {"step": "test", "steps_done": ["plugins"], "result": "running"},
               "tests": {"done": 3, "total": 9, "slots_in_use": 2, "slots": 4, "fail": 1, "last": "FAIL tests/test_x.py"}}, open(os.path.join(res, "status.json"), "w"))
    open(os.path.join(res, "ship.lock"), "w").write("4242"); open(os.path.join(res, "full.log"), "w").write("a\nb\nc\n")
    open(os.path.join(root, "video", "USAGE_LOG.md"), "w").write("# Usage\nrow 1\n")
    ok = True
    if "--stock" in sys.argv: print("stock: server not started"); print("FAIL"); sys.exit(1)
    srv = serve.make_server(0, root)
    ok &= srv.server_address[0] == "127.0.0.1"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    try:
        page = urllib.request.urlopen(base + "/").read().decode()
        ok &= "/api/state" in page and "5000" in page
        t = time.time(); d = json.loads(urllib.request.urlopen(base + "/api/state").read()); dt = time.time() - t
        ok &= d["status"]["tests"]["total"] == 9 and d["ship_lock"]["pid"] == "4242" and d["log"]["tail"] == ["a", "b", "c"]
        ok &= d["playtest"]["name"] == "002 b" and d["usage"]["tail"][-1] == "row 1" and isinstance(d["worktrees"], list)
        t = time.time(); urllib.request.urlopen(base + "/api/state").read(); dt2 = time.time() - t
        try: urllib.request.urlopen(base + "/secret"); ok = False
        except urllib.error.HTTPError as e: ok &= e.code == 404
        print("first refresh %.2f s, second (git cached) %.3f s, page %d bytes" % (dt, dt2, len(page)))
        ok &= dt2 < 0.5
    finally:
        srv.shutdown()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
