"""Clear finished worktrees (owner's yes, 2026-12-27). python clear_worktrees.py [--go]
Only: HEAD is inside `next`, status clean apart from mod/assets/dsoal/c47load.dll, nothing changed for 24 h, not on the keep list.
Copies pictures, clips and notes to F:/C47-overflow/old-worktrees first, takes every link away, then `git worktree remove` without --force. Branches stay."""
import fnmatch, os, subprocess, sys, time, shutil, json
if "--go" in sys.argv: sys.exit("switched off 2026-12-27: use tidy.py (holding area)")
GO = False; MAIN = "J:/GameDev/C47"; OUT = "F:/C47-overflow/old-worktrees"; DLL = "mod/assets/dsoal/c47load.dll"
KEEP = """next next-* join-* rehearse-* f9-* campaign-* menu-logic-* pad-casual night-* coin-pose c51-status hideout-* heli-hunt* sus-stages load-timelines*
jungle-* fp-guns snap-* pt-1226 pt-1227* hear-1226 long-sleep laptop-* diff-sync npc-war respawn-ends dying-sound* stats-page-a3 paper-local-a3 music-player-a3
who-fired-a3 chal-hooks-a3 clean-music-a3 detect-clear first-shot wall-blood* second-wind* figure-045 guard-density guards-045 death-045 remote-bomb economy
action-menu-2 item-wheel armory-all pad-status-page h2-map-proof antigravity daily-report owner-first camera-045 bonus-maps* next-map* a2-*
playtest* fresh*""".split()
EXT = {".png", ".jpg", ".jpeg", ".gif", ".mp4", ".webm", ".md", ".txt", ".csv", ".html", ".wav", ".ogg", ".mp3"}
def git(d, *a): return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
def L(p): return "\\\\?\\" + os.path.abspath(p)
def scan(root):
    """(size, links, newest mtime, media files); never goes through a link"""
    size = 0; links = []; new = 0; med = []; st = [root]
    while st:
        d = st.pop()
        for e in os.scandir(L(d)):
            p = os.path.join(d, e.name)
            if e.is_symlink() or e.is_junction(): links.append(p); continue
            if e.is_dir(follow_symlinks=False): st.append(p); continue
            s = e.stat(follow_symlinks=False); size += s.st_size
            if e.name != ".git": new = max(new, s.st_mtime)
            rel = os.path.relpath(p, root).replace("\\", "/")
            if os.path.splitext(e.name)[1].lower() in EXT and not rel.startswith(("build/", "mod/", "plugins/")) and "/target/" not in rel: med.append((rel, s.st_size))
    return size, links, new, med
wts = []; cur = {}
for l in git(MAIN, "worktree", "list", "--porcelain").stdout.splitlines() + [""]:
    if not l:
        if cur: wts.append(cur)
        cur = {}
    else: k, _, v = l.partition(" "); cur[k] = v
why = {}; todo = []; now = time.time()
for w in wts[1:]:
    p = w["worktree"]; n = os.path.basename(p)
    def no(r): why.setdefault(r, []).append(n)
    if not (p.startswith("J:/GameDev/C47-wt/") or p.startswith("J:/GameDev/C47/.claude/worktrees/")): no("elsewhere"); continue
    if any(fnmatch.fnmatch(n, k) for k in KEEP): no("keep list"); continue
    if "locked" in w: no("locked"); continue
    if not os.path.isdir(p): no("folder missing"); continue
    if git(MAIN, "merge-base", "--is-ancestor", w["HEAD"], "next").returncode: no("not in next"); continue
    s = [x[3:] for x in git(p, "status", "--porcelain").stdout.splitlines()]
    if any(x != DLL for x in s): no("other unsaved changes"); continue
    size, links, new, med = scan(p)
    if now - new < 86400: no("changed in the last 24 h"); continue
    tr = set(git(p, "ls-files").stdout.splitlines()); med = [m for m in med if m[0] not in tr]
    todo.append((n, p, size, links, med, bool(s)))
for r in why: print("%-26s %d  %s" % (r, len(why[r]), " ".join(why[r])[:300]))
print("TO CLEAR %d folders, %.1f GB; saving %d files, %.2f GB; %d links" % (len(todo), sum(t[2] for t in todo) / 2**30, sum(len(t[4]) for t in todo), sum(m[1] for t in todo for m in t[4]) / 2**30, sum(len(t[3]) for t in todo)))
targets = sorted({os.path.realpath(l) for t in todo for l in t[3]}); print("links point to:", *targets[:20], sep="\n  ")
inside = [x for x in targets for t in todo if os.path.normcase(x).startswith(os.path.normcase(os.path.abspath(t[1])) + os.sep)]
print("link targets inside a folder to clear:", inside)
if not GO: json.dump([t[:3] for t in todo], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "clear_list.json"), "w")); sys.exit()
before = {x: len(os.listdir(x)) for x in targets if os.path.isdir(x)}; done = 0
for n, p, size, links, med, dll in todo:
    ok = True
    for rel, s in med:
        o = os.path.join(OUT, n, rel); os.makedirs(L(os.path.dirname(o)), exist_ok=True); shutil.copy2(L(os.path.join(p, rel)), L(o))
        ok &= os.path.getsize(L(o)) == s
    if not ok: print("COPY NOT EQUAL, left alone:", n); continue
    for l in links:
        try: os.rmdir(l)                                            # takes away a junction only; fails on a real folder with files
        except OSError: os.unlink(l)
    if any(os.path.lexists(l) for l in links): print("LINK STILL THERE, left alone:", n); continue
    if dll: git(p, "checkout", "--", DLL)
    r = git(MAIN, "-c", "core.longpaths=true", "worktree", "remove", p)
    print(("removed %5.2f GB  " % (size / 2**30) if r.returncode == 0 else "NOT REMOVED (%s) " % r.stderr.strip()[:160]) + n, flush=True); done += r.returncode == 0
    for x, c in before.items():
        if not os.path.isdir(x) or len(os.listdir(x)) != c: print("STOP: a link target changed:", x); sys.exit(1)
print("DONE", done, "of", len(todo))
