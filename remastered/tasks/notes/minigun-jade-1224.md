# minigun-jade-1224 - why the C1_4 minigun vanishes, the Jade Figurine crash, the in-mission laptop in the harness

## Minigun vanishes while firing (C1_4): CAUSE PROVEN, cured by the merged armory fix (c062c907)

- What happens: while 47 aims, the right hand's bone matrix (bone 17, model at hero +0x1f6, matrices +0x18) and its
  finger bones 18-20 are all zeros, position still right. The held gun hangs on that bone, so hand, gun and flash
  collapse to a point. It stays so for as long as the trigger is held and ~16 frames after.
- Why: the aim pose (HitmanDlc 0x0fda27c0) calls hero vfunc 0x680 (0x0fda3480), which turns the hand so the weapon
  points at the target. It asks the weapon for its aim vector (weapon vfunc 0x4f0 = 0x0fdaede0, cached at weapon
  +0x103, length +0x10f). That vector is computed by 0x0fdaee90 from the grip to the muzzle part, and the muzzle part
  is found as "the part whose ItemState refers to an object of class 0x200017" = the bullet trace. The playtest 042
  C1_4 minigun has no trace (the armory left PosBox_MuzzleExit's ref null), so no muzzle part is found, the vector
  stays (0, 0, 0) and the matrix built from it is zero.
- Proof in one running game (042 C1_4): firing = bones 17-20 zero; writing only the missing vector (computed from
  the gun's own grip and muzzle positions) = no zero bones; writing zeros back = bones 17-20 zero again.
- Why minigun-c14.md says the armory fix did not cure it: the zip that probe used
  (C47-wt/minigun-walk/scratch/eff/C1_4_fixed.zip, 13:39) has PosBox_MuzzleExit refs [] and no MiniGunFire01; the
  fix that brings the trace was committed at 14:24. The vanishing was never re-tested with a level that has it.
- With the merged fix (clean C1_4 + armory): vector set, hand intact, gun, flash and tracers drawn.
- Test: test_armory_traces.py now also checks the aim vector and the hand matrix in four firing frames.
- Same gap elsewhere: no weapon in the 13 clean missions lacks the trace ref on PosBox_MuzzleExit (scratch scan);
  the test's static part covers the imports for C1_1, C1_4, C2_1, C2_2.
- No plugin change was needed. Playtest builds made before c062c907 (042 and older) still have the bug.

## Jade Figurine crash (HitmanDlc+0x1c1238): NOT reproduced, no fix; the mechanism is now proven

Files: no plugin code changed. Scratch scripts (tools/scratch, not committed) are named where they were used.

### Proven
- The crash means one of two bytes in HitmanDlc's .data was changed at run time: the first letter of the string
  "rItem" (rva 0x22074c) or the "r" in row 5 of the value-type table (rva 0x23c4a4 + 3). Blanking either byte by hand
  in a running C1_4 gives the owner's crash with the same address, the same registers (eax 0, ebx +0x22074c, ecx 4,
  edx 0) and the same first eight HitmanDlc stack entries (1c0623, 22074c, ed616, 22074c, 1c0623, 22e4f0, 23c468,
  ed491), at the next change of any item's state. The crash record cannot tell the two bytes apart.
- Playtest 030's crash_193909 has the same address, registers and those same eight entries.
- The damage can be older than the crash: with the table byte blanked an idle C1_4 once ran on for at least 8 s and
  died at the first weapon draw
  (that crash's address was not recorded); in the two recorded runs, just after the level load, it died within 0.4 s.

### Measured without any damage (string, table and lookup code compared after each step; 640x480 test install)
- 042's own c47menu, c47turn, c47hud and ini files with 042's C1_4, giveall:
  - the owner's nine previews in his order (M60, MP5SD, syringe, Pentagon knife, Silverballer SD, vest, binoculars,
    envelope, Jade Figurine), on the shop list and on the carried-items list he had;
  - snapshots taken on the list page between the previews; leaving the laptop.
  - the matched run (carried-items list, all nine previews confirmed open, two F12 snapshots on the open Silverballer
    SD page as he took them, back to the mission, 8 s wait, ten weapon draws): nothing changed, no crash.
    Once with those three plugins, once with 042's c47gfx.asi as well: same result.
  - with c47gfx.asi and h1w.asi both loaded the mission, the laptop and ten weapon draws ran clean, but the test's
    clicks missed the list (h1w's 2560-wide layout), so no preview was opened: h1w + previews is untested.
- The current c47menu with 042's ini: 12 different previews, leaving with Esc.
- "Couldn't locate item" (items without a preview model) is harmless in these runs.
- The carried-items string the laptop reads (strHitmanInventory) is 1104 bytes with giveall; its buffers are about
  4000 bytes: no overflow there.

### Ruled out by reading
- No shipped .asi, .dll or .exe of 042 holds either address as a constant (scan of all 42 files), so no plugin
  writes there on purpose; the write must go through a computed or stale pointer.
- The engine does no row-index arithmetic on lDetailItem that the copied item table (shop_rows.rs) could upset.

### Seen in the owner's sessions, meaning not known
- Both crashing sessions (042, 030) had an F12 snapshot while a preview page was open, then another preview.
  Sessions with a single preview (041, 031, 009) did not crash this way. Two cases only.
- Not matched in the harness: previews with h1w.asi loaded, 2560x1440, the five minutes of play before the laptop, his
  Options visit 30 s before it, and HitmanDlc loaded away from its preferred address (0x12cf0000 in 042; the harness
  had 0x0fcc0000).

### Who overwrites the bytes (second pass, 04:50-05:45): writer NOT found; what was ruled out, and a trap that will name it
- There is a third spot. The prefix lookup 0x0fe81760 also misses when row 5's letter count (dword at rva 0x23c4a8,
  value 1) is changed; the row's letter byte is right in front of it. So "one of two bytes" above should read: the
  first letter at 0x22074c, the letter at 0x23c4a7, or the count at 0x23c4a8.
- When: every item state change runs the lookup, so the damage came after the last item change that worked. In 042
  that is inside or shortly before the laptop visit (12:42:37-12:44:05), in 030 after the level load (19:36:28).
  Common to both windows: the laptop's map page, wheel notches on the laptop, F12 on an open preview, a preview after it.
- Not a random stray pointer, probably: two sessions eight days apart, HitmanDlc at different addresses, 160 KB of
  .data, the same few bytes. The writer most likely works from an address inside HitmanDlc.
- hints.rs (042, before a46100e9): ruled out by reading and by measurement. Its scan takes only regions of type
  0x20000 (private memory), text and node must lie in the same region; VirtualQuery on both spots in a running game
  gives type 0x1000000 (image). And 030 crashed the same way with a hints.rs that had no mf_write at all.
- Other plugin writes in both 030 (1dcf931) and 042 (20ff850e): no plugin names an address in either 4 KB page
  (every address from 0x0fe00000 up in the sources listed). The writes through found or cached addresses go to fields
  of engine heap objects (menu root, map page, hero, scripts, ragdoll particles, guns, shop entries) or to plugin
  memory. Stale ones could hit freed heap, not the image. dual_buy.rs and armory.rs write at entry +4 / +0xc, the shape
  that would break the count, but the entry comes from the live shop state's own map. NOT ruled out by this: virtual
  calls on freed objects (tasks/notes/ptr-audit-1224.md), which can run any code.
- Engine, from a full disassembly of HitmanDlc: 592 direct writes to its own .data, none in either page (the nearest
  is 0x1ab4 bytes away); 28 indexed writes, all to tables above the type table, index bounded and never negative (debug
  indent text, colour lists, C runtime tables). The parameter module writes only new heap blocks and callers' buffers.
  Name literals passed to the engine's free / reference counting would change strOption or the bytes after rItem, not
  the first letter. h1w.asi holds neither address.
- Runs with 042's own c47menu, c47turn, c47hud, c47gfx and ini files on 042's C1_4 (scratch jade_map.py / jade_wide.sh):
  1. 640x480: laptop map with 47 wheel notches sent, pan and zoom keys, three drags; the owner's nine previews in his order,
     two F12 on the fifth, wheel on the list, leave, ten draws. Nothing changed at the three spots, no crash.
  2. The same with h1w.asi at 1280x720 and the trap below armed all the way: all nine previews open, no crash, nothing
     changed. (Two earlier h1w runs opened no preview; they only count as map + F12 + trap runs.)
  3. test_death_reload's route with the current c47menu alone (C1_2 from the menu, 47 killed, the laptop, the mission
     started again), trap armed from the main menu on (scratch trap_death.py): alive, all three spots intact.
     The test itself is red on this branch with and without the trap, same output ("held after the death" and "still
     held" False): not caused by this work; for the death helper.
  Not covered: the in-mission Options visit (Esc opened no menu in a game started straight into the level), 042's
  own save loads, 2560x1440, dsoal / DDrawCompat, the 24 minutes he had played before it.
- Setting the count to 0 at the end of runs 1 and 2 killed the game within 7 s of weapon draws; the harness recorded
  no crash address for it, so that the count gives the same crash address is from reading, not measured.
- THE TRAP: neither 4 KB page (rva 0x220000 and 0x23c000) is ever written by the engine or a plugin, so both can be made
  PAGE_READONLY once HitmanDlc is loaded. The bad write then faults on the spot and the crash report's address is
  the writer. The runs show that the trap disturbs nothing; it has not caught a bad write yet.

### The trap is built (07:00-08:00): plugins/c47menu/src/data_trap.rs, [Menu] DataTrap=1, PlaytestDebug=1 only
- Both pages read-only from about half a second after start. A write is caught by a VECTORED handler, not by the crash report's
  unhandled-exception filter: that one only runs when no __except of the game took the fault. The handler takes no lock and
  touches no file: it notes writer, target, the 16 bytes there and the stack, makes the page writable, and the
  instruction runs again. 10 ms later the plugin's worker logs it and makes the page read-only again.
- Where to look after the next Jade crash: Feedback/session_<date>.jsonl, events "trap" (writer module+offset, target, line
  before; "= KNOWN SPOT ..."), "trapbytes" (what changed), "trapstack" (who called). The crash report prints the last 3
  writes too, in case the game dies before the worker logged them, and all 20 + 8 bytes of the known spots.
- Limits: a write by Windows itself into the page (ReadFile with a bad buffer) fails instead of faulting and is not logged.
  Memory made writable by someone else first is noticed within half a second, without the writer. While a page
  is open (10 ms after a write) a second write is seen only as changed bytes. Same writer + target: logged twice, then counted.
- First version died at start: kernel32's AddVectoredExceptionHandler is only a forward to ntdll and our export() returns
  the address of the forward's text. Use ntdll's RtlAddVectoredExceptionHandler.
- Tests: test_data_trap.py (deliberate writes on two threads, known spot, four threads hammering both pages for 6 s,
  off = nothing protected), test_data_trap_session.py (a normal session: mission, save, load, death, load, quick restart, in-mission laptop: 0 writes caught), test_crash_report.py (third spot).

## The in-mission laptop opens in the harness (tools/re/laptop.py)

- What blocked it: (1) HitmanDlc's level control allows the laptop only when the game was started from the menu: flag
  +0x1d1 comes from the start scene's name (0x0fd06135), read by the getter 0x0fd06460; (2) the laptop scene's path is
  relative to the start level's folder, so it is looked for in <game>/C1_HongKong/C1_HongKong/; (3) pushing the scene
  stops lockstep frames, so the game must run in real time (lock=False).
- laptop.prepare(level) copies the scene, laptop.allow(g) makes the getter answer yes; then the real key opens it.
- For the carried-items list instead of the shop (no profile in the harness): the byte at 0x0fd30bf4, 1 -> 0.
- test_inventory_key.py now needs the I key to really open the laptop and Esc to close it. Before, it passed on
  the key's redirect alone.
  `run_all.py inventory_key`: 1 of 1 passed; with LaptopInventoryKey=0 (mutate.py) red.
- Open: one Esc about 2 s after the laptop came up did not close it in 2 of 3 runs (it stayed on its first page). The
  test may press Esc up to 4 times and prints the count. Not checked whether the stock game does the same.
