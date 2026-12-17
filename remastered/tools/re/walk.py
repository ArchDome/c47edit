"""Cheat-free headless play-through of one level from its walk data (re/walks/<LEVEL>.ini; format in re/walklib.py).
python re/walk.py LEVEL [--until STEP] [--from STEP] [--keep-saves] [--plan] [--probe] [--shots]
  --plan        offline: every go / pick_up / use target in order, with its room path (no game)
  --probe       start the level, print 47's position / inventory / characters and the turn calibration, stop
  --keep-saves  F5 after each step, copy the quicksave to re/headless_runs/walk_<level>/<step>.*
  --from STEP   start the level, put <step>.* back as the quicksave, F9, go on from there
Check tools/test-results/ship.lock (main checkout) before a game run: no runs while it exists.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import walklib

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    walklib.main_level(sys.argv[1].upper())
