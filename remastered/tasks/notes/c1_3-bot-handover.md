# C1_3 bot (QUEUE Q19) - handover, 2026-12-23

Branch **play-c13** (worktree `J:\GameDev\C47-wt\play-c13`), tools/re + notes only; not pushed, not merged.
Goal: a bot plays C1_3 start to finish with real input only (kill the Red Dragon, take his suit and amulet, hide
the body, get frisked into the restaurant, strangle the chief, drop the amulet, leave), recorded for the owner.
Full run log, every try with what it showed: `tasks/notes/playthrough-c1_3.md`.

## How to run

```
cd tools/re
C47_SLOTS=2 C47_LOW_PRIO=1 python trace_c1_3.py start red hide suit amulet --name mytry
```

- `trace_c1_3.py STEP ...` plays those steps of `walks/C1_3.ini` and logs 47 + every guard within 40 m each game
  second, plus the step checks. Logs: `tools/test-results/playthrough/C1_3_<stamp>_<name>.log`.
- `C47_HIDE_SHOTS=<folder>` saves pictures at a snag and at the release. Do NOT use `C47_WALK_SHOTS` for timing
  work: it also shoots the loadout screen, and that hitch moves the whole run (the kill comes at another moment).
- Without it, runs are deterministic up to the kill (shot at 1691 cm, t126, body at 398, 4704).
- `play_c1_3.py` is the full recorded run (video); use it once all steps pass.

## Where it stands (updated 12-23 21:50, after strip11)

strip11 got through kill -> amulet -> suit -> hide -> back round the fence -> front door; it stopped at the chief
because the front-door search left 47 without the piano wire (and the amulet). Every step before that passed.

- **Kill**: reliable (one silenced head shot, t126; body down at t139). Deterministic up to here; after the kill
  small differences creep in (grab at 386 or 402).
- **Amulet**: it is NOT left on the street - it travels with the body during the drag (the game's action list
  offers "Pick up Red Dragon Amulet" mid-drag). `hide ... item AmuletRedDragon`: drag the first two route points,
  use key (got it at t148-150 in strip9/10/11; right after the grab, t145, it does nothing), which ends the drag;
  grab again at once (from > 55 cm walk closer first, 3 s cap - a grab from 75 cm holds him low and flat, from
  37-44 cm lifted).
- **Hide + suit**: `hide ... strip`: the body is dragged with the clothes on (a lifted body crosses the opening's
  10 cm kerb; a flat one parks at it). When 4 of his 16 ragdoll parts are over the opening, the use key while still
  holding him takes the suit (T does nothing there) - and the stripped body falls in by itself
  (RedDragonMemberHidden). strip4/5/7/8/11 fell in; strip6 hung on the rim -> fallback grab again and pull a metre
  east; then the gun nudge as a last resort (slow, a drawn gun turns the street guards).
- **Guards are the clock**: StreetGuard1/2 turn on 47 at ~t184-185 if they see a drag, a drawn gun or the body.
  In the Red Dragon suit with nothing out they pass him at 2 m and stay on Patrol (strip5).
- **Back out**: the hide ends on the lid side of the hole; the amulet step walks back west of the opening and round
  the east end of Fence01_02 (tight 35 cm go points; tolerance 90 stopped north of the fence line).
- **Enter**: OPEN. Running the 57 m to the door, FrontDoorGuard2 searched 47 (StripSearch, the script sends
  MSG_REMOVEWEAPONSFROMINVENTORY) and afterwards inventory had no PianoWire and no AmuletRedDragon (try36 kept the
  amulet). The `frisk FrontDoorGuard` op waits for the other door guard and reports "did not come".
- chief / amulet_drop / exit: not reached in a clean run yet.

## Next steps

1. Log the inventory just before and after the front-door search (trace_c1_3.py, `start red hide suit amulet enter`).
   Find what took the wire and the amulet; check the game guides for getting the wire past the search (hide it
   outside and come back for it, or walk in instead of running so FrontDoorGuard - not 2 - does the search).
2. `frisk` op: accept either door guard (FrontDoorGuard or FrontDoorGuard2) and read the search from the states
   GoStripHim -> StripSearch -> GuardTheFront.
3. Then chief (strangle from behind, wire out at the last moment), amulet_drop, exit; then `play_c1_3.py` for the
   video (local link to the owner, never uploaded).
