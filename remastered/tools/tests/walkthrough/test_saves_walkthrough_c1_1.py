"""Saves through a real play of C1_1: play N, F5, play N+1, F9, N's checks again (tests/walkthrough/
test_saves_walkthrough.py; walk data re/walks/C1_1.ini). [--until STEP] [--from STEP]. RUN_ALONE.
Not yet run (2026-12-03): the walk needs its first calibration run (tasks/notes/walkthrough-c1_1.md, "Open").
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_saves_walkthrough as T

RUN_ALONE = True

if __name__ == "__main__":
    T.run("C1_1")
