# Soak test: messy playthrough (2026-12-09)

`tools/tests/test_playthrough_messy.py` plays C1_2, C1_4 and C5_1, each in a fresh muted headless game. Each level runs
a seeded-random mix of 24 steps:
- kills by gun, fibre wire and knife; getting spotted; taking damage;
- dying and respawning through the respawn prompt;
- F5 (also mid-combat); F9 and chains of 2-3 F9s in a row; Exit to main menu, re-enter the level, then F9;
- sedating, dragging bodies, taking a disguise, picking up and dropping a gun, throwing (G), holster and swap;
- walking straight, diagonally, running and crouched.

After every load it checks:
- 47's spot, health, outfit, inventory, held item and spare ammo;
- the dead stay dead, stay still, are ragdolls, can be dragged and don't sink;
- sleepers still sleep; the living are near their saved spots;
- the count of world guns, and the load time.

It ends a level on a crash, a stuck load or the level vanishing.

```
cd tools
python tests/test_playthrough_messy.py --seed 1                     # all three levels, 24 steps each (~25-70 min)
python tests/test_playthrough_messy.py --seed 1 --levels C1_2 --steps 3
python tests/test_playthrough_messy.py --seed 4 --only "F9,F9 chain,die"   # only these actions
```
- **Options:** `--strict-hp` fails any lower health after a load (normally excused under fire). `--light` uses memory reads only. `--f12` turns on the plugin's F12 snapshots (PlaytestDebug=1); that makes the game about 3x slower in lockstep and empties the test's inventory reads, so it is off by default.
- **Output:** `tools/test-results/soak/seed<N>/`: `timeline.txt` / `.json` (every step), `summary.txt`, and one `failNN.json` + `.png` per failed check.
- **Rules it keeps:** muted, off-screen, only posted window messages, never the real mouse or desktop. It runs in the worktree's own `build/Hitman Codename 47 TEST` and restores C5_1.zip (the rr_sleep patch) afterwards.
- WalkDirections=1 (what 020 ships) was on in every run (logged at each level start). Diagonal, running and crouched walks, drags and F5/F9 all ran with it on, with no walk-specific failure.

## Runs on main 4408538 (saves-solid milestone 2) merged into soak-playthrough

| seed | time | loads done | load time median / max | failed checks | ended early |
|---|---|---|---|---|---|
| 1 | 67 min | 20 of 24 | 146 s / 148 s | 74 | C5_1: 3 loads never finished |
| 2 | 23 min | 12 of 12 | 32 s / 147 s | 16 | C1_2: crash on F9; C5_1: crash during throw |
| 3 | 27 min | 12 of 12 | 127 s / 147 s | 24 | C1_2: 47 vanished; C5_1: crash during throw |

Normal load times: F9 30-35 s (42 s in C5_1, with a 12 s briefing); respawn 11-14 s. Every slower load is bug A below.
Many failed checks are the same problem repeated: once bug A or C starts in a level, every later load fails the same checks.

## Real game bugs (for the saves session: checkpoint.rs / saves.rs; not fixed here)

**A. A slow load ends at a fresh mission start.** Seen in all 3 seeds, the most important finding.
- **How it looks:** a load takes 145-147 s (F9) or 125-127 s (respawn) instead of 31 s / 12 s. The plugin reports the load done (sv_err 128), but the save is only partly applied:
  - inventory = the mission's start loadout; every giveall item is gone;
  - spare ammo = the start values (91 / 128) instead of 999;
  - usually 47 is at the mission start spot with full health;
  - dead guards are alive again.
  - The same fixed duration every time suggests a 120 s fallback in the load wait.
- **Sticky:** once it happens in a level, every later F9 and respawn in that level does the same.
- **What came before the first one** (it varies):
  - seed 1, C1_2: the 2nd F9 of a 3-F9 chain (the 1st took 32 s and was correct);
  - seed 2, C1_4: F9 right after Exit to main menu + re-entering;
  - seed 3, C1_4: the 5th respawn in a row ([Saves] RespawnsNormal=5, so maybe the respawn limit, and then F9 stays broken).
- **Repro:** `python tests/test_playthrough_messy.py --seed 1 --levels C1_2 --steps 3` (in tools/), about 9 min. It reproduced at 06:56: F9 #1 took 34 s, then 33 s and 31 s, F9 #4 took 145 s (inventory 20 -> the 5 start items, spare ammo back to 128 / 91), and the next F9 took 145 s again. So the 3rd or 4th load in a session is enough; an earlier run's F9 after that hung on Options (bug B).
- Before the merge (saves-solid 9b57763), the same pattern showed in 3 of 3 runs.

**B. Hang: the Options screen opens during a load (sv_err 9).**
- **Where:** seed 1, C1_2, F9 3/3, right after the bug-A load.
- **What happens:** the fresh level's briefing laptop closes after about 1.7 s, then `execute push scene optionsscreen` runs and the load gives up with sv_err 9 (60 defers of WM_SV 2 while hero_ids_ok is false). Esc on Options got the game back, at the start spot.
- **Not the test:** the test pressed nothing during that load, and the old harness bug (below) is fixed. Suspect: checkpoint.rs ck_tick's own Esc / AutoBriefing presses landing after the laptop closed.
- C5_1 seed 1 had 3 more loads that never finished (after Exit + re-enter); no scene change was logged.

**C. After a load, 47 is dead about 10 km under the map** (position y = -999883, health 0).
- **Where:** seed 3, C1_4, after a respawn whose save had 47 at 150 health. Every following respawn came back the same way (4 times), until bug A took over.
- An earlier run (before the merge) showed it with a save at 40 health. That case could have been the test's old keep-alive, which wrote health back onto a dying 47 (fixed: the floor is now 100, topped up to 150). The seed 3 case had full health, so it is not that.

**D. Crash in system.dll during F9 after Exit + re-enter.**
- seed 2, C1_2: `c0000005 at system.dll+0x27d32`; stack system.dll+0x27b63, +0x12ad8, hitmandlc.dlc+0x22372f, hitman.exe+0x398b70, locale.dll+0x1e85. Seen once.

**E. 47 vanished from the object table in the middle of a level** (no hero anywhere, no scene change logged).
- seed 3, C1_2, step 7, during an engine-path kill about 12 s after damage steps; an earlier run hit it at C1_2 step 7 too. The test now ends the level and records it.
- Could be the test's engine kill path (ragdoll_kill on a guard) unloading something, so it is not proven to be real play.

**Minor:**
- Empty ammo pools (0 rounds) disappear from the inventory list after a load (ck_ammo only rebuilds a pool if its reserve is above 0). No rounds are lost.
- World gun counts change by 1-2 after a load (C1_4 KalashnikovAK47 26 -> 27 -> 26; C5_1 HKMP5 13 -> 15; C1_2 Uzi 4 -> 2).
- One body after a load moved only 15 cm when dragged (the check wants more); other drags after loads moved 69-152 cm and rested on the floor.

## Not shipped: crash with throw forced on

**F. Crash `c0000005`: a call to address 0 (or 1) from hitmandlc.dlc+0xdb0ce** (stack +0x1ed02b, +0xe48ba, +0xe535f, sometimes +0x1bec34 on top).
- It happened 4 times: in C5_1 (seeds 2 and 3, during or right after the throw action, `c47menu_throw_hold`) and once in C1_4 (before the merge).
- The test forces [Throw] Enabled=1; the install's ini has Throw Enabled=0. So it only matters if throw ships on. It is for the throw lane, not saves.

## Test and harness problems (fixed on soak-playthrough)

- **inject.Remote's 64 KB scratch block wrapped** (`tools/re/inject.py`, commit 5ff5d6b).
  - The wrap went back to mem+0x1000 and overwrote headless's own live data there: the lockstep [fn, arg] slot, stubs, key table, import hooks.
  - Any test that allocated over about 60 KB then crashed at 0x001d1xxx (5 crashes in the first soak runs) or hit "read failed at 1d10a0".
  - Now it takes a new block instead. Proof: `tools/scratch/arena_wrap_probe.py` (`--old`: the game dies; new: alive). It should go to main: other long tests may have flaked from it.
- **PlaytestDebug=1 in the test's plugin ini:** the game ran about 3x slower in lockstep and the inventory reads came back empty. Now opt-in (`--f12`).
- **Keep-alive floor 40:** one burst could kill 47 between two checks, then the test wrote health back. Now the floor is 100 (top-up to 150).
- **Pickup could choose a gun a guard holds:** now only loose guns (holder 0).
- **Earlier fixes:**
  - the test's own Esc fallback could open Options;
  - inventory reads crashed on wrappers with no model;
  - reading the alert level set it;
  - ammo pools showed as lost items;
  - F9 was pressed while 47 was dead;
  - "Hero" objects were picked as victims;
  - heavy reads came too early after a load;
  - an uncached character scan took about 30 s.

## What the test can't do yet

- Gun and wire attempts never kill (the posted aim and fire misses). It falls back to the engine death path (BecomeRagDoll + SleepForEver) and logs which was used. Knife attacks do land.
- Disguise via T never took clothes (0 of all tries): the aim at the body isn't close enough.
- The syringe strike never sedated in C5_1 (0 of all tries). The sleeper checks therefore ran with no sleepers.
- So the "dead stay dead / ragdoll / no sinking" checks ran on engine-path bodies. "Draggable after a load" ran 2 times, both on C1_2 bodies.

## 2026-12-15: making it finish under run_all

- The 12-14 TIMEOUT was length, not a hang. The saved output shows steady progress (F9 loads 5-13 s). C5_1 was at step 14 when the 900 s limit hit. All 3 levels take about 16 min in one job.
- run_all now reads `RUN_ALL_SPLIT` in a test file and runs one job per level. Each level has a 480 s step budget, and the last F5/F9 still runs. `--level-secs N` changes the budget. `--long` runs every step. The timeline is written as the run goes.
- Test-side fixes:
  - A game that died counts as a crash row.
  - Kill victims are plain guards only. A mission target's engine kill restarted C1_4.
- run_all seed 47 on main 9cf3ede: 2722 s, 0 of 3 passed. No timeout. Times below include run_all's one re-run.

| Level | Time | Result | Failure in the reported run |
|---|---|---|---|
| C1_2 | 1061 s | FAIL | The game process died during an engine kill at step 19. The victim was RedDragonMember#NE1, 40 m away. No stack was captured. The first run had a 122 s F9 with `push scene optionsscreen` during the load. It ended at a fresh start: start inventory, 128 ammo. |
| C1_4 | 955 s | FAIL | Step 5 F9: the inventory and ammo were reset to the start loadout. At step 13, during a kill, the level was gone and `push scene c1_4` ran again. Max load 122 s. |
| C5_1 | 705 s | FAIL | 31 checks. Respawns load 47 dead at y = -999883 (health 0, saved 150), 6 times from step 12 on. Step 16 lost the inventory. An earlier run had a respawn that was NOT DONE in 241 s (sv_err 7, sv_state 0x10008, sv_dbg 0x250204, ck_why 0x132f0202). |

- All of these are plugin or game behaviour. They are not fixed here.
