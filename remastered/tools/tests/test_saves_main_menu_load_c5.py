"""Automated headless test: test_saves_main_menu_load for C5_2 (review 12-23, item 3): a save from the level list's
last row, below the test profile's greyed-out C5_1, loads from the main menu (checkpoint.rs menu_screen clicks row
mission+1 of the rows sorted by height). Same checks as test_saves_main_menu_load but no Uzi.
Muted, hidden desktop, no real mouse. RUN_ALONE. Exit 0 = PASS.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_saves_main_menu_load as mm

RUN_ALONE = True

if __name__ == "__main__":
    sys.exit(0 if mm.main("C5_2") else 1)
