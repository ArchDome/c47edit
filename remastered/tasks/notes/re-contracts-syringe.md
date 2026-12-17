# re-contracts: Hitman: Contracts' syringe, unconscious bodies and the rating - and what C47 should do (2026-12-04)

Branch `re-contracts`. Builds on `re-nonlethal.md`, `re-asleep.md`, `re-weapons-syringe-coin.md` (C47's syringe sleep,
already built: `[Syringe] TargetPolicy=2`, `tools/rr_sleep.py`, `plugins/c47menu/src/sedative.rs`). Contracts code read
with ReVa (program `/HitmanContracts.exe` in `J:\Tools\reva\work\C47`, base 0x400000, not relocated; functions named
by me: `sdl_SetBodyUnconscious` 0x599dc0, `sdl_IsBodyUnconscious` 0x599e20, `sdl_IsBodyReported` 0x599d40). Data from
the copy `J:\GameDev\HC-test`. **V** = read in code / data, **G** = seen in a game run, **I** = inferred / not proven.

## Short answer

- **Contracts' syringe is one engine action; the engine never decides "sedated".** The strike (action type 0x1000000c,
  class vtable 0x7244c8) plays 47's `Kill_Syringe` and the victim's own `Kill_Syringe`, and touches no life state. An
  unconscious NPC is a **dead body with one extra flag**: actor byte +0x75e bit 0x08, set only by the script native
  `SetBodyUnconscious` (0x599dc0). Exactly one engine site reads the bit, and it is level code (V). So the
  scripts (compiled, inside the levels) decide whether a victim dies or sleeps, as in Hitman 2.
- **No wake-up exists in the engine (V):** no timer or engine code clears bit 0x08 (one setter, the script native);
  `MakeActorSleep` / "Sleeping" are scripted sleeping-guard AI, not a recovery.
- **Body discovery is the same for both (V):** `IsBodyReported` (0x599d40) is a test-and-set of +0x75e bit 0x04 for
  any body. Unconscious only changes the message text ("Guards found an unconscious person", locale `UnconsciousBody`).
- **The rating counts "harmed" apart from "killed", and upgrades harmed to killed (V, the key find for C47):**
  LevelControl's harm handler 0x5112d0 and kill handler 0x511180 keep 4 counters and one violence score:
  - enemy harmed +1.0, enemy killed +2.0, innocent harmed +3.0, innocent killed +3.0
  - killing someone already counted as harmed removes him from "harmed" and counts him as killed
  - details in section 3
- **In-game proof: done (G, section 4e).** The strike was started live in C01-1 on the mad surgeon and on a second
  madman, with the CC syringe and with the level's own "Syringe". 47 stabs (`Kill_Syringe`), the victim doubles over,
  the dose is used up, and then the victim **gets up and walks on**:
  - flags unchanged (+0x75e stays 0x60: no 0x08) for 150 s
  - every rating counter stays 0
  - Nothing in the engine or the C01-1 level code makes him unconscious.
  (Earlier rounds: starting the strike by remote call crashed the game 3 times; section 4 says why.)
- **C47 already matches Contracts on state; the rating needs the weights (section 5).** C47's sleeper is a held Dead
  state with a flag, never woken, and a shot finishes him, all built and tested (re-weapons-syringe-coin.md). What's
  missing is Contracts' rating rule: a sedated non-target counts as *harmed* (half an enemy kill; an innocent costs
  the same as killing him), and the finishing shot upgrades him to a kill.

## 1. The strike, end to end (V)

| step | Contracts | address |
|---|---|---|
| clip handles | 47's set-up (hero vtable 0x723d80, slot 0x270) looks up by name: `Kill_Syringe` -> hero+0x10f6, then `UB_Tighten_Syringe`; `UB_Hold_Syringe` also there | 0x536a60, 0x537174 |
| start | the hero's action-menu handler (hero slot 0x358), case 7 = use an item on someone, calls 0x52f0b0: checks the target accepts the item (vfunc 0x240, else the "ContainerItemNotFit" info text), allocates an action from pool 0x1d (0x521f10), constructs it (0x53c160: type 0x1000000c, hero, item, target) and starts it (hero vfunc 0x304) | 0x5262c0, 0x52f0b0 |
| victim | 47's current close target hero+0x1314; 47 re-picks it every frame as the character in a box in front of him ((0,0,-70)..(30,60,70), 0x45fa50) | 0x527530, 0x5302b0 |
| behind? | strike allowed only if \|victim's angle to 47\| >= 110 deg (victim vfunc 0xe8) | 0x53caf0 |
| level veto | LevelControl hook hero+0xbee vfunc 0x94(item, victim) may refuse (base returns 1) | 0x53c730, 0x4f8030 |
| alive | the victim must have +0x75e bit 0x40 | 0x53c77e |
| play | victim placed 67.8 cm in front of 47 with a collision check (0x53c960, else abort 0x53c860); 47 plays Kill_Syringe at full length, then a callback (hero vfunc 0x31c) ends the action; the victim plays its own clip of that name (victim vfunc 0x2cc name -> handle, 0x2b0 play) | 0x53c730, 0x46b100 |
| result | the action writes no life state: no death routine, no unconscious bit. The victim's script reacts | - |

`Kill_Syringe` is 281 frames (11 s) on both 47 and the victim (re-nonlethal.md), so the takedown is long.

## 2. Actor state flags (V, values seen in game G)

- **+0x75d bit 0x20 = "clothes can be taken"** (corrected 2026-12-04: not "dead"; the actor update 0x518d20 clears
  it and calls TakeClothes 0x51a050). Alive / dead is actor vfunc 0x498. The bit is set by the death routine 0x519cd0,
  which also:
  - removes the actor as a seer (`Msg_SeerDel`) and adds his body as an object (`Msg_ObjectAdd`)
  - drops his inventory (`InventoryOwnerDied`) and clears +0x75e bit 0x04
  - is called from actor vtable 0x723228 slot 0x570 (0x519e80) and from a script native (0x59bf70)
- **+0x75e** (one byte):

| bit | meaning | set / read by |
|---|---|---|
| 0x01 | frozen | `FreezeActor` native (0x59cd63) |
| 0x04 | body reported | `IsBodyReported`, test-and-set |
| 0x08 | unconscious | `SetBodyUnconscious` sets it (then actor vfunc 0x54c); `IsBodyUnconscious` reads it; the only engine read is C01-1 level code 0x509cb6 (V) |
| 0x20 | (I) cleared by the death routine | 0x519cd0, 0x59bf91 |
| 0x40 | alive, can be attacked | tested by the syringe strike |

In game (G, C02-1): the actors read 0x60 / 0x62 / 0x70 / 0x72 at +0x75e, and 0xc4 (or 0xde) at +0x75d.
- Scripts: no level contains the strings `SetBodyUnconscious` / `IsBodyUnconscious` (they hold compiled scripts that
  call natives by index), so which levels sedate can't be grepped (V).
- Data: every level carries the hero + Reg_Male + Female_Reg `Kill_Syringe` clips and the `CC_Syringe_01` item
  ("Steel Cartridge Syringe": "Will physically debilitate a target regardless of pain tolerance").
- Chloroform clips (`UB_Hold_Chloroform`, `UB_Tighten_Chloroform`) and the locale text "Chloroform doses" are in
  the data, but no chloroform item is in any level (cut).

## 3. The rating (V)

LevelControl (base vtable 0x722e48; message handler 0x510150) registers `CharacterHarmed` (id at +0x8cb) and
`ScriptCharacterKilled`. On `CharacterHarmed(victim)`: category = vfunc 0xec(victim), and the category goes to the
harm / kill handlers:

| event | category 1 (innocent) | category 2 (enemy) | violence score +0xb13 (0x511630) |
|---|---|---|---|
| harmed (0x5112d0), once per victim (list at +0xb33) | +0xb23 innocents harmed | +0xb1b enemies harmed | +3.0 / +1.0 |
| killed (0x511180) | +0xb27 innocents killed (1 or 3); if he was harmed: harmed -1 and off the list | +0xb1f enemies killed; same harmed -> killed move | +3.0 / +2.0 |

(The killed handler then sends `ScriptCharacterKilled` and updates the map.) So Contracts treats knocking out an enemy
as half a kill, knocking out an innocent as bad as killing him, and never counts one person twice.

## 4. Running Contracts headless (G) - what works, what doesn't yet

- `tools/re/hc_repl.py serve --scene C02-1/C02-1_MAIN.gms` starts `J:\GameDev\HC-test\HitmanContracts.exe`:
  - on the hidden desktop "HCTests", inside a kill-on-close job object
  - ini: `DefaultScene=<scene>`, `Window`, `Resolution 800x600`, `DrawDll RenderOpenGL.dll` (the OpenGL renderer is
    built into the exe)
  - then `hc_repl.py run "<code>"` runs code in the server
  - adapted from the h2-ragdoll lane's h2_repl.py; no input is ever sent
- `tools/re/hclib.py` (HC):
  - `shot()`: glReadPixels hooked in at the exe's own SwapBuffers import slot 0x70d028
  - `hero()` (vtable 0x723d80), `actors()` (vtable 0x723228, 0x870 bytes, ~104 in C02-1), `wmat()` ([a+8]+0x50: 3x3 + pos)
  - `ref()` / `obj()`: 0x429990 / 0x4299b0, ecx = [[0x79457c]+0xa5], arg pushed
  - `flags()`
- Works (G): C01-1 and C02-1 load in ~70 s. Screenshots are local and git-ignored, `tasks/notes/re-contracts-shots/`:
  - `boot_2.png` / `c011_a.png`: C01-1's white delirium start, useless for tests
  - `c021_1.png`: C02-1, 47 in the hold
  - writing 47's world position sticks; an NPC's does not (his logic position wins)
- Didn't work: starting the syringe action by remote call.
  - The hero's per-frame box query never picked a guard I placed by position.
  - Building the action by hand and starting it (pool 0x1d -> ctor 0x53c160 -> hero vfunc 0x304), from the injected
    thread with the game threads suspended, crashed the game 3 times: once with a wrong-convention ref call (my bug,
    fixed: `ref()`), then twice inside the start.
- Next step (not started): drive the real input. DirectInput8 keyboard plus GetAsyncKeyState (imports 0x70d00c /
  0x70d33c) means a GetDeviceState hook in the game process, like C47's harness does it. Then the planned test:
  - walk 47 behind a guard and use the syringe from the action menu
  - screenshots at 0 / 30 / 90 s; flags +0x75d / +0x75e; LevelControl counters +0xb1b..+0xb27
- Each run's process was started by the server and ended with its job (no kills by image name).

### 4b. Second window (2026-12-04): scripted input, the syringe in 47's hands, the strike still not triggered (G)

Done, in game (C01-2, J:\GameDev\HC-test2; screenshots local, git-ignored):
- **Scripted input works** (`tools/re/hcinput.py`; re-contracts-disguise.md section 7): every device read in the test
  process is a stub; 47 walks, runs and uses E. Mouse buttons come only as messages to the game's own window and
  need `UseMouse 1` in the ini (`HC_INI_EXTRA`). With it, a posted WM_LBUTTONDOWN makes the FireWeapon action active
  (record +0x42 = 0x70b0); DirectInput mouse buttons don't reach the action layer.
- **The syringe:** sending 47 the `GiveAll` message gives him every item:
  - message id from 0x425ef0("GiveAll"), ecx = [[0x79457c]+0xa5], `ret 8`
  - then hero vfunc 0xc4(id, 0), `ret 8`
  - key 1 (CloseCombat) cycles Meat hook -> Fiber wire -> **Syringe (1 dose)** (`inv5_sheet.png`)
  - hero vfunc 0x428 returns the held item: `CC_Syringe_01`
- **Victim set-up:**
  - every other NPC frozen (actor +0x75e bit 0x01: the actor update 0x518d20 returns at once, so nobody shoots 47)
  - 47 put 55 cm behind the victim. Measured in game: an NPC's forward is +row0 and 47's is -row0, so 47 gets the
    victim's rows 0 and 2 negated.
  - this sets 47's close target hero+0x1314 to the victim (checked)
- LevelControl found by its message ids (+0x8cb CharacterHarmed / +0x8cd MissionFailed; C01-2's vtable 0x721380).
  The harmed / killed counters and the violence score read 0 before any strike.

Not achieved: **the strike itself.**
- E (DoAction), left click (window message) and E-held showed no syringe entry in the action menu. Writing
  FireWeapon's key-table entry directly did nothing either. No animation, no victim state change, counters stayed 0.
- Calling the "use an item on someone" step 0x52f0b0 crashed the game, from the injected thread AND from the game's
  own thread:
  - `IN.game_call`, a call slot in the mouse stub; checked working with a harmless getter
  - tried as (victim, item, 1, 0) and (item, victim, 1, 0)
  - So its first argument is neither: in the action-menu handler (case 7) it's the menu entry's [1], an object
    whose vfunc 0x240 accepts the item ("ContainerItemNotFit" otherwise).
- **I: the syringe strike is an action-menu entry** that only appears under conditions not met here (the item
  actually equipped in hand, the target's action list). The menu-entry object is the missing piece.

**Next step:** read who builds action-menu entries of type 7 (the writer of entry+0x3c = 7, near `Action_GetActionList`
0x0075f4a4), or select the entry through the action selection (AS_OpenSelection = E, SelectNext / Prev = the wheel as
WM_MOUSEWHEEL with UseMouse 1, confirm = left click). Then run the planned check:
- screenshots at 0 / 5 / 30 / 60 / 120 / 150 s
- victim +0x75e bit 0x08 (unconscious) / alive (vfunc 0x498)
- LevelControl +0xb1b / +0xb1f / +0xb13

Correction to section 2: +0x75d bit 0x20 is "clothes takeable", not "dead" (already fixed above).

## 5. How to make C47's syringe work like Contracts

C47 state already matches Contracts (built 2026-12-03, `test_syringe_sleep` PASS):
- the sleeper stays an engine body (draggable, clothes, guards react to a body)
- his script is held out of `Dead`, so no objective, death message or kill fee happens yet
- no wake-up; a shot by 47 finishes him (sedative.rs `sd_hit` lets the bullet through the dead-body check at
  0x0fdf39c3; rr_sleep.py `RRSedated` -> `RR_SedKill` -> `Dead`)

What to change, in order:
1. **Rating weights, Contracts' rule** (plugins/c47menu/src/rating.rs, owner: whoever holds rating.rs).
   - Today `rt_stats` takes sedated non-targets out of the kill counts, and "Sedated" is shown but costs nothing.
   - Make it cost like Contracts: a sedated guard = half a guard kill, a sedated civilian = a full civilian kill.
   - The finishing shot already moves him from sedated to killed (`sd_frame` drops him from the sedated list), the same
     as Contracts' harmed -> killed move. Keep that order so nobody counts twice.
   - Silent Assassin: Contracts doesn't settle it in this code (I). Proposal: a sedated guard keeps SA (that's the
     owner's C1_2 limo-driver idea, FIXES), a sedated civilian loses it.
2. **Body found:** keep it as is. Contracts uses one "reported" flag for dead and unconscious bodies. C47's `ExamineBody`
   / rr_stats body count already fires for a sleeper. Optional polish: a different HUD text, "Guards found an
   unconscious person" (Contracts' line).
3. **Behind-only rule:** Contracts allows the strike only from >= 110 deg behind. C47's 0x0fde7db0 already needs the
   victim facing away (`_DAT_0feca8c8`); no change.
4. **Mission targets:** in Contracts the script decides. C47's TargetPolicy=2 (the objective waits for the finishing
   shot) is the closest equivalent. Keep it.
5. **Contracts' Kill_Syringe clip** (optional, re-nonlethal stage 3): it's 281 frames. Trim it to the jab + collapse,
   or the 40-frame lock-out (0x0fdb2800 float 40.0) won't match.
6. **No wake-up timer:** Contracts has none. If the owner wants one later, C47 has `ResurrectFromRagDoll`
   (0x0fe00bf0; re-asleep.md). Not recommended: guards would then report 47.

The rating change doesn't need a new C47 state or native. `sd_each` (sedated list) + `is_target` + the existing
scene ints are enough. A test: `test_syringe_sleep` extended to read the rating's sedated and kill counts before and
after the finishing shot (sedated 1 / kills 0, then sedated 0 / kills 1).

### 4c. Third round (2026-12-04): how the syringe is actually used in Contracts (G + V)

**The player's syringe goes into food. The levels don't offer it as a takedown on people.**
- Action-menu entries are objects (vtable 0x71a310, base 0x71a290; Perform = vfunc +0x84 = 0x4913a0(heroRef)):
  - type at +0x3c, target ref at +0xcf, [1] = the object acted on
  - Perform checks entry vfunc 0x7c(hero), then calls 47's handler 0x5262c0 (hero vfunc 0x358) with the entry
- Type 7 = "use the held item on [1]". That's the only path to 0x52f0b0 and so to the 0x1000000c syringe action.
- Live entries:
  - C01-2: 235 entries, exactly **one** of type 7, on `FoodChicken`, with 47 holding the syringe and standing behind
    a guard
  - C01-1 (the asylum, where the syringes lie): no type-7 entries
  - None ever targets a person.
- In game: next to the kitchen chicken the action menu shows **"Place Syringe"** / Pick up Chicken Plate / Pick up
  Meat cleaver (`food_0.png`). E performed it: 47 crouched and did the action, and his held item went from
  CC_Syringe_01 to none, so the dose was used (`food_1.png`). He was then shot by an unfrozen NPC (death menu), so
  who ate the chicken and what happened to them wasn't observed.
- So in Contracts the syringe is a **poison for food / drink**, as the locale text says ("Will physically debilitate
  a target regardless of pain tolerance"). The person-injection animations (`Kill_Syringe`, `UB_Tighten_Syringe`,
  victim `Kill_Syringe`) and the strike action exist in code, but no level hands them to the player as an action
  entry on a person.
- Unconscious bodies in Contracts come only from level scripts (`SetBodyUnconscious`, sections 1-2). There's no
  player sedation of a guard to observe: the requested "sedate a guard, wait 2 min" test has no Contracts
  counterpart.

**What this means for C47 (updates section 5):**
- C47's sleep syringe (TargetPolicy=2) is a mod feature with no Contracts counterpart for the person strike. The rules
  to copy from Contracts are the unconscious-body model (sections 1-2: a body with a flag, discovered like a body, no
  wake-up) and the rating (section 3: harmed vs killed).
- A "poison the food" use (Contracts' real syringe) would be a separate C47 feature: an item-on-object action plus a
  script that kills whoever eats.

**Tools added this round:**
- `hcinput.Input.hook_hero_update()` / `hero_call()`: runs a queued engine call inside 47's own per-frame update (hero
  vtable slot 0xbc = 0x527530, test process only). Starting actions works there:
  - performing the body's type-9 entry dragged it (`cl2_*`)
  - its type-4 entry made **47 take the dead guard's clothes** (`cl3_sheet.png`; the menu then shows "Change
    clothes")
  - From the input-poll stub (`game_call`) the same calls crashed: fine for getters only.
- Note for runs: a Contracts test process can outlive a crashed run, and its renamed mutex ("HCtest") then makes the
  next launch exit at once (exit code 0, 1 s). Check for an old pid you started and end that exact pid.

### 4d. All levels checked: the only person sedation is scripted, in C01-1 (2026-12-04, G + V)

- **Static, every level pack:** `GiveSyringe` and `sedate` appear only in C01-1 ("Asylum Aftermath"). The other 12
  levels carry the syringe item and its texts but no sedation message. C01-1's tutorial hints:
  - "sneak, and use fiberwire, knife or sedative"
  - **"sedate: Try to sedate the mad surgeon"**
- **C01-1 code** (LevelControl action filter 0x4f8ab0): for an action entry whose message is GiveSyringe, it checks
  line of sight from 47 to the entry's target and refuses if it's blocked.
- **Live entries, C01-1 at the start:**
  - one entry carries `GiveSyringe`: type 6 = "send the entry's message (+0x40) to its target (+0x42) with 47's
    ref", object `MadmanRubberduck`, target an NPC actor (vtable 0x723228), the madman
  - "sedate" / "Sedate" share message id 0xac; no entry carries it yet (I: the script adds one later, when 47 has
    the syringe)
  - Performing the GiveSyringe entry inside 47's update (hero_call) delivered the message, but nothing visible
    happened. The level was still in its opening (white delirium) sequence, and 47 had the GiveAll items.
- **So, in Contracts** (V + G):
  - The player syringe is a food / drink poison ("Place Syringe"; any level with food or drink entries).
  - Sedating a person exists **once**: a scripted C01-1 objective. A madman trade (rubber duck -> GiveSyringe) gives
    47 the sedative; "sedate" is a scripted message to the mad surgeon's script, which makes him an unconscious body
    (SetBodyUnconscious, sections 1-2).
  - No level gives the player a general "sedate any guard" action.
- **Not observed in game:** the surgeon going down, his flag over 2+ minutes, and the counters. That needs playing
  C01-1 past its opening, or finding the scripted Sedate entry once it exists. What's left: run C01-1 until the
  level proper starts (the opening takes longer than the ~110 s of the other levels), then
  `H.scan(0x71a310)` for message 0xac on the surgeon, and perform it with `hero_call`.
- **Session hygiene, learned the hard way:** a stopped background sweep kept relaunching servers. hc_repl servers
  share one control folder (TEMP\hc_repl), so two servers at once confuse the client ("game exited" read from the
  other server). Run one server at a time and check `hc_repl.py serve` processes before starting. All test processes
  were ended by their exact pids (my own: J:\GameDev\HC-test2 / my scripts).

### 4e. Round 2 (2026-12-04 night): the syringe strike live on the mad surgeon (G + V)

**Result: the strike works and plays, but nobody goes to sleep.** Screenshots (local, git-ignored):
`c11_s2_strike.png` (47 stabbing the surgeon), `c11_s4_strike.png` (the surgeon doubled over), `c11_s8_strike.png`
(down on one knee), `c11_w000.png` / `c11_w081.png` / `c11_w151.png` (he walked off; 0 / 81 / 151 s).

How it was started (C01-1, HC-test2, hidden desktop, scripted input only):
- The surgeon is the actor named `MadmanSurgeon`. Actor names are at `[actor+0x824]`, not `[actor+4]`, which reads
  "Ground".
- 47 held a syringe:
  - first run: `CC_Syringe_01` from GiveAll
  - second run: the level's own `Syringe`, picked up from the MadmanLab1 table with the game's pickup entry, run
    through 47's action handler 0x5262c0 inside his update. The HUD showed "Pick up Syringe" and then "Syringe 2".
- He stood behind the frozen surgeon, so his close target (hero+0x1314) was the surgeon.
- The surgeon was unfrozen, then a small stub ran inside 47's update (hero_call) and did what 0x52f0b0 does after its
  container check: alloc (0x521f10(0x1d)), `0x53c160(0x1000000c, hero, [hero+0x271], container, item, 1)`, then hero
  vfunc 0x304(action). The container is the victim actor; the person strike never uses it.
- No crash. 47 walked in and stabbed; the victim played the hit; the dose was used up (CC: the item left the HUD;
  level Syringe: the held item became the CC syringe with one charge left).

What happened to the victims (sampled every 10 s for 150 s, and every 0.5 s for 20 s):

| victim | item | +0x75e | +0x75d | rating (score, eh, ek, ih, ik) | after the hit |
|---|---|---|---|---|---|
| MadmanSurgeon | CC_Syringe_01 | 0x60 throughout | 0xc4 | 0, 0, 0, 0, 0 | doubles over ~2 s, then walks his route |
| MadmanSurgeon (2nd game) | level Syringe | 0x60 | 0xc4 | all 0 | same |
| MadmanHall#01 | CC_Syringe_01 | 0x60 | 0xc4 | all 0 | same; walks off within 1.5 s |

Why (V, read this round):
- The strike's effect on the victim is only 0x53c730:
  - victim vfunc 0x54c(0)
  - clear +0x75d bit 0x80 (0x5192f0)
  - `Msg_StartAnimation("Kill_Syringe")` (0x53e980)
  - placement (0x53c960)
  No life state, no unconscious flag, no harm report to LevelControl.
- Before the strike, LevelControl vfunc 0x94 is asked. In C01-1 (class vtable 0x721238) it is 0x4f8a50. It refuses
  only `CC_Syringe_01` on actors named `SWAT_01` (armored); everything else is allowed.
- C01-1's level class (0x4f8410 init, vtable 0x721238) is C++ in the exe. It handles only `GiveSyringe` (47 **gives**
  his needle to a junkie madman, dialog C01-1_GS_01..05: "You've got the needle, sir, give it to me") and
  `deadclones`. There is no surgeon code, and no exe string names the surgeon.
- `sedate` is only a hint key ("Try to sedate the mad surgeon", registered in the message-name table 0x591ed0); nothing
  in the exe sends it.
- **Correction to 4d:** `GiveSyringe` takes the syringe from 47 (he gives it to the madman); it does not hand it to
  him.

**So, in Contracts as shipped:**
- The person strike plays and spends the dose, but it is a stagger, not a sedation.
- Unconscious bodies come only from level-script `SetBodyUnconscious`, and nothing calls it after a strike.
- The only working syringe use is still poisoning food or drink (4c).
- The C01-1 hint describes a sedation the game doesn't carry out (I: cut or unfinished).
- For C47 this changes nothing in section 5: C47's sleep syringe is our own feature. Copy Contracts' rules for:
  - the strike: from behind (>= 110 deg), spends one dose, refused on armored targets (C01-1 blocks it on SWAT_01)
  - the body model and the rating (sections 1-3)

Tools / scratch for this round (scratchpad, not committed): the strike stub (`c11_strike.py`), C01-1 setup
(`c11_setup.py`), `hcdis.py` (capstone on the exe file).

## 6. Plan: a working syringe in C47, matched to Contracts (2026-12-05, from sections 1-4e + C47's code)

**C47 already has the core, built and tested 2026-12-03** (re-weapons-syringe-coin.md "Built", re-asleep.md;
feature `syringe`, needs `script_size_limit`; `mod/features.ini` currently `syringe = no`):

| question | C47 answer (V, built) | Contracts (V + G, this note) |
|---|---|---|
| which native puts him down | the stock strike (player vfunc +0x8b4 = 0x0fde7db0) sends ProjectileHit damage -1; being.sdl runs `TrackLinkObj.Die()` + ragdoll (BecomeRagDoll 0x0fe009f0). `tools/rr_sleep.py` holds him in a new state `RRSedated` instead of `Dead` | script native `SetBodyUnconscious` (0x599dc0) only. The engine strike (4e) never calls it; no level does after a strike |
| which state flag | track-link object +0x76e = 1 (body: drag, clothes, guards finding him), script member `iRRSedated` (1 asleep, 2 finished), plugin list `sd_is_sedated` (sedative.rs; saved / restored by name in saves.rs) | actor +0x75e bit 0x08 (unconscious) on top of the body state; +0x75e bit 0x04 = reported |
| what finishes him | 47's next hit on the body: `sd_hit` lets the ProjectileHit through for a sleeper -> `RRSEDKILL` -> `Dead` (OnDead / objective / kill fee run now) | n/a (no sleepers) |
| wakes after N s? | **no** (`[Syringe] WakeAfterS` designed, default 0 = never, not built) | **no**: no engine wake-up; nobody even goes to sleep (4e) |
| rating | rating.rs: a sedated non-target is "Sedated" (not a kill) on the stats screen; the finishing shot makes it a kill | harmed / killed counters with weights: enemy harmed +1, killed +2; innocent harmed +3, killed +3; harmed -> killed on a later kill (section 3) |

**What's left to make it "work like Contracts", in order of value:**
1. **Turn it on for the owner.** `syringe = yes` (plus `script_size_limit`). In C5_1 the item comes from the shop; the
   owner's test plan is in re-weapons-syringe-coin.md.
2. **Rating weights (rating.rs, rating session):** count a sedated guard as *enemy harmed* (half a guard kill) and a
   sedated civilian as *innocent harmed* (= an innocent kill), and move harmed to killed when the finishing shot lands.
   Today "Sedated" is a separate line with no score weight.
3. **Behind-only rule (sedative.rs prepare / strike gate):** Contracts' strike needs the victim's angle to 47 >= 110
   deg (0x53caf0, section 1). C47's strike only needs him in front of 47, so a face-to-face syringe works. Gate the
   strike on the victim's facing (his matrix vs 47's position) and refuse with a toast; ini `[Syringe] BehindOnly=1`.
4. **Armoured targets (optional):** Contracts' C01-1 refuses the CC syringe on `SWAT_01`. A C47 list of names in the
   ini if the owner wants it (e.g. C5 SWAT).
5. **"Guards found an unconscious person":** when guards find a sleeper, show a different toast or HUD text; the body
   count already fires. Text-only (rr_stats / HUD); Contracts and H2 use exactly this line.
6. **Wake-up: don't.** Neither Contracts nor H2 wakes a sleeper, and C47 has no get-up clip. If the owner asks anyway:
   `ResurrectFromRagDoll` (0x0fe00bf0) after `WakeAfterS`, as designed in re-asleep.md 2c.

Tests to extend: `test_syringe_sleep` (+ the behind rule: a face-to-face strike refused, a strike from behind accepted),
and a rating test for the harmed weights.
