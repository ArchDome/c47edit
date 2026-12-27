"""Automated headless test: test_saves_main_menu_load with the menu route going wrong (review 12-23, item 2a): game 2
sets c47menu_sv_skip 2048, so the route clicks the row below the C1_2 save's (C1_3). checkpoint.rs compares the
mission reached with the one the route went for before the replay and gives up (CK_END_LEVEL: c47menu_sv_err 0x90a,
"Unknown mission"); levels.ini keeps the save's name; the difficulty is back to what it was before the load.
Muted, hidden desktop, no real mouse. RUN_ALONE. Exit 0 = PASS.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_saves_main_menu_load as mm

RUN_ALONE = True

if __name__ == "__main__":
    sys.exit(0 if mm.main("C1_2", guard=True) else 1)
