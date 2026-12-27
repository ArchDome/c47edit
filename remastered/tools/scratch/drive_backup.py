"""Small backup of our own project work. python drive_backup.py <target folder>      |  python drive_backup.py check <target folder> <empty folder>
full-<date>.bundle   the whole history, every branch: new when the newest is 7 days old; 4 kept
diff-<date>.bundle   what is new since that full one; 7 kept. Restore = newest full + newest diff.
loose-<date>.zip     work not in git yet: loose notes and code (text only), unsaved edits of every work folder, Claude's project memory; 7 kept
Not in it: installs, builds, game copies, textures (mod/ outside git), playtests, saves, pictures, videos, the two .xlsx lists. Deletes only its own old files, and only after the new one is checked."""
import concurrent.futures as cf, glob, json, os, re, subprocess, sys, time, zipfile
MAIN = "J:/GameDev/C47"; MEM = os.path.expanduser("~/.claude/projects/J--GameDev-C47/memory"); SKIP = ("tasks/Levels.xlsx", "tasks/CONTRACTS.xlsx", "video/"); BIG = 2 << 20; TEXT = set(".py .md .txt .json .cmd .bat .ini .rs .toml .spec .lock .java .sh .csv .html .patch .c .h .ps1 .yml".split()); CAP = 1 << 30
def git(d, *a, raw=False):
    r = subprocess.run(["git", "-C", d, *a], capture_output=True)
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
    p = subprocess.run(["git", "-C", MAIN, "bundle", "create", "-q", tmp, "--all", "--stdin"], input="\n".join("^" + x for x in old).encode(), capture_output=True)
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
        z.writestr("branches.json", json.dumps(names, indent=0)); z.writestr("left-out-over-2MB.txt", "\n".join(left))
    if zipfile.ZipFile(tmp).testzip(): raise SystemExit("STOP: zip damaged")
    done(tmp, "%s/loose-%s.zip" % (T, day)); print("left out, over 2 MB each:", len(left))
def main(T):
    os.makedirs(T, exist_ok=True); day = time.strftime("%Y-%m-%d"); names = refs(MAIN); bundle(T, day); loose(T, day, names)      # names first: a helper may commit meanwhile
    for k, n in (("full", 4), ("diff", 7), ("loose", 7)):
        for x in sorted(f for f in glob.glob(T + "/%s-*" % k) if re.fullmatch(k + r"-\d{4}-\d\d-\d\d\.(bundle|zip)", os.path.basename(f)))[:-n]: os.remove(x); print("old one removed:", os.path.basename(x))
    tot = sum(os.path.getsize(T + "/" + f) for f in os.listdir(T)); print("TOTAL %.0f MB%s" % (tot / 2**20, "  OVER 1 GB: tell the owner" if tot > CAP else ""))
def check(T, E):
    if os.path.exists(E) and os.listdir(E): raise SystemExit("needs an empty folder")
    os.makedirs(E, exist_ok=True); git(E, "init", "-q", "--bare"); f, d = newest(T, "full"), newest(T, "diff")
    for b in [f] + ([d] if d and os.path.basename(d)[5:15] >= os.path.basename(f)[5:15] else []): git(E, "fetch", "-q", os.path.abspath(b), "+refs/*:refs/*")
    want = json.loads(zipfile.ZipFile(newest(T, "loose")).read("branches.json"))
    p = subprocess.run(["git", "-C", E, "update-ref", "--stdin"], input="".join("update %s %s\n" % x for x in want.items()).encode(), capture_output=True)   # git leaves unchanged names out of a diff; refuses if a commit is missing
    if p.returncode: print("NAMES REFUSED:", p.stderr.decode()[-300:])
    got = refs(E); git(E, "fsck", "--connectivity-only")
    bad = [r for r in want if got.get(r) != want[r]]; print("RESTORE %s: %d of %d branches identical" % ("OK" if not bad else "NOT WHOLE", len(want) - len(bad), len(want)), bad[:5]); sys.exit(bool(bad))
if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1 and os.path.isabs(a[0]): main(a[0].replace("\\", "/"))
    elif len(a) == 3 and a[0] == "check": check(a[1], a[2])
    else: sys.exit(__doc__)
