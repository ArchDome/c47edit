"""Cheat-free headless play-through of C1_1 from its walk data re/walks/C1_1.ini (re/walklib.py; notes:
tasks/notes/walkthrough-c1_1.md). Options as re/walk.py: [--until STEP] [--from STEP] [--keep-saves] [--plan] [--probe]
Check tools/test-results/ship.lock (main checkout) before a game run.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import walklib

if __name__ == "__main__":
    walklib.main_level("C1_1")
