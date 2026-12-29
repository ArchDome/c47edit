# Throwing and disarming: what the lock held back (unlocked 2026-12-29 by the owner)
The 12-24 comparison is dropped, never scored. One branch from join-11f, account 3. Merging into main and playtests still need the owner's yes.
1 throw-stale-body 43b0e3f4: crash fix (a stale body after a load is pushed). Has no finished test: read it anew, prove it red then green.
2 The hand is read at hero +0x4c in throw_any.rs (8 places): empty hands in C5_1, C2_2, C1_4's restaurant = G does nothing. Use checkpoint.rs hand_item, as the
  other files do since hand-read. Bare ray in first_hit_mask (~line 206): guard it as purecall-load did for 13 others.
3 disarm-room a434ec3f: disarmed in a room off the level origin, he never gets his gun back.
4 Both fault lists: `git show ab-p-review:tasks/notes/ab-p-review.md` (5), `git show ab-l-review:tasks/notes/ab-l-review.md` (9). Several are the same (G in cutscenes, at
  death, in the pause menu). Found by reading: check each in today's code first. Worst: gun picked up but never fired; possible crash throwing in a lift;
  arrows of time (bullet time counts a hold as a tap; high frame rates throw too high).
5 test_disarm (N10): he picks up a gun 1.7 m away. Now free to judge.
6 Lee Hong's bodyguards on time: ab-p-enforcer 43512bbb5 or ab-l-enforcer f8aa04400. Warn 1-3 s, attack 4-7 s. Run each one's test on both patches, take the
  one that passes more, or the smaller if equal. Check it against suspicion_stages.
