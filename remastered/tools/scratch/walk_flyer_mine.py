"""Run the walkthrough worktree's walk_c1_4 (RE session) with this worktree's c47menu.asi up to the flyer step, saving
its checkpoints into test-results/walk_c1_4_mine (not the walkthrough's own folder), then load the flyer checkpoint
and try to walk (the frozen-47-after-a-talk report)."""
import os, sys
WT = r"J:\GameDev\C47-wt\walkthrough\tools"
sys.path.insert(0, os.path.join(WT, "re")); sys.path.insert(0, os.path.join(WT, "tests"))
MINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import walk_c1_4 as W
W.OUT = os.path.join(MINE, "test-results", "walk_c1_4_mine"); os.makedirs(W.OUT, exist_ok=True)
W.ASI = os.path.join(os.path.dirname(MINE), "mod", "assets", "plugins", "c47menu.asi")
sys.argv = [sys.argv[0], "--until", "flyer", "--keep-saves", "--asi", W.ASI]
W.main()
