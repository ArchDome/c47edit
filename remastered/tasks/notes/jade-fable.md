# jade-fable (2026-12-24): the Jade Figurine crash, third pass

Branch `jade-fable`, from `swarm-next`. Earlier passes: `minigun-jade-1224.md`, `a3-jadecrash.md`.

## Result in one line

The writer is still not found. New: two more conditions ruled out by a run, a list of what the engine code was read
for, and a safety net that turns the crash into a logged repair (`plugins/c47menu/src/data_heal.rs`).

## What the crash is (unchanged)

0xc0000005 at HitmanDlc+0x1c1238: the parameter block's SetVal (0x0fe81210) asked the prefix lookup (0x0fe81760) for
the type of "rItem" and got NULL. The name pointer in ebx is right in both reports (base + 0x22074c), so one of these
constants was overwritten earlier: the string "rItem" (rva 0x22074c), the type table's row r letter (0x23c4a7) or that
row's letter count (0x23c4a8). The row "l" lookup worked microseconds earlier in the same call chain (stale 0x23c468 on
the stack).

## Ruled out in this pass

Run (042's own plugins and C1_4, real time, 640x480, both pages made read-only from outside so a write would fault):
- HitmanDlc NOT at its preferred base (`C47_REBASE_DLC=1`, it loaded at 0x0f7f0000). In 042 it was at 0x12cf0000, in
  030 at 0x12eb0000, the harness always had it at 0x0fcc0000 before.
- A 3 s freeze of every game thread on each of the nine preview pages (owner's order from 042), then F12, then the
  next preview: what a 2560x1440 snapshot's PNG write on the game thread does to the next frame's time step.
- After that: leave the laptop, 8 s idle, ten weapon draws. No write to either page, `rItem` and the table as shipped,
  only the known map globals at 0x243d10 changed.
  Script: `tools/scratch/jf_stall.py` (jade_map.py + the freeze + a laptop key loop). `tools/scratch/repl.py` here
  also copies C1_4_Laptop.zip to where a game started straight into the level looks for it; without that the laptop
  does not open ("Game Release only supports packed scenes") and the run proves nothing. My first two tries were lost that way.

By reading (clean HitmanDlc / System / EngineData and the decompile; nothing copied here):
- The prefix lookup returns NULL only for a NULL name, a wrong first letter or a wrong count: no cache, no other state.
- No relocation entry lies in or next to either spot (nearest 0x220568 / 0x220780 and 0x23bbd8 / 0x23c7f0), so neither
  the loader nor a patch written before relocation can add the load offset to them.
- The param block module (new, set, copy, remove, free) and RefTab write only into their own heap blocks.
- The engine allocator: free(p) decrements the dword at p-0xc and returns while it is above 0; the pool behind it
  (System 0x0ffc75d0 / 0x0ffc7970) checks its boundary tags and stops with INT3 on a bad one. A free of the neighbouring
  string "MainControl_C1_4" (0x220754) would hit "strOption"'s tail, not "rItem".
- No `%n`, no scanf family in the three binaries.
- The weapon preview state (vtable 0x0feb8024, init 0x0fd408a0, the methods after it) shows no time-step driven index in the methods read (init, the two
  teardown methods, the model placement 0x0fd41520, the text page 0x0fd41080).
- The C1_4-only code that uses the two neighbouring literals (0x0fcce340, 0x0fcce450: "Pick Up" messages with
  rItem / strOption) only passes them as names.
- Plugins: only saves.rs calls into the param block module, with its own "rItem\0".

## Still not matched in the harness

2560x1440 itself, dsoal + DDrawCompat, a long session before the laptop (24 min in 042), save loads, the Options
screens, the real ASI loader (plugins start while HitmanDlc is listed but not yet relocated: `common/reloc.rs` waits
for one .rdata slot only; .data is relocated after it. No path from there to the two spots found, see above).

## The safety net: data_heal.rs ([Menu] DataHeal=1, every build)

The plugin's worker compares both known spots (28 bytes) every 10 ms. A spot found changed on 3 ticks running is
written back with the shipped bytes (real VirtualProtect, the old protection restored, so the trap's read-only pages
stay read-only), counted in the export `c47menu_heal` and logged as a "heal" event with the damaged bytes (session log,
playtest builds). Three ticks so that the write trap has logged writer, bytes and stack first.
- Both crashes came seconds after the laptop visit, not in it (042: 7 s after the laptop scene was popped; 030: after
  the level load that followed), so if the laptop visit does the damage it sits for seconds before an item state change
  trips over it. A repair within 30 ms covers that.
- Not covered: an item state change in the 30 ms between damage and repair. And whatever else the unknown writer
  overwrites: the repair only knows these 28 bytes.
- It is a net, not the fix. The trap (data_trap.rs, DataTrap=1 in playtest builds) is still what will name the writer:
  after the next playtest look for "trap", "trapbytes", "trapstack" and now "heal" in Feedback/session_*.jsonl. A
  "heal" line without a "trap" line before it means the write did not fault (Windows itself wrote, or the page was
  made writable by someone else).

Tests: `tests/test_data_heal.py` (three spots damaged from outside in a release build: repaired, weapons drawn, game
lives; the same through the engine's own code with the trap on: repaired, pages read-only again, logged; DataHeal=0:
the damage stays). `test_data_trap.py` and `test_crash_report.py` damage these spots on purpose and now set DataHeal=0.

Results of the runs: see the end of this file.

## One more lead read: the pistol ammo preview ("Event ItemState for %s is in ZROOT")

Both crashing sessions and 007's stack overflow had this warning before the crash. Read: the event's dispatcher
0x0fdab4d0 (the 0x141-byte object's two strings are set up before anything else), its init 0x0fdafb40 (in the ZROOT
case it logs, then asks its own event record to end; nothing is left half set up that is freed later), its message
handler 0x0fdb0060 (reads "rItem" from the message, writes nothing to the name). Clean. What reading cannot show is a
stale object written through after its memory was reused, for example by a param value record, whose second dword is
the row pointer (a decrement at row + 4 would make the letter count 0). That needs the trap.

## Test results (2026-12-24, after tools/build_plugins.py and tools/build_mod.py)

- `run_all.py data_heal data_trap crash_report`: data_heal, data_trap_session and crash_report passed; data_trap failed on
  a line I had broken (my comment swallowed `; log = Log()`); fixed, `run_all.py data_trap`: 2 of 2 passed.
- `mutate.py data_heal`: the DataHeal=0 run is red ("release build: switched on FAIL"), as it should be. mutate.py's
  own green baseline run timed out twice waiting 900 s for a game slot, so mutate.py prints "NOT proven"; the green
  run is the run_all one above.

## Out of leads

Nothing further to follow by reading or in the harness. The next step is the owner's next playtest: DataTrap names the
writer, DataHeal keeps the game alive. If a "heal" line appears with no "trap" line, look at Windows-side writes
(ReadFile / a driver) and at whoever makes the page writable.
