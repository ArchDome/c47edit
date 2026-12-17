# a2-deathspace (A2, 2026-12-16)

## Death screen: "Press space to continue this mission (n/m)" still shown, Space still works (owner playtest 031)
- Seen in playtest 031 snapshot 001 (C1_4): "Press space to continue this mission (2/2)".
- Cause: respawn.rs wrote LevelControl total / left (+0x3d0 / +0x3d4) = 0 only on the FIRST call of the event
  handler 0xfd05ae0 for a new LevelControl (RP_LC.swap). Two holes:
  1. The death text is decided in the LevelControl MESSAGE handler 0xfd04ff0 (vtable 0xfeb2f38 slot +0x24, thiscall
     + 1, ret 4): on the "Hitman died" path it posts MSG_WRITESUBTITLE "%s (%d/%d)" when left != 0. 0xfd05ae0 only
     starts running once the death sequence is under way (headless: c47menu_lc stays 0 for 30 s of play), too late.
  2. The counts come back mid-mission: the laptop flow 0xfd30a70 sets the global property lNumberRestarts from a
     mission x difficulty table 0xfd25e60 (C1_4: Easy 5, Normal 2, Pro 1; C1_2: 3 / 1 / 0), and 0xfd04f40 (slot +0x2c)
     plus a message in 0xfd04ff0 copy it into total / left. A LevelControl at a reused heap address was also skipped
     by the swap test (so Space's "Continue" in 0xfd05ae0 still found left != 0).
- Fix (respawn.rs): rp_zero() on every call of 0xfd05ae0, before and after every 0xfd04ff0 message, after 0xfd04f40.
  Test export c47menu_respawn_msg (slots hooked: 1 | 1 << 8).
- Test (test_respawns.py): hooks in; total / left = 2 / 2 written into the LevelControl right before the death (what
  the engine's copy does); at the death left = 0, no bright pixels on the line's row in respawns_dead.png (0 px;
  a build without the message zeroing drew "(2/2)" there: 199 px), Space / Enter don't respawn, failed screen held.
  test_signatures: 2 lines (slots +0x24 / +0x2c, 1 arg each) - PASS.
- Also run: death_reload PASS, newgame PASS, saves_respawn 1 FAIL ("47 not found" just after the Enter load) + 2 PASS
  (flaky, no coupling: saves.rs doesn't touch these fields).
