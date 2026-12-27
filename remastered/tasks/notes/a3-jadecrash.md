# a3-jadecrash: J22, crash 0xc0000005 at HitmanDlc+0x1c1238 (playtest 042, C1_4, after the in-mission laptop)

Status 2026-12-23 (WIP before the owner's PC restart): analysis done, probe written, NOT yet run, no fix yet.

- The crash is in the CCOM parameter block's SetVal (0x0fe81210) at `test [esi+0x10],ecx` with esi = 0: the field-type
  lookup (0x0fe81760) found no row for the "r" prefix of "rItem". Chain: hero hand items (0x0fd9f410, vfunc 0x4a8 4/2)
  -> item SetState 0x0fdad3e0 (SetVal "lState", sends [item+0xe1]) -> item handler 0x0fdad5c0 (+0x56
  SetVal("rItem", [esi-4])) -> crash. In hand: the M60; 7 s after leaving the laptop.
- The prefix table (HitmanDlc .data 0x0fefc440, 21 rows x 20 bytes; "r" = row 5 at +100) is intact in the file (the
  shipped HitmanDlc.dlc is byte-identical to GOG's), so it was overwritten at run time. Nothing writable precedes it.
- The laptop's StateWeapon logged "Couldn't locate item" for giveall items with no hi-res group (J23b).
- Probe tools/scratch/probe_jade_crash.py: real-time C1_4 + giveall; compares the table (dlc+0x23c440, 420 bytes)
  with the clean file bytes; opens the laptop (B, then I), lists the shown State* objects and buttons, screenshot
  test-results/jade_laptop.png. Next: run it (from tools/: python scratch/probe_jade_crash.py); if the table changes,
  a tools/re/watch.py write breakpoint on dlc+0x23c440+100 names the writer; then the fix + a repro test + a mutate.
- Needs a test install: python tools/worktree_setup.py in this worktree first (or run the probe from a3-keysrow,
  which has one).

## Handover 2026-12-23 evening: ANALYSIS ONLY - no fix, not reproduced

- Probe run once (from a3-keysrow, C1_4 + giveall, real time; log a3-scratch/p_jade_probe.txt): the prefix table was CLEAN
  at the start, after the laptop key and after I. So giveall alone does not damage it.
- The laptop never opened (laptop_up 0, no State* objects shown): posted keys do not open the in-mission laptop in the
  harness (lappage.rs, test exports comment). The suspected step, the laptop's weapon previews, was NOT exercised.
- Still an inference, not seen: that the table is overwritten at run time, and that the laptop previews do it.
- Next: a way to open the in-mission laptop in the harness (or attach to an owner session), then compare the table after
  each (i) click on an item without a preview group, with tools/re/watch.py on dlc+0x23c440+100 to name the writer.
- The crash can still happen: giveall + in-mission laptop + weapon previews in C1_4 is the known recipe (042).
