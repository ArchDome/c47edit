"""Move finished worktrees into a holding area; nothing is ever deleted without a checked full copy. Rule: tasks/notes/tidy-protocol.md
  tidy.py list                 look only; writes a plan file and prints its id
  tidy.py hold <plan id>       after the owner's yes to THAT list. Every check runs again for every folder.
  tidy.py restore <name>       bring one back exactly as it was
There is no command that empties the holding area. Any doubt or git error = the folder stays."""
import concurrent.futures as cf, fnmatch, hashlib, json, os, shutil, stat, subprocess, sys, time
E = os.environ.get
MAIN = E("TIDY_MAIN", "J:/GameDev/C47"); ROOT = E("TIDY_ROOT", "J:/GameDev/C47-wt"); HOLD = E("TIDY_HOLD", "F:/C47-overflow/holding")
KEEP_FILE = E("TIDY_KEEP", "J:/GameDev/C47/tasks/notes/tidy-keep.txt"); JOINED = E("TIDY_JOINED", "next")
AGE = float(E("TIDY_AGE", "86400")); PLAN_AGE = 86400; SPARE = 50 << 30; DLL = "mod/assets/dsoal/c47load.dll"
BUSY = "MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD BISECT_LOG rebase-merge rebase-apply sequencer locked index.lock".split()
class Stay(Exception): pass
def L(p): return "\\\\?\\" + os.path.abspath(p)
def norm(p): return os.path.normcase(os.path.abspath(p))
def git(d, *a, ok=(0,)):
    r = subprocess.run(["git", "-c", "core.longpaths=true", "-C", d, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode not in ok: raise Stay("git %s failed: %s" % (a[0], r.stderr.strip()[:150]))
    return r
def scan(root):
    """files {rel: (size, mtime_ns)}, empty dirs, links {rel: (kind, target)}; never goes through a link; unreadable = error"""
    files, dirs, links, st = {}, [], {}, [""]
    while st:
        d = st.pop(); ents = list(os.scandir(L(os.path.join(root, d)) if d else L(root)))
        if d: dirs.append(d)
        for e in ents:
            rel = d + "/" + e.name if d else e.name
            if e.is_junction() or e.is_symlink():
                t = os.readlink(e.path); links[rel] = ("junction" if e.is_junction() else "dirlink" if e.is_dir() else "filelink", t[4:] if t.startswith("\\\\?\\") else t)
            elif e.is_dir(follow_symlinks=False): st.append(rel)
            else: s = e.stat(follow_symlinks=False); files[rel] = (s.st_size, s.st_mtime_ns)
    return files, dirs, links
def sha(p):
    h = hashlib.blake2b()
    with open(L(p), "rb") as f:
        while b := f.read(4 << 20): h.update(b)
    return h.hexdigest()
def worktrees():
    out, cur = [], {}
    for l in git(MAIN, "worktree", "list", "--porcelain").stdout.splitlines() + [""]:
        if l: k, _, v = l.partition(" "); cur[k] = v
        elif cur: out.append(cur); cur = {}
    return out
def keep():
    if not os.path.isfile(KEEP_FILE): sys.exit("STOP: keep list missing: " + KEEP_FILE)
    k = [x.split("#")[0].strip().lower() for x in open(KEEP_FILE, encoding="utf-8")]; k = [x for x in k if x]
    if not k: sys.exit("STOP: keep list is empty")
    return k
def check(w, allw, keeps, inlinks):
    """raises Stay with the reason, or gives back what the folder holds"""
    p = w["worktree"]; n = os.path.basename(p)
    if norm(p) == norm(MAIN) or norm(os.path.dirname(p)) != norm(ROOT): raise Stay("not directly in the work folder root")
    if any(fnmatch.fnmatch(n.lower(), k) for k in keeps): raise Stay("keep list")
    if "locked" in w: raise Stay("locked")
    if not os.path.isdir(p): raise Stay("folder missing")
    if any(norm(o["worktree"]).startswith(norm(p) + os.sep) for o in allw): raise Stay("another work folder lies inside")
    gd = git(p, "rev-parse", "--absolute-git-dir").stdout.strip(); top = git(p, "rev-parse", "--show-toplevel").stdout.strip()
    if norm(top) != norm(p): raise Stay("git does not see it as its own folder")
    b = [x for x in BUSY if os.path.exists(os.path.join(gd, x))]
    if b: raise Stay("unfinished git work: " + b[0])
    if git(MAIN, "merge-base", "--is-ancestor", w["HEAD"], JOINED, ok=(0, 1)).returncode: raise Stay("not in the joined version")
    ch = [x for x in git(p, "status", "--porcelain", "-z", "--untracked-files=all").stdout.split("\0") if x]
    if any(x != " M " + DLL for x in ch): raise Stay("unsaved changes")
    if any(x[0] != "H" for x in git(p, "ls-files", "-v").stdout.splitlines()): raise Stay("files hidden from git's change check")
    if inlinks.get(norm(p)): raise Stay("a link elsewhere points into it: " + inlinks[norm(p)])
    files, dirs, links = scan(p)
    if any(r.endswith("/.git") for r in list(files) + dirs): raise Stay("another git project lies inside")
    new = max([m for r, (s, m) in files.items() if r != ".git"] + [os.stat(os.path.join(gd, "HEAD")).st_mtime_ns]) / 1e9
    if time.time() - new < AGE: raise Stay("changed in the last %g h" % (AGE / 3600))
    return files, dirs, links
def print_of(w, c): return hashlib.blake2b(json.dumps([w["HEAD"], w.get("branch"), sorted(c[0].items()), sorted(c[1]), sorted(c[2].items())]).encode()).hexdigest()[:24]
def incoming(allw):
    """which work folder does a link in ANOTHER work folder (or the main one) point into"""
    ps = [norm(w["worktree"]) for w in allw if norm(w["worktree"]) != norm(MAIN)]; out = {}
    def links(w):
        try: return w["worktree"], scan(w["worktree"])[2]
        except FileNotFoundError: return w["worktree"], {}
    with cf.ThreadPoolExecutor(8) as ex:
        for p, ls in ex.map(links, allw):
            for rel, (k, t) in ls.items():
                t = norm(t if os.path.isabs(t) else os.path.join(p, os.path.dirname(rel), t))
                for q in ps:
                    if (t == q or t.startswith(q + os.sep)) and q != norm(p): out[q] = os.path.basename(p) + "/" + rel
    return out
def lst():
    allw = worktrees(); ks = keep(); inl = incoming(allw); why = {}; plan = []
    def one(w):
        try: c = check(w, allw, ks, inl); return w, c, None
        except (Stay, OSError) as e: return w, None, str(e)
    with cf.ThreadPoolExecutor(8) as ex:
        for w, c, r in ex.map(one, allw):
            n = os.path.basename(w["worktree"])
            if r: why.setdefault(r.split(":")[0], []).append(n)
            else: plan.append({"name": n, "path": w["worktree"], "print": print_of(w, c), "gb": round(sum(s for s, m in c[0].values()) / 2**30, 3), "files": len(c[0])})
    for r, ns in sorted(why.items()): print("STAYS %-42s %3d  %s" % (r, len(ns), " ".join(ns)[:110]))
    for x in plan: print("COULD GO %8.2f GB %6d files  %s" % (x["gb"], x["files"], x["name"]))
    pid = time.strftime("%Y%m%d-%H%M%S"); os.makedirs(HOLD, exist_ok=True)
    json.dump({"when": time.time(), "items": plan}, open(os.path.join(HOLD, "plan-%s.json" % pid), "w"), indent=1)
    print("PLAN %s: %d folders, %.1f GB. Nothing was changed." % (pid, len(plan), sum(x["gb"] for x in plan)))
def hold(pid):
    pl = json.load(open(os.path.join(HOLD, "plan-%s.json" % pid)))
    if time.time() - pl["when"] > PLAN_AGE: sys.exit("STOP: this list is older than a day, make a new one")
    allw = worktrees(); inl = incoming(allw); bad = 0
    for x in pl["items"]:
        try: hold_one(x, inl); print("HELD  ", x["name"], flush=True)
        except (Stay, OSError) as e: bad += 1; print("STAYS ", x["name"], "-", e, flush=True)
    print("DONE, %d stayed" % bad)
def relink(p, links):
    for r, (k, t) in links.items():
        q = os.path.join(p, r)
        if os.path.lexists(L(q)): continue
        if k == "junction": subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(q), t], check=True, capture_output=True)
        else: os.symlink(t, q, target_is_directory=k == "dirlink")
def hold_one(x, inl):
    allw = worktrees(); w = [w for w in allw if norm(w["worktree"]) == norm(x["path"])]
    if len(w) != 1: raise Stay("not a work folder any more")
    w = w[0]; p = w["worktree"]; c = check(w, allw, keep(), inl); files, dirs, links = c
    if print_of(w, c) != x["print"]: raise Stay("changed since the list was shown")
    if shutil.disk_usage(HOLD).free < sum(s for s, m in files.values()) + (0 if "TIDY_HOLD" in os.environ else SPARE): raise Stay("holding drive too full")
    dst = os.path.join(HOLD, x["name"] + "-" + time.strftime("%Y%m%d-%H%M%S")); data = os.path.join(dst, "files"); os.makedirs(L(data))
    for d in dirs: os.makedirs(L(os.path.join(data, d)), exist_ok=True)
    def cp(r):
        a = os.path.join(p, r); b = os.path.join(data, r); shutil.copy2(L(a), L(b)); h = sha(a)
        if sha(b) != h: raise Stay("copy differs: " + r)
        return r, h
    with cf.ThreadPoolExecutor(8) as ex: hashes = dict(ex.map(cp, files))
    git(MAIN, "update-ref", "refs/tidy/" + os.path.basename(dst), w["HEAD"])            # keeps the commit for good, also without a branch
    man = {"name": x["name"], "path": p, "head": w["HEAD"], "branch": w.get("branch"), "links": links, "dirs": dirs, "hashes": hashes}
    json.dump(man, open(os.path.join(dst, "manifest.json"), "w")); assert json.load(open(os.path.join(dst, "manifest.json")))["hashes"] == hashes
    if print_of(w, check(w, worktrees(), keep(), inl)) != x["print"]: raise Stay("changed while it was copied")
    out = p + ".tidy-out"                                                                # out of everybody's reach first, then the last look
    try: os.rename(p, out)                                                               # Windows refuses this while any program uses the folder
    except OSError: raise Stay("a program is using it")
    try:
        git(MAIN, "worktree", "repair", out); f2, d2, l2 = scan(out)
        strip = lambda f: {r: v for r, v in f.items() if r != ".git"}
        if strip(f2) != strip(files) or sorted(d2) != sorted(dirs) or l2 != links: raise Stay("changed at the last moment")
        for r, (k, t) in links.items():
            q = os.path.join(out, r); (os.unlink if k == "filelink" else os.rmdir)(L(q))  # takes the link only, never what it points to
            if os.path.lexists(L(q)): raise Stay("link would not go: " + r)
        if DLL in files: git(out, "checkout", "--", DLL, ok=(0, 1))
        git(MAIN, "worktree", "remove", out)                                             # never --force
    except (Stay, OSError) as e:
        if os.path.isdir(out) and not os.path.exists(p): 
            os.rename(out, p); git(MAIN, "worktree", "repair", p); relink(p, links)
            if DLL in files and "last moment" not in str(e): shutil.copy2(L(os.path.join(data, DLL)), L(os.path.join(p, DLL)))
        raise Stay("%s (put back; full copy in %s)" % (e, dst))
def restore(n):
    c = sorted(d for d in os.listdir(HOLD) if os.path.isfile(os.path.join(HOLD, d, "manifest.json")) and (d == n or d[:-16] == n))
    if not c: sys.exit("not in the holding area: " + n)
    src = os.path.join(HOLD, c[-1]); m = json.load(open(os.path.join(src, "manifest.json"))); p = m["path"]
    if os.path.exists(p): sys.exit("STOP: something is already at " + p)
    b = (m["branch"] or "").replace("refs/heads/", "")
    same = b and git(MAIN, "rev-parse", "-q", "--verify", "refs/heads/" + b, ok=(0, 1)).stdout.strip() == m["head"]
    git(MAIN, "worktree", "add", *([p, b] if same else ["--detach", p, m["head"]]))
    for d in m["dirs"]: os.makedirs(L(os.path.join(p, d)), exist_ok=True)
    for r, h in m["hashes"].items():
        if r == ".git": continue
        shutil.copy2(L(os.path.join(src, "files", r)), L(os.path.join(p, r)))
        if sha(os.path.join(p, r)) != h: sys.exit("STOP: differs after restore: " + r)
    relink(p, m["links"])
    print("RESTORED", p, "on", b if same else "its commit (branch has moved on)" if b else "its commit")
if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["list"]: lst()
    elif len(a) == 2 and a[0] == "hold": hold(a[1])
    elif len(a) == 2 and a[0] == "restore": restore(a[1])
    else: sys.exit(__doc__)
