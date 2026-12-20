"""Test review: a GIF of every test running, for a methodical look at what each test really does.

python tools/review_gifs.py <group> [<group> ...]   record the tests whose name starts with test_<group>
python tools/review_gifs.py index                   only rebuild the page
python tools/review_gifs.py one <test_name>         (internal) record one test in this process

Each test runs unchanged in its own process through showcase_041.record_test (headless, hidden desktop, muted,
lockstep; waits until no Hitman process runs before each launch). Per test it writes, into the git-ignored
tools/test-results/review/:
  <test>.gif        the run, captioned with the test's latest printed line
  <test>_sheet.png  12 frames from the GIF in one image (a cheap first look)
  <test>.log        the test's output
results.json keeps exit code and time per test; verdicts.json (written by hand) keeps the review verdict;
index.html shows everything grouped by area. The exit code is the recording run's (extra screenshot frames), not a
plain run's. Tests that start no game get no GIF and are listed as such. An unknown word is ignored; no flags.
"""
import glob, html, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "tests")
OUT = os.path.join(HERE, "test-results", "review")
RES = os.path.join(OUT, "results.json")
VER = os.path.join(OUT, "verdicts.json")
LIMIT = 20 * 60                                   # seconds per test


def load(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}


def save(p, d):
    with open(p, "w", encoding="utf-8") as f: json.dump(d, f, indent=1, sort_keys=True)


def doc(name):
    """First paragraph of the test's docstring (what the test says it checks)."""
    try:
        src = open(os.path.join(TESTS, name + ".py"), encoding="utf-8", errors="replace").read()
    except OSError: return ""
    for q in ('"""', "'''"):
        i = src.find(q)
        if 0 <= i < 400:
            body = src[i + 3:src.find(q, i + 3)].strip()
            return " ".join(body.split("\n\n")[0].split())[:400]
    return ""


def starts_game(name):
    src = open(os.path.join(TESTS, name + ".py"), encoding="utf-8", errors="replace").read()
    return "headless" in src or "Game(" in src


def sheet(name):
    from PIL import Image
    gif = os.path.join(OUT, name + ".gif")
    if not os.path.exists(gif): return
    im = Image.open(gif); n = getattr(im, "n_frames", 1)
    picks = sorted({round(i * (n - 1) / 11) for i in range(12)}) if n > 1 else [0]
    tiles = []
    for k in picks:
        im.seek(k); tiles.append(im.convert("RGB").resize((320, 240)))
    cols = 4; rows = (len(tiles) + cols - 1) // cols
    sh = Image.new("RGB", (320 * cols, 240 * rows))
    for i, t in enumerate(tiles): sh.paste(t, (320 * (i % cols), 240 * (i // cols)))
    sh.save(os.path.join(OUT, name + "_sheet.png"))


def one(name):
    sys.path.insert(0, HERE)
    import showcase_039 as S39
    import showcase_041 as S41
    S39.OUT = S41.OUT = OUT
    rc = S41.record_test(name, [], name + ".gif", every=6, fps=10)
    sys.exit(rc if isinstance(rc, int) else (0 if rc is None else 1))


def run(name):
    if not starts_game(name):
        res = load(RES)
        res[name] = {"rc": None, "s": 0, "nogame": True, "when": time.strftime("%Y-%m-%d %H:%M")}
        save(RES, res); print("%-40s no game" % name, flush=True); return
    env = dict(os.environ, C47_LOW_PRIO="1", PYTHONIOENCODING="utf-8")
    t = time.time()
    with open(os.path.join(OUT, name + ".log"), "w", encoding="utf-8") as log:
        try:
            rc = subprocess.run([sys.executable, os.path.abspath(__file__), "one", name], cwd=os.path.dirname(HERE),
                                stdout=log, stderr=subprocess.STDOUT, env=env, timeout=LIMIT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    s = round(time.time() - t)
    try: sheet(name)
    except Exception as e: print("  sheet failed:", e)
    res = load(RES)
    res[name] = {"rc": rc, "s": s, "gif": os.path.exists(os.path.join(OUT, name + ".gif")),
                 "when": time.strftime("%Y-%m-%d %H:%M")}
    save(RES, res); print("%-40s exit %-7s %4d s" % (name, rc, s), flush=True)


def area(name):
    return name[5:].split("_")[0]


def index():
    res, ver = load(RES), load(VER)
    groups = {}
    for n in sorted(set(res) | set(ver)): groups.setdefault(area(n), []).append(n)
    col = {"ok": "#2a2", "check": "#c90", "bad": "#d33"}
    h = ["<!doctype html><meta charset=utf-8><title>Test review</title><style>body{background:#111;color:#ddd;"
         "font:14px sans-serif;margin:20px}h2{border-bottom:1px solid #444;margin-top:30px}.t{display:inline-block;"
         "vertical-align:top;width:500px;margin:0 14px 22px 0}.t img{width:480px;border:1px solid #333}"
         ".v{font-weight:bold}.d{color:#aaa;font-size:12px}nav a{color:#8cf;margin-right:10px}</style>",
         "<h1>Test review</h1><p>Every test recorded running (headless, muted). Exit code is from the recording run. "
         "Verdict: <span style=color:#2a2>ok</span> = the GIF shows what the test claims; "
         "<span style=color:#c90>check</span> = worth your eyes; <span style=color:#d33>bad</span> = the test does "
         "not test what it says.</p><nav>"]
    h += ["<a href='#%s'>%s (%d)</a>" % (g, g, len(v)) for g, v in groups.items()]
    h.append("</nav>")
    for g, ns in groups.items():
        h.append("<h2 id='%s'>%s</h2>" % (g, g))
        for n in ns:
            r, v = res.get(n, {}), ver.get(n, {})
            st = "no game" if r.get("nogame") else ("exit %s, %s s" % (r.get("rc"), r.get("s")) if r else "not recorded")
            vv = v.get("v", "")
            h.append("<div class=t><b>%s</b> <span class=d>%s</span><br><span class=d>%s</span><br>" %
                     (n, html.escape(st), html.escape(doc(n))))
            if vv:
                h.append("<span class=v style='color:%s'>%s</span> %s<br>" % (col.get(vv, "#ddd"), vv,
                                                                             html.escape(v.get("note", ""))))
            if r.get("gif"): h.append("<img loading=lazy src='%s.gif'>" % n)
            h.append("</div>")
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f: f.write("".join(h))


def main():
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv[1:]
    if a[:1] == ["one"] and len(a) > 1: one(a[1]); return
    all_t = sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(TESTS, "test_*.py")))
    todo = []
    for w in a:
        if w == "index": continue
        todo += [t for t in all_t if (t == w or t.startswith("test_" + w)) and t not in todo]
    for t in todo:
        run(t); index()
    index()


if __name__ == "__main__":
    main()
