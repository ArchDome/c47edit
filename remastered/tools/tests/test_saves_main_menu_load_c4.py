"""Automated headless test: test_saves_main_menu_load for C4_1 (12-25): its scene names go on with '_'
("C4_1_River.zip"), so a save there got no mission name and a main-menu load ended in CK_END_LEVEL (sv_err 0x90a).
Same checks as test_saves_main_menu_load but no Uzi.
Muted, hidden desktop, no real mouse. RUN_ALONE. Exit 0 = PASS.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_saves_main_menu_load as mm

RUN_ALONE = True

if __name__ == "__main__":
    sys.exit(0 if mm.main("C4_1") else 1)
