# trespass-load (off f3e0681d)

## 12-26: a save during a guard's trespass warning (C1_4)
Fault: a load enters a script state from its top. `RREscortApproach` counted the warning there, so F5 during warning 1 loaded as warning 2 and
F5 during the final warning loaded into the attack. Seen first in the brothel beside the Madam; in 044's build the rule is older, not tested there.

Fix (`tools/rr_trespass.py`, only C1_4_AlarmGuard.sdl; the other guard types inherit the state, no other level has the rule): scene int `RR_WarnStep`,
0 = a new warning, 1 = counted, 2 = counted and spoken. Back to 0 where an escort ends (RREscortFollow's end, RREscortOver, RREscortStale's time
run out), not where one begins: after a load RR_Escorter is 0 until the guard's state starts (seen: over 4 s), and a second guard who sees 47 in that
time would have counted the same warning again (read from the script, not seen in a game).
On entry only step 0 counts. Step 2 skips walking up and speaking and goes to RREscortFollow, whose 20 s start anew.
A scene int, not a member: members keep their offsets, and a mark by the guard's number would not survive (numbers are new after a load).
A save made with an older build in the middle of a warning still counts once more: it has no RR_WarnStep.

Test: `tools/tests/test_saves_trespass_warning.py` (F5 while he walks up / speaks the first / speaks the final warning, 47 leaves or stays).

Measured 12-26 (own TEST build, sound off, god on):
- old build (ao_fewer, same rule): F5 while he walks up: 1 -> 2 on loading; the next save (warning 2): 3 = hostile on loading. Red.
- first version of the fix (step set to 0 where an escort begins): right in most loads, but one final-warning load came up as 3. That is the gap above.
- this version: 11 loads in one game, count the same in all (two of them with no escort named right after the load); 47 leaves after the first and the
  final warning: no attack; 47 stays after the final one: attacked 20.3 s after the guard was done. PASS.
