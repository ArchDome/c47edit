"""Scratch: FIXES.md entry for enforcers."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tasks", "FIXES.md")
s = open(p, encoding="utf-8").read()
anchor = "## Done 2026-11-28 (all verified in game)\n"
add = ("- [x] **C1_4 enforcers** (2026-11-29, switch `disguise_enforcers`, `tools/rr_enforcers.py`): Lee Hong's personal\n"
       "      guards (C1_4_TriadLeaderGuard, 14 of them) see through a Red Dragon / bodyguard disguise if 47 lingers within\n"
       "      4 m: HUD hint after ~1.5 s, then they attack (~5 s). Lessons: ObjectVisible -> ValidateAttack is an EDGE event\n"
       "      (fires when 47 comes into view, not while he stays), and these guards' idle routine is blocking animations,\n"
       "      so suspicion is checked at the top of each idle round + in ValidateAttack and accumulates the time between\n"
       "      checks (max 3 s each); a check finding him out of sight / far clears it. Test: tests/test_enforcer.py (hint\n"
       "      10.9 s, spotted 21.1 s; the guard's suit check sees 'RedDragon_Test' in the test copy).\n")
assert anchor in s and "C1_4 enforcers" not in s
open(p, "w", encoding="utf-8").write(s.replace(anchor, anchor + add, 1)); print("ok")
