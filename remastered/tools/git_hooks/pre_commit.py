"""Git pre-commit check for every checkout (main + all worktrees; installed by tools/git_hooks/install.py):
- staged .py files must compile (2026-12-01: an unescaped quote in build_mod.py broke every build)
- no leftover merge conflict markers in staged text files
Takes well under a second. Skip once with `git commit --no-verify` only if the owner asks.
"""
import py_compile, subprocess, sys

def staged():
    r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], capture_output=True, text=True)
    return [f for f in r.stdout.splitlines() if f.strip()]

def main():
    bad = []
    for f in staged():
        if f.endswith(".py"):
            try: py_compile.compile(f, doraise=True, cfile=None)
            except py_compile.PyCompileError as e: bad.append("%s: does not compile:\n  %s" % (f, str(e).strip().splitlines()[-1]))
            except OSError: pass
        if f.endswith((".py", ".rs", ".md", ".txt", ".ini", ".json", ".toml", ".sdl", ".ps1", ".bat")):
            blob = subprocess.run(["git", "show", ":" + f], capture_output=True).stdout
            for line in blob.splitlines():
                if line.startswith((b"<<<<<<< ", b">>>>>>> ")) or line == b"=======":
                    bad.append("%s: merge conflict marker left in" % f); break
    if bad:
        print("pre-commit check failed:\n" + "\n".join(bad)); sys.exit(1)

if __name__ == "__main__":
    main()
