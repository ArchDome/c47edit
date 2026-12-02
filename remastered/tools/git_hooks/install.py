"""Install the pre-commit check into the shared git hooks folder (covers main and every worktree). Run once:
python tools/git_hooks/install.py
"""
import os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
common = subprocess.run(["git", "-C", HERE, "rev-parse", "--git-common-dir"], capture_output=True, text=True).stdout.strip()
common = os.path.abspath(os.path.join(HERE, common)) if not os.path.isabs(common) else common
hook = os.path.join(common, "hooks", "pre-commit")
os.makedirs(os.path.dirname(hook), exist_ok=True)
script = os.path.join(HERE, "pre_commit.py").replace("\\", "/")
open(hook, "w", newline="\n").write('#!/bin/sh\nexec python "%s"\n' % script)
print("installed", hook)
