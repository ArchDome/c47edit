# Noise by stance + heard sounds → suspicion (feature `noise_stance`, default off) - compile-checked 2026-12-02, NOT run

Research: tasks/notes/re-gameplay-upgrades.md (branch re-objectives), ranks 1, 3 and 4.

## What it does (`plugins/c47menu/src/noise.rs`)

**Engine.**
- Each NPC gets the frame's sound records in `0xfdfd8e0` (NPC vtable slot 0x8b4).
- The record: +0x0c type, +0x10 distance (double, cm), +0x18 owner ref (resolved into edi).
- A switch at `0xfdfd93f` applies a hearing limit per type, then the script event `Msg_Sound` goes out
  (deliver `0xfdfd9f9`, skip `0xfdfda62`).
- Stock limits:
  - footstep 10 m, door 10 m (one shared 1000.0 constant)
  - bullet impact 15 m
  - strangle / silent shot 7 m
  - shot / pain / die / gun empty: no limit

**Hook.**
- A stub replaces the switch. The 13 bytes at `0xfdfd93f` and the following `jmp [eax*4+0xfdfda88]` are checked
  first; any mismatch leaves the feature off.
- The stub calls `ns_decide(watcher, record, emitter)`: 0 = drop, 1 = deliver, 2 = run the stock switch (copied
  into the stub).

**Rules.**
- **47's footsteps (type 4):** limit by stance.
  - standing: none
  - crouch-walk (crouch.rs active): `FootCrouch` 100
  - sneak (state 0x40000): `FootSneak` 150
  - walk: `FootWalk` 600
  - run (0x10000): `FootRun` 1500 (cm)
  - Other characters' footsteps: stock.
- **Strangling (8) / silenced shots (9), anyone:** limit per difficulty, `Strangle` / `SilentShot` =
  easy,normal,pro, default 500,700,900. Difficulty: `SUS_DIFF` (suspicion.rs; respawn.rs keeps it in sync with the
  profile; `[Menu] Difficulty` when suspicion is off).
- **Suspicion from heard sounds** (needs `Suspicion=1`):
  - Every sound of 47's that a watcher really gets adds `Heard<type>` / 1000 of a full meter to that watcher's
    suspicion, at 100 % close up, falling to 30 % at the edge of the radius. This is suspicion.rs `sus_heard`.
  - Footsteps add at most once per `FootstepGapMs` per watcher.
  - A full meter makes the next sight of 47 go straight to the stock reaction, as when the guard saw him do
    something suspicious.
  - Defaults: footstep 80, shot 1000 (full), impact 300, strangle 600, silent shot 500, door 0.
- **Test exports:**
  - `c47menu_noise[12]` (calls, footsteps delivered / dropped, rises, last limit / distance, installed, stance,
    strangle-silent delivered / dropped, last type)
  - `c47menu_noise_rule(type, cm, from_hero, stance, diff)`: the rule alone

**Files:**
- noise.rs (new)
- suspicion.rs: `Watch.last_heard` + `sus_heard`
- lib.rs: module + `ns_init` after the suspicion install
- tools/build_mod.py: [Noise] section, every number commented; the plugin builds when `noise_stance` is on
- mod/features.ini: `noise_stance = no`

## Why the live test never hit the hook (static RE 2026-12-03)

**Cause: the headless test ran without Sound.dll.** headless.py drops the `SoundDll` ini line unless `sound=True`.
test_lure already says it: without Sound.dll the AI hears nothing. The hook site was right all along.

**The real delivery path:**
1. **Sound.dll** (base 0x0ff30000): a dispatcher object, vtable `0x0ff50a2c`. Slot 0x20 = `0x0ff344f0` runs every
   frame.
   - For each listener in its list `[this+4]` and each sound event in `[this+8]`, it skips the listener's own events
     (`event+8`).
   - It computes the distance from `event+0x34` (position) to the listener, stored at `event+0x44` (float).
   - It keeps the event if the distance is under 100 m (`event+4 == 1`, double `0x0ff50a58`) or 30 m (anything else,
     double `0x0ff509c8`). This is a radius clamp: noise radii above 30 m do nothing.
   - If the list is not empty, it sends the listener the message **"Msg_Actor_EventNotify"** (id registered at
     `0x0ff3452a`, sent at `0x0ff347e3`).
2. **HitmanDlc:** the track-link object's message handler (`0xfdf34d0`, ZTrackLnkObj) registers the same name at
   `0xfdf2644`, keeping the id at `[obj+0x855]`. On that message it calls **`0xfdfd8e0` directly** (`0xfdf3ac8`).
   - Earlier notes said "NPC vtable 0xfeca998 slot 0x8b4". That was wrong: no vtable holds `0xfdfd8e0`. The slot-0x8b4
     calls at `0xfdf3960` / `0xfde7353` are another path.
   - Early outs before the hook at `0xfdfd93f`: `[obj+0xa43] == 0` (no script brain), no list, no record, or the
     record's owner is the watcher itself.
3. **The emitter:** footstep events are Sound.dll sound events, which exist only while Sound.dll plays them. With
   sound off there are none, so no records reach anyone.

**Fixes:**
- `test_noise_stance.py` now runs with `sound=True`.
- **Unverified:** Sound.dll also brings the ASI loader, which loads the install's own `scripts\c47menu.asi` after the
  test's copy. Its hooks check the original bytes and should stay off. If the run misbehaves, point `C47_GAME` at an
  install without that plugin.
- noise.rs: no code change needed; its header comment is corrected.
- Same rule for the in-game tests still to write: door_notice and any other "guards hear X" test need `sound=True`.

**Breakpoint recipe (sound ON, a TEST copy, C1_2, 47 within 10 m of a guard):**
1. Break on Sound.dll `0x0ff346d9`: an event within range was added for a listener. `esi` = the event: `+4` kind,
   `+8` emitter, `+0x34` position, `+0x44` distance.
2. Break on Sound.dll `0x0ff347e3`: the notify message is sent.
3. Break on HitmanDlc `0xfdfd8e0`. With noise_stance on, also the jump at `0xfdfd93f` and `c47menu_noise[0]` (stub
   calls).
4. Fire a gun first: it always makes an event. Then walk, run, sneak and crouch. A stance where nothing reaches
   `0x0ff346d9` with 47 as the emitter = 47 makes no footstep events in that stance.
5. For the emitter (rank 9, the thrown lure): put a write breakpoint on the dispatcher's event list `[this+8]` to reach
   the code that adds sound events.
   - Rebase if a DLL is relocated: Sound.dll's preferred base is 0x0ff30000, HitmanDlc's 0x0fcc0000.

**Record layout, confirmed from the stock switch and the Msg_Sound copy at `0xfdfd9f9`:**
- `+0 / +4 / +8` = ev.fx / fy / fz
- `+0xc` = type
- `+0x10` = distance in cm (double; scaled to metres for the script's ev.fDistance)
- `+0x18` = owner ref
- `+0x1c / +0x20` = two more fields copied into the event
- Stock already drops 47's footsteps while he stands still (`0xfdfd982`: hero `+0x3034 & 0x100`).

**Sound.dll objects:**
- `0x0ff50a24` is the vtable of a small 12-byte listener entry (`+4` = 1, `+8` = the listener), built at
  `0x0ff342e2`. It is not the dispatcher's class.
- The dispatcher calls its own `[vtable+0x24]` with five arguments. In the base class that slot only resets the list,
  so the live dispatcher is a subclass, probably defined in HitmanDlc. It likely turns events into the records above.
  Not decoded further.

## Rank 9 (thrown-item lure): first question, answered by a test (static work 2026-12-03)
- **Question:** does a dropped item already make a sound record?
  - If yes, rank 9 is a Guard.sdl case like `rr_door_notice.py`: react to that type near an idle guard. Script-only,
    no emitter work.
  - If no, it needs the emitter (step 5 above).
- **New export** `c47menu_noise_types[20]` (noise.rs; counts only while `[Noise] Enabled=1`):
  - `[t]` = records of type t seen by the stub
  - `[10 + t]` = the ones from 47
- **New test** `tools/tests/test_drop_sound.py`, sound on, C1_2:
  - Take a gun from "giveall" and fire it 3 m from someone. Baseline: a shot from 47 reaches a guard. This is the
    pass/fail.
  - Then drop the gun next to someone, and print every record type that rises.
  - It also answers "does the hook work at all with sound on", independent of footsteps.

## VERIFY IN GAME: does 47 emit footstep records while sneaking? (breakpoint recipe)

The emitter side is not decoded. If 47 sends no type-4 records while sneaking or crouching, the Sneak / Crouch radii
never matter, which is harmless. If he sends none while walking, guards will only hear him run.

1. Start a TEST copy with a debugger (x32dbg, or `tools/re/headless.py` with a breakpoint helper) in C1_2, 47 near a
   guard.
2. Break on `0xfdfd953` (the stock footstep case, HitmanDlc preferred base 0x0fcc0000; rebase if relocated). With
   the feature ON, break inside the stub instead. Easier: watch `c47menu_noise[1]` + `[2]` (47's footsteps seen)
   while doing each stance in turn: standing, walk, run, sneak (Space), crouch-walk (hold Ctrl).
3. A stance whose counters do not move = no footstep records from 47 in that stance.
4. To find the emitter: at the breakpoint, `[esi+0x18]` is the owner ref and the caller of `0xfdfd8e0` is
   `0xfdf3ac8` (the Msg_Actor_EventNotify handler; see above). The record list is passed as the second argument; set a write breakpoint on a new record's +0x0c
   (type) to reach the code that creates footstep records (animation footstep keys or the movement code).
5. Write the answer here and adjust the defaults: if sneaking emits nothing, keep FootSneak small anyway (no harm).

Also verify: radii larger than the emitter's own broadcast range have no effect (records farther than that are
never in the list). If running at 12 m is never heard with `FootRun=1500`, the emitter clips at 10 m. Then raising
the run radius needs the emitter side too.

## Tests to run (game slots; RUN_ALONE)
- **Ran 2026-12-02 (branch nonlethal on main): the hook and all 12 rule cases PASS. The live part FAILS: the stub was
  called 0 times.**
  - Test fixes so far:
    - the key names: 'w' / 'lshift' / 'space' became `forward` / `run` / `sneak`
    - 47 is moved 3 m from the nearest character before each stance (C1_2's start is 25 m from anyone)
  - Even so, with 47 running, walking and sneaking 3 m from characters, 0xfdfd8e0's switch never ran.
  - **Cause found 2026-12-03** (section above): the test ran without Sound.dll, which makes every sound event. It now
    runs with `sound=True`. Rerun it before judging the feature. Keep it off until then.
- **Run first: `python tools/tests/run_all.py drop_sound`** (new, sound on). The shot baseline proves the hook is
  reached with Sound.dll. The drop line answers rank 9. Then run noise_stance (now sound on).
- **`python tools/tests/run_all.py noise_stance`** (new, `tools/tests/test_noise_stance.py`). It checks:
  - the hook is installed
  - 12 rule cases through `c47menu_noise_rule`: run / walk / sneak / crouch / standing radii, NPC footsteps stock,
    silent shot by difficulty, strangle, door stock
  - live in C1_2: the stub is called while 47 runs, walks and sneaks (counters printed: footsteps delivered /
    dropped, suspicion rises)
  - `--stock` must FAIL
- **To write when slots are free** (needs a staged guard, like test_suspicion's private C1_4 copy, 47 placed behind a
  guard at 8 m):
  - `test_noise_heard`: running behind him → his suspicion rises (`c47menu_sus` [4] top s > 0) and he turns; sneaking
    → no rise. Then a silenced shot at 6 m on Easy vs Professional.
- **Regression for touched files:**
  - `suspicion` (suspicion.rs: new field + fn)
  - `rating_screen`, `laptop_page` (lib.rs init order)
  - `crouch` (CROUCH_ON read only)
- **Build check:** `python tools/build_mod.py` writes `[Noise] Enabled=0` + all keys into c47menu.ini.
