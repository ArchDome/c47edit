"""Live test (Q48): test_water_guns' second half - the C4_1 river and Lee Hong's garden stream (C1_4): a gun dropped or
thrown by 47 from the bank sinks under the water (the same code and checks as test_water_guns.py, which runs the C2_2 / C2_1
harbours; split in two for run_all's 900 s per test). No guard part here (the bank spots have no guard in reach).
Cause and fix: see test_water_guns.py (rr_water_walls.clear_water: the water surfaces BlockSight 0).
UNFIX (mutate.py sabotage): the level copies get the water surfaces' BlockSight 1 back: expected FAIL.
python tests/test_water_guns_banks.py [C4_1|C1_4] [--no-drop] [--no-throw]      exit 0 = pass
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_water_guns as T

RUN_ALONE = False
UNFIX = False                                  # mutate.py: the water surfaces BlockSight 1 again (as before the fix): expected FAIL
MUTATE = [("const", "UNFIX", True)]

if __name__ == "__main__":
    T.UNFIX = UNFIX
    sys.exit(T.main(("C4_1", "C1_4")))
