"""Small backup of our own project work, in three places (owner, 2026-12-27). No AI tokens: scheduled_backup.py runs it once a day.
python project_backup.py daily                             build on F:, copy to Google Drive and M:, restore the Drive copy as a test, copy the weekly folder to M:
python project_backup.py check <backup folder> <empty folder>   restore into the empty folder and compare every branch
full-<date>.bundle   the whole history, every branch: new when the newest is 7 days old; 4 kept
diff-<date>.bundle   what is new since that full one; 7 kept. Restore = newest full + newest diff.
loose-<date>.zip     work not in git yet: loose notes and code (text only), unsaved edits of every work folder, Claude's project memory, scheduled tasks, the laptop's mail; 7 kept
Restore by hand: git clone --mirror <full>, git fetch <diff> "+refs/*:refs/*", then branches.json (see check). Last good runs: test-results/backup_status.txt
Not in it: installs, builds, game copies, textures (mod/ outside git), playtests, saves, pictures, videos, the two .xlsx lists. Deletes only its own old files, and only after the new one is checked."""
import concurrent.futures as cf, glob, hashlib, json, os, re, shutil, stat, subprocess, sys, tempfile, time, zipfile
if sys.stdout is None: sys.stdout = sys.stderr = open(os.devnull, "w")
HERE = os.path.dirname(os.path.abspath(__file__)); MAIN = os.path.dirname(HERE).replace("\\", "/"); HOME = "F:/C47-overflow/project-backup"
COPIES = {"Google Drive": "J:/Google Drive/C47 Backups", "M": "M:/Backups/C47 project"}; WEEKLY = "J:/GameDev/C47 weekly backup"; WEEKLY_M = "M:/Backups/C47 weekly"
STATUS = os.path.join(HERE, "test-results", "backup_status.txt"); NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0); MEM = os.path.expanduser("~/.claude/projects/J--GameDev-C47/memory"); SKIP = ("tasks/Levels.xlsx", "tasks/CONTRACTS.xlsx", "video/"); BIG = 2 << 20; TEXT = set(".py .md .txt .json .cmd .bat .ini .rs .toml .spec .lock .java .sh .csv .html .patch .c .h .ps1 .yml".split()); CAP = 1 << 30
def git(d, *a, raw=False):
    r = subprocess.run(["git", "-c", "pack.threads=2", "-C", d, *a], capture_output=True, creationflags=NOWIN)
    if r.returncode: raise SystemExit("STOP git %s: %s" % (a[0], r.stderr.decode("utf-8", "replace")[-300:]))
    return r.stdout if raw else r.stdout.decode("utf-8", "replace")
def refs(d): return dict(reversed(l.split()) for l in git(d, "for-each-ref", "--format=%(objectname) %(refname)").splitlines())
def newest(T, k): x = sorted(glob.glob("%s/%s-*" % (T, k))); return x[-1] if x else None
def done(tmp, dst):
    os.replace(tmp, dst); print("%7.1f MB  %s" % (os.path.getsize(dst) / 2**20, os.path.basename(dst)))
def bundle(T, day):
    f = newest(T, "full"); age = 99 if not f else (time.time() - time.mktime(time.strptime(os.path.basename(f)[5:15], "%Y-%m-%d"))) / 86400
    tmp = T + "/_new.tmp"
    if age >= 7:
        git(MAIN, "bundle", "create", "-q", tmp, "--all"); git(MAIN, "bundle", "verify", "-q", tmp); done(tmp, "%s/full-%s.bundle" % (T, day)); return
    old = sorted({l.split()[0] for l in git(MAIN, "bundle", "list-heads", f).splitlines()})
    p = subprocess.run(["git", "-C", MAIN, "bundle", "create", "-q", tmp, "--all", "--stdin"], input="\n".join("^" + x for x in old).encode(), capture_output=True, creationflags=NOWIN)
    if p.returncode:
        if b"empty bundle" in p.stderr: print("nothing new since the full one"); return
        raise SystemExit("STOP bundle: " + p.stderr.decode()[-300:])
    git(MAIN, "bundle", "verify", "-q", tmp); done(tmp, "%s/diff-%s.bundle" % (T, day))
def loose(T, day, names):
    tmp = T + "/_new.tmp"; left = []; wts = [l[9:] for l in git(MAIN, "worktree", "list", "--porcelain").splitlines() if l.startswith("worktree ")]
    def dirty(w):
        if not os.path.isdir(w): return w, b"", []
        return w, git(w, "diff", "HEAD", "--binary", "--", ".", ":!mod/assets/dsoal/c47load.dll", raw=True), [x for x in git(w, "ls-files", "-o", "--exclude-standard", "-z").split("\0") if x]
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z, cf.ThreadPoolExecutor(8) as ex:
        for w, d, un in ex.map(dirty, wts):
            n = "main" if w == wts[0] else "worktrees/" + os.path.basename(w)
            if d: z.writestr(n + "/_unsaved.patch", d)
            for u in un:
                p = os.path.join(w, u)
                if u.startswith(SKIP) or os.path.splitext(u)[1].lower() not in TEXT or not os.path.isfile(p): continue
                if os.path.getsize(p) > BIG: left.append(p); continue
                z.write(p, n + "/" + u)
        for m in glob.glob(MEM + "/*.md"): z.write(m, "claude-memory/" + os.path.basename(m))
        for m in glob.glob(os.path.expanduser("~/.claude/scheduled-tasks/c47-*/SKILL.md")): z.write(m, "scheduled-tasks/" + os.path.basename(os.path.dirname(m)) + ".md")
        for m in glob.glob(os.path.dirname(MAIN) + "/mind palace/tools/*.py"): z.write(m, "mind palace/tools/" + os.path.basename(m))   # build_mod imports c47_to_glb from there
        for m in glob.glob(os.path.dirname(MAIN) + "/C47-wt/laptop-comms/*.*"):
            if os.path.splitext(m)[1].lower() in TEXT and os.path.getsize(m) <= BIG: z.write(m, "laptop-mail/" + os.path.basename(m))
        z.writestr("branches.json", json.dumps(names, indent=0)); z.writestr("left-out-over-2MB.txt", "\n".join(left))
    if zipfile.ZipFile(tmp).testzip(): raise SystemExit("STOP: zip damaged")
    done(tmp, "%s/loose-%s.zip" % (T, day)); print("left out, over 2 MB each:", len(left))
def main(T):
    os.makedirs(T, exist_ok=True); day = time.strftime("%Y-%m-%d"); names = refs(MAIN); bundle(T, day); loose(T, day, names)      # names first: a helper may commit meanwhile
    prune(T)
    tot = sum(os.path.getsize(T + "/" + f) for f in os.listdir(T)); print("TOTAL %.0f MB%s" % (tot / 2**20, "  OVER 1 GB: tell the owner" if tot > CAP else ""))
def check(T, E):
    if os.path.exists(E) and os.listdir(E): raise SystemExit("needs an empty folder")
    os.makedirs(E, exist_ok=True); git(E, "init", "-q", "--bare"); f, d = newest(T, "full"), newest(T, "diff")
    for b in [f] + ([d] if d and os.path.basename(d)[5:15] >= os.path.basename(f)[5:15] else []): git(E, "fetch", "-q", os.path.abspath(b), "+refs/*:refs/*")
    want = json.loads(zipfile.ZipFile(newest(T, "loose")).read("branches.json"))
    p = subprocess.run(["git", "-C", E, "update-ref", "--stdin"], input="".join("update %s %s\n" % x for x in want.items()).encode(), capture_output=True, creationflags=NOWIN)   # git leaves unchanged names out of a diff; refuses if a commit is missing
    if p.returncode: print("NAMES REFUSED:", p.stderr.decode()[-300:])
    got = refs(E); git(E, "fsck", "--connectivity-only")
    bad = [r for r in want if got.get(r) != want[r]]; print("RESTORE %s: %d of %d branches identical" % ("OK" if not bad else "NOT WHOLE", len(want) - len(bad), len(want)), bad[:5]); return not bad
def prune(T):
    for k, n in (("full", 4), ("diff", 7), ("loose", 7)):
        for x in sorted(f for f in glob.glob(T + "/%s-*" % k) if re.fullmatch(k + r"-\d{4}-\d\d-\d\d\.(bundle|zip)", os.path.basename(f)))[:-n]: os.remove(x); print("old one removed:", x)
def sha(p):
    h = hashlib.blake2b()
    with open(p, "rb") as f:
        while b := f.read(4 << 20): h.update(b)
    return h.digest()
def mirror(T):
    if not os.path.isdir(os.path.dirname(T)): raise RuntimeError("drive or folder missing: " + os.path.dirname(T))
    os.makedirs(T, exist_ok=True)
    for f in sorted(os.listdir(HOME)):
        a, b = HOME + "/" + f, T + "/" + f
        if f.startswith("_") or os.path.isfile(b) and sha(a) == sha(b): continue
        shutil.copy2(a, b)
        if sha(a) != sha(b): raise RuntimeError("copy differs: " + b)
    prune(T); return "%d files, %.0f MB" % (len(os.listdir(T)), sum(os.path.getsize(T + "/" + f) for f in os.listdir(T)) / 2**20)
def test_restore(T):
    E = tempfile.mkdtemp(prefix="c47-restore-test-", dir=os.path.dirname(HOME))
    try:
        if not check(T, E): raise RuntimeError("restore not whole")
    finally: shutil.rmtree(E, onexc=lambda fn, p, e: (os.chmod(p, stat.S_IWRITE), fn(p)))      # only the folder made two lines above
    return "restored, every branch identical"
def weekly():
    n = sorted(d for d in os.listdir(WEEKLY) if re.fullmatch(r"C47 backup \d{4}-\d\d-\d\d", d))[-1]; dst = WEEKLY_M + "/" + n; ok = dst + "/_complete.txt"
    if os.path.isfile(ok): return n + " already there"
    r = subprocess.run(["robocopy", WEEKLY + "/" + n, dst, "/E", "/XJ", "/R:1", "/W:1", "/NFL", "/NDL", "/NJH", "/NP"], capture_output=True, text=True, creationflags=NOWIN)
    if r.returncode >= 8: raise RuntimeError("robocopy failed: " + r.stdout[-300:])
    open(ok, "w").write(time.strftime("%Y-%m-%d %H:%M"))
    for o in sorted(d for d in os.listdir(WEEKLY_M) if re.fullmatch(r"C47 backup \d{4}-\d\d-\d\d", d))[:-2]: shutil.rmtree(WEEKLY_M + "/" + o, ignore_errors=True)
    return n + " copied"
def daily():
    st = json.load(open(STATUS)) if os.path.isfile(STATUS) else {}; bad = 0
    steps = [("Built on F", lambda: main(HOME) or "ok")] + [("Copy on " + k, lambda t=t: mirror(t)) for k, t in COPIES.items()] + [("Test restore from Google Drive folder", lambda: test_restore(COPIES["Google Drive"])), ("Weekly folder on M", weekly)]
    for k, f in steps:
        e = st.setdefault(k, {}); now = time.strftime("%Y-%m-%d %H:%M")
        try: e.update(good=now, what=f(), error="")
        except (Exception, SystemExit) as x: bad += 1; e["error"] = now + " " + str(x)[:300]
        json.dump(st, open(STATUS, "w"), indent=1); print(("FAILED  " if e["error"] else "ok  ") + k, "|", e["error"] or e["what"], flush=True)
    print("project backup: %s" % ("%d STEPS FAILED: %s" % (bad, "; ".join(k for k in st if st[k].get("error"))) if bad else "all good")); sys.exit(bool(bad))
if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["daily"]: daily()
    elif len(a) == 3 and a[0] == "check": sys.exit(not check(a[1], a[2]))
    else: sys.exit(__doc__)
