"""Scratch: audit the GitHub backup branch (our remastered/ folder, every version in its history, and our commit
messages / identities) for the words in ../backups/private_terms.txt (local only, never uploaded).
python scratch/audit_github.py"""
import os, re, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(os.path.dirname(HERE))
REPO = os.path.join(os.path.dirname(C47), "c47edit-archdome"); BRANCH = "remastered-restored"
TERMS = os.path.join(C47, "backups", "private_terms.txt")

def git(*a, binary=False):
    r = subprocess.run(["git", "-C", REPO] + list(a), capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")

words = [w.strip() for w in open(TERMS, encoding="utf-8") if w.strip() and not w.startswith("#")]
rx = re.compile(r"(?i)(?<![A-Za-z])(" + "|".join(re.escape(w) for w in words) + r")(?![A-Za-z])")
hits = collections.defaultdict(set)
def scan(text, where):
    for i, line in enumerate(text.splitlines(), 1):
        m = rx.search(line)
        if m: hits[(m.group(0).lower(), line.strip()[:140])].add("%s:%d" % (where, i))

ours = "master.." + BRANCH
print("identities:", set(git("log", ours, "--format=%an <%ae> / %cn <%ce>").splitlines()))
scan(git("log", ours, "--format=%s%n%b"), "commit messages")
for l in git("rev-list", "--objects", ours).splitlines():
    sha, _, path = l.partition(" ")
    if not path.startswith("remastered/") or git("cat-file", "-t", sha).strip() != "blob": continue
    data = git("cat-file", "-p", sha, binary=True)
    scan(path, "PATH")
    if b"\0" not in data[:4000]: scan(data.decode("utf-8", "replace"), path + "@" + sha[:7])
for (w, line), where in hits.items():
    print("%-14s %s\n    in %s" % (w, line, ", ".join(sorted(where)[:4])))
print("hits:", len(hits))
