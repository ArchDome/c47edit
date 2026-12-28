"""Back up our own work (code + docs, never game data) to the user's c47edit fork on GitHub.

python backup_to_fork.py ["commit message"] [--no-push] [--dry-run]

Repo: J:/GameDev/c47edit-archdome (clone of https://github.com/ArchDome/c47edit), branch `remastered-restored`,
folder `remastered/`. `master` (the editor itself) is never touched.

Allowlist only: tools/ and plugins/ source, mod/features.ini, tasks/*.md, README.md. Never copied: game files
(.zip/.spk/.pal/.dxt/.wav/.sdl/...), screenshots, binaries, build output, the downloaded decompilation, third-party
mods, editors, archives, test copies. Every run re-mirrors the allowlist (deleted files disappear from the branch).
"""
import fnmatch, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
REPO = os.path.join(os.path.dirname(C47), "c47edit-archdome")
BRANCH = "remastered-restored"; DEST = os.path.join(REPO, "remastered")
INCLUDE = [("tools", True), ("plugins", True), ("mod/features.ini", False), ("tasks", True), ("README.md", False)]
ALLOW_EXT = {".py", ".md", ".txt", ".json", ".cmd", ".bat", ".ini", ".rs", ".toml", ".spec", ".lock", ".a", ".java"}   # .lock/.a: plugin builds (Cargo.lock, empty stublibs)
SKIP_DIRS = {"C47Saves", "Feedback", "side-sessions", "daily", "usage", "__pycache__", "test-results", "headless_runs", "_downloads", "target", ".git", "_tmp_install"}
SKIP_FILES = ["*.png", "*.zip", "*.bin", "*.pkl", "*.sdl", "*.dll", "*.exe", "*.wav", "*.spk", "*_list.txt",
              "*.tmp*", "Levels.xlsx", "CONTRACTS.xlsx", "AUTOPILOT.md", "*-prompt.txt", "coordinator-*.md"]      # AUTOPILOT, side-sessions, daily, usage: how the owner's week and accounts run, not for a public page
MAX_BYTES = 2_000_000
IDENTITY = ("ArchDome", "ArchDome@users.noreply.github.com")      # GitHub no-reply address, not a personal email

def wanted(path):
    name = os.path.basename(path)
    if any(fnmatch.fnmatch(name, p) for p in SKIP_FILES): return False
    if os.path.splitext(name)[1].lower() not in ALLOW_EXT: return False
    return os.path.getsize(path) <= MAX_BYTES

def collect():
    out = []
    for rel, is_dir in INCLUDE:
        src = os.path.join(C47, rel)
        if not os.path.exists(src): continue
        if not is_dir:
            if wanted(src): out.append(rel)
            continue
        for d, ds, fs in os.walk(src):
            ds[:] = [x for x in ds if x not in SKIP_DIRS and not x.startswith(("_tmp", "playtest-", "pt0", "main-before-"))]   # _tmp*: scratch output (e.g. _tmp_crouch holds data built from the owner's Contracts)
            for f in fs:
                p = os.path.join(d, f)
                if wanted(p): out.append(os.path.relpath(p, C47).replace("\\", "/"))
    return sorted(out)

def git(*a, check=True):
    return subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True, check=check, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

# Words that must never reach GitHub (personal details; swearing is no longer filtered): one per line in ../backups/private_terms.txt,
# which lives only on this PC (and its F: mirror) - the list itself is never uploaded. A hit stops the backup.
TERMS = os.path.join(C47, "backups", "private_terms.txt")

def private_hits(files, msg):
    if not os.path.exists(TERMS): return ["no %s - refusing to push unchecked" % TERMS]
    words = [w.strip() for w in open(TERMS, encoding="utf-8") if w.strip() and not w.startswith("#")]
    rx = re.compile(r"(?i)(?<![A-Za-z])(" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z])")
    hits = []
    for rel in files + ["<commit message>"]:
        text = msg if rel == "<commit message>" else open(os.path.join(C47, rel), encoding="utf-8", errors="replace").read()
        for i, line in enumerate([rel] + text.splitlines()):
            m = rx.search(line)
            if m: hits.append("%s:%d: %r" % (rel, i, m.group(0)))
    return hits

def main():
    unknown = [a for a in sys.argv[1:] if a.startswith("-") and a not in ("--no-push", "--dry-run")]
    if unknown:
        sys.exit(__doc__.strip().splitlines()[2] + "\nunknown option: " + " ".join(unknown))
    msg = next((a for a in sys.argv[1:] if not a.startswith("--")), "Backup: Remastered and Restored tools and notes")
    files = collect()
    bad = private_hits(files, msg)
    if bad: sys.exit("NOT backed up - private terms found:\n  " + "\n  ".join(bad[:20]))
    if "--dry-run" in sys.argv:
        print("\n".join(files)); print(len(files), "files"); return
    if git("rev-parse", "--verify", BRANCH, check=False).returncode != 0:
        remote = git("ls-remote", "--heads", "origin", BRANCH, check=False).stdout.strip()
        if remote: git("fetch", "origin", BRANCH); git("checkout", "-B", BRANCH, "origin/" + BRANCH)
        else: git("checkout", "-b", BRANCH)
    else:
        git("checkout", BRANCH)
    git("config", "user.name", IDENTITY[0]); git("config", "user.email", IDENTITY[1])
    if os.path.isdir(DEST): shutil.rmtree(DEST)
    for rel in files:
        dst = os.path.join(DEST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(C47, rel), dst)
    with open(os.path.join(DEST, "README.md" if "README.md" not in files else "BACKUP.md"), "w", encoding="utf-8") as f:
        f.write("# Hitman: Codename 47 - Remastered and Restored (work backup)\n\n"
                "Tools, plugins and notes for the C47 mod, built around c47edit. Code and docs only: no game files\n"
                "are included (the tools work on a local GOG install). Mirrored by `tools/backup_to_fork.py`.\n")
    git("add", "-A", "remastered")
    if not git("status", "--porcelain").stdout.strip():
        print("nothing changed"); return
    git("commit", "-q", "-m", msg)
    print(git("log", "--oneline", "-1").stdout.strip(), "|", len(files), "files")
    if "--no-push" not in sys.argv:
        r = git("push", "-u", "origin", BRANCH, check=False)
        print((r.stdout + r.stderr).strip()[-800:])
        sys.exit(r.returncode)

if __name__ == "__main__":
    main()
