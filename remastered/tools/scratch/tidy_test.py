"""Tries to make tidy.py lose something, on a dummy project in the scratch folder only."""
import json, os, subprocess, sys, time, glob
import importlib.util
T = os.path.join(sys.argv[1], "tidy-test-" + time.strftime("%H%M%S")).replace("\\", "/"); M = T + "/main"; R = T + "/wt"; H = T + "/hold"; K = T + "/keep.txt"; S = T + "/shared"
os.makedirs(R); os.makedirs(H); os.makedirs(S); os.makedirs(M); open(S + "/precious.txt", "w").write("shared"); open(K, "w").write("kept*\n")
env = dict(os.environ, TIDY_MAIN=M, TIDY_ROOT=R, TIDY_HOLD=H, TIDY_KEEP=K, TIDY_AGE="3600"); os.environ.update({k: env[k] for k in env if k.startswith("TIDY")})
here = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location("tidy", here + "/tidy.py"); tidy = importlib.util.module_from_spec(sp); sp.loader.exec_module(tidy)
def g(d, *a): return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", d, *a], check=True, capture_output=True, text=True).stdout.strip()
def put(p, t="x"): os.makedirs(tidy.L(os.path.dirname(p)), exist_ok=True); open(tidy.L(p), "w").write(t)
def run(*a): r = subprocess.run([sys.executable, here + "/tidy.py", *a], env=env, capture_output=True, text=True); return r.stdout + r.stderr
g(M, "init", "-b", "next"); put(M + "/a.txt"); put(M + "/.gitignore", "build/\n*.log\n"); put(M + "/" + tidy.DLL, "one"); g(M, "add", "-A"); g(M, "commit", "-m", "1")
names = "good detached dllonly kept unsaved untracked notjoined fresh freshignored busy hidden nested target pointer locked open changed corrupt dirtylate lastmoment removefails".split()
for n in names: g(M, "worktree", "add", *(["--detach", R + "/" + n] if n == "detached" else ["-b", n, R + "/" + n]))
W = lambda n: R + "/" + n
long = "/build/" + "/".join(["d" * 60] * 5) + "/deep.bin"
for n in ("good", "detached"): put(W(n) + "/run.log", "only copy " + n); put(W(n) + "/build/x.ini", "ignored"); put(W(n) + long, "deep"); os.makedirs(W(n) + "/build/empty")
os.chmod(W("good") + "/build/x.ini", 0o444)
def junc(a, b): subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(a), os.path.normpath(b)], check=True, capture_output=True)
junc(W("good") + "/build/link", S)
put(W("dllonly") + "/" + tidy.DLL, "two"); put(W("removefails") + "/" + tidy.DLL, "three"); os.makedirs(W("removefails") + "/build"); junc(W("removefails") + "/build/link", S); put(W("unsaved") + "/a.txt", "changed"); put(W("untracked") + "/new.py"); put(W("notjoined") + "/b.txt"); g(W("notjoined"), "add", "-A"); g(W("notjoined"), "commit", "-m", "2")
put(W("freshignored") + "/run.log"); put(g(W("busy"), "rev-parse", "--absolute-git-dir") + "/BISECT_LOG")
put(W("hidden") + "/a.txt", "secret edit"); g(W("hidden"), "update-index", "--skip-worktree", "a.txt")
put(W("nested") + "/build/proj/f.txt"); g(W("nested") + "/build/proj", "init"); os.makedirs(W("target") + "/build"); os.makedirs(W("pointer") + "/build"); junc(W("pointer") + "/build/into", W("target") + "/build"); g(M, "worktree", "lock", W("locked"))
old = time.time() - 7200
for n in names:
    if n == "fresh": continue
    for r in tidy.scan(W(n))[0]:
        if n == "freshignored" and r == "run.log": continue
        q = tidy.L(W(n) + "/" + r); ro = not os.access(q, os.W_OK); os.chmod(q, 0o666); os.utime(q, (old, old)); ro and os.chmod(q, 0o444)
    h = g(W(n), "rev-parse", "--absolute-git-dir") + "/HEAD"; os.utime(h, (old, old))
def snap(n): f, d, l = tidy.scan(W(n)); return {r: tidy.sha(W(n) + "/" + r) for r in f if r != ".git"}, sorted(d), l
before = {n: snap(n) for n in names}; fails = []
def ok(c, t): print("ok   " if c else "FAIL ", t); c or fails.append(t)
o = run("list"); go = {l.split()[-1] for l in o.splitlines() if l.startswith("COULD GO")}
ok(go == {"good", "detached", "dllonly", "pointer", "open", "changed", "corrupt", "dirtylate", "lastmoment", "removefails"}, "only finished folders are listed: " + " ".join(sorted(go)))
ok(all(snap(n) == before[n] for n in names), "listing changes nothing")
pid = [l for l in o.splitlines() if l.startswith("PLAN")][0].split()[1].rstrip(":")
put(W("changed") + "/run.log", "work after the list"); f = open(W("open") + "/a.txt")
# a copy that goes wrong, and a write during the copy, are forced from inside
real_sha, real_copy = tidy.sha, tidy.shutil.copy2; plan = {x["name"]: x for x in json.load(open(H + "/plan-%s.json" % pid))["items"]}
def attempt(n):
    try: tidy.hold_one(plan[n], {}); return "HELD"
    except tidy.Stay as e: return str(e)
def badcopy(a, b): real_copy(a, b); b.endswith("a.txt") and open(b, "a").write("!")
tidy.shutil.copy2 = badcopy; r = attempt("corrupt"); tidy.shutil.copy2 = real_copy; ok("copy differs" in r and snap("corrupt") == before["corrupt"], "bad copy: folder stays (%s)" % r)
def late(a, b): real_copy(a, b); a.endswith("a.txt") and put(W("dirtylate") + "/late.log", "written during the copy")
tidy.shutil.copy2 = late; r = attempt("dirtylate"); tidy.shutil.copy2 = real_copy; ok(r != "HELD" and os.path.isfile(W("dirtylate") + "/late.log"), "written to during the copy: folder stays (%s)" % r)
real_ren = tidy.os.rename
def ren(a, b): b.endswith(".tidy-out") and put(a + "/last.log", "written at the last moment"); real_ren(a, b)
tidy.os.rename = ren; r = attempt("lastmoment"); tidy.os.rename = real_ren
ok("last moment" in r and os.path.isfile(W("lastmoment") + "/last.log") and g(W("lastmoment"), "rev-parse", "--show-toplevel").endswith("/lastmoment"), "written in the last instant: put back, file safe (%s)" % r[:60])
real_git = tidy.git
def nogit(d, *a, **k):
    if a[:2] == ("worktree", "remove"): raise tidy.Stay("forced failure")
    return real_git(d, *a, **k)
tidy.git = nogit; r = attempt("removefails"); tidy.git = real_git; ok("forced" in r and snap("removefails") == before["removefails"] and g(W("removefails"), "status", "--porcelain").strip() == "M " + tidy.DLL, "removal fails: put back whole and working")
mv = K + ".away"; os.rename(K, mv); o = run("hold", pid); ok("STOP" in o and all(os.path.isdir(W(n)) for n in names), "keep list missing: stops, nothing moved"); os.rename(mv, K)
o = run("hold", pid); print("   | " + o.strip().replace("\n", "\n   | ")); f.close()
held = {l.split()[1] for l in o.splitlines() if l.startswith("HELD")}
# corrupt may go now (a good copy this time); removefails needs a fresh list after its failed try (git rewrote its .git file)
ok(held == {"good", "detached", "dllonly", "pointer", "corrupt"}, "moved exactly these: " + " ".join(sorted(held)))
ok(all(not os.path.exists(W(n)) for n in held) and all(os.path.isdir(W(n)) for n in names if n not in held), "all others still there")
ok(open(S + "/precious.txt").read() == "shared" and os.path.isdir(W("target") + "/build"), "what links pointed to is untouched")
ok(snap("unsaved") == before["unsaved"] and snap("untracked") == before["untracked"] and snap("hidden") == before["hidden"], "unsaved work is untouched")
p2 = [l for l in run("list").splitlines() if l.startswith("PLAN")][0].split()[1].rstrip(":"); o = run("hold", p2)
h2 = {l.split()[1] for l in o.splitlines() if l.startswith("HELD")}; ok(h2 == {"removefails", "open", "target"}, "a fresh list takes those only held up (target: the folder linking into it is in the holding area too): " + " ".join(sorted(h2))); held |= h2
g(M, "reflog", "expire", "--expire=now", "--all"); g(M, "gc", "--prune=now", "-q")
for n in sorted(held):
    o = run("restore", n); s = snap(n) if os.path.isdir(W(n)) else None; ok(s == before[n], "restored exactly, with ignored files and links: " + n + ("" if s == before[n] else " " + o[-200:]))
ok("STOP" in run("restore", "good"), "restore never overwrites")
p = json.load(open(H + "/plan-%s.json" % pid)); p["when"] -= 90000; json.dump(p, open(H + "/plan-old.json", "w")); ok("STOP" in run("hold", "old"), "a list older than a day is refused")
print("\n%s  (%s)" % ("ALL PASS" if not fails else "%d FAILED" % len(fails), T)); sys.exit(bool(fails))
