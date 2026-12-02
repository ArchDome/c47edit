# re-objectives: how the engine keeps mission objectives, targets and the mission end (2026-12-02)

For the rating system (branch `rating`, `tasks/SPEC_RATING.md`), to replace the hand-made per-level target table.
All addresses: HitmanDlc.dlc at its preferred base 0x0fcc0000. Found statically in the Ghidra decompile
(`J:\Tools\ghidra_projects\decomp\HitmanDlc.dlc.c`, ReVa was not available in the session) + raw byte reads of the
clean GOG HitmanDlc.dlc (vtables, message table) + the level scripts of all 13 levels (read from the clean install).
**V** = verified (code read end to end / byte table read), **L** = verified live in a headless run, **I** = inferred.

## Short answer

- **Objectives are NOT on characters.** There is no "target" flag in the engine. Each level has its own C++
  LevelControl subclass in HitmanDlc (`_ZT1OBJ_LevelControlX_Y`) that creates the objectives in its Init and
  completes them on (a) the death of a character it names (object name compare or a ZGEOMREF property), (b) a
  level message the target's script sends ("BorisKilled", "DrugLordKilled"), or (c) the generic
  `ObjectiveCompleted "<Name>"` message from a script's `OnDead()` (`C1_4_LeeHong.sdl:36`). Full table: section 5.
  So "this kill completed an objective" = the objective flips to done in the same frame as the death.
- **The objective list is one global table**, `lGlobalStatusReftab`, readable at any time (layout below).
- **Mission complete / failed** are LevelControl messages (`MSG_MISSIONSUCCESS`, `MSG_MISSIONFAILED`, `HitmanDied`,
  `SetMissionStatus`, `ExitBoxActivated`, `MSG_TerminateLevel`) that all end in LevelControl's virtual
  **TerminateLevel** (vtable slot +0xbc of the per-level classes; base 0x0fd07030) - the function death.rs already
  hooks (`dh_terminate`). The state at **LevelControl+0x144** says success (>=4) or failure (3).
- **Engine statistics:** only a kill count per iDNACode (`lGlobalKillsReftab`, what the laptop charges the
  "Kills %d x -%d" fee from) and a body counter (LevelControl+0x14c, saved as `lHitmanBodyCount`). No shots, no
  "spotted", no alarm counters: keep counting those ourselves (rating.rs / rr_stats.py already do).

## 1. Where objectives live (V)

Global store = `[[ZSysInterface] + 0x59]` vfunc 0x2c (the GLOBAL store; 0x30 is the per-scene one saves.rs walks;
see `tools/scratch/scene_store_probe.py`). Named values, get = store vfunc 0x9c(name, &out), set = vfunc 0x54.

| name | what |
|---|---|
| `lGlobalStatusReftab` (str 0x0fee72c0) | handle of a reftab (list) of objective entries, creation order |
| `lGlobalKillsReftab` (str 0x0fee72d4) | handle of a reftab of kill entries |
| `strObjectiveInfo_Data` (0x0fee72e8) | blob copy of both (written by 0x0fd23c30 each time the laptop opens) |
| `lHitmanMissionStatus` (0x0fee3548) | LevelControl+0x144 copied at the mission end / SetMissionStatus |
| `lHitmanBodyCount` (0x0fee3a30) | LevelControl+0x14c copied at the end |
| `lHitmanTerminateLevel` (0x0fee3a80) | 1 once TerminateLevel ran |

Objective entry (malloc 8, built by 0x0fd22e90): `+0 char *name` (the script id, e.g. "EliminateLeeHong"),
`+4 char *status` = the LOCALISED `Laptop_Misc/Accomplished` or `Laptop_Misc/NotAccomplished` text (raw strings
"Accomplished" / "NotAccomplished" when no locale). There is no failed state per objective and no target reference:
done/not done only, and done is told by comparing the text (compare with the same locale lookup, or with the
English raw string when no locale). A new objective starts NotAccomplished.

Functions (all V):
- 0x0fd074b0 `AddObjective(name, float order)` - only if the name is new (find = 0x0fd23570, strcmp on +0).
- 0x0fd07530 `SetObjective(name, bool done)` - logs "Tried to access non existent objective" for an unknown name,
  else 0x0fd23490(entry, done) replaces +4 and logs "Mission objective change: %s is now %s".
- 0x0fd23430 = objective count; 0x0fd23620 = kill-table count; 0x0fd23290 = clear both (mission start/end).
- **0x0fd23720 `int Serialize(char *buf /*ecx*/, int size /*edx*/)`** (fastcall, plain ret; buf 0 = return the size):
  `name\0status\0 ... \0` then `(int dna, int count)` pairs, then `-1`. 0x0fd238e0 = load from that blob.
  Easiest live read for a plugin: call it twice (size, then fill). `tools/re/objectives_probe.py` does this.

## 2. Targets (V for the mechanism, I for completeness)

- No engine flag. The script id of the objective + `ObjectiveCompleted` from the dying target's script is all.
- Per character the engine only knows `iDNACode` (Man 1, Guard 2, others/`DNA_Override` from level data) - what
  KillPerson sends. Not a target marker (see rating.md: DNA codes don't identify targets).
- Practical plugin rule (I): watch the objective table each frame (or hook 0x0fd07530); when an entry flips to
  Accomplished in the same frame (or within ~1 s) that a character died, that dead character was the target of
  that objective -> count it as a target kill. Non-kill objectives (find safe, deliver jade) flip without a death.
  Alternative: hook 0x0fd07530 and record the SENDER is not possible from its args (only name + bool).
- C1_4 also keeps its own scene ints (`StatusJade`, `StatusHong`, ...) and `C1_4_Hitman.sdl` checks them before it
  sends `SetMissionStatus 1` + `ExitBoxActivated`: per-level scripts, not engine data.

## 3. Mission end flow (V)

LevelControl message table (name -> stub `jmp [vtbl+N]`) at 0x0fee5158..0x0fee5240; per-level LevelControl
classes: 13 vtables (first 0x0feb209c = C0_1, next 0x0feb2184, ...). Handlers (slot: function):

| message | slot | handler | does |
|---|---|---|---|
| ActorDeadRef | +0x54 | 0x0fd07180 | body counter +0x14c += 1, tells every tracked being "ActorDead" |
| MSG_MISSIONFAILED | +0x58 | 0x0fd07350 | +0x144 = 3, TerminateLevel |
| MSG_MISSIONSUCCESS | +0x5c | 0x0fd07370 | +0x144 = arg (4 when no arg), TerminateLevel |
| ExitBoxActivated | +0x60 | 0x0fd072d0 | state 1 (running): open the laptop status page (sStateOverride = StateDebriefingBase); else TerminateLevel |
| HitmanDied | +0x64 | 0x0fd073b0 | +0x144 = 3, TerminateLevel |
| MissionTimeout | +0x68 | 0x0fd073d0 | arms the timeout (+0x1ce, +0x140 = now + secs); frame fn ends the level then |
| CreateObjective | +0x6c | 0x0fd07410 | AddObjective(name, counter +0x148++) |
| ObjectiveCompleted | +0x70 | 0x0fd07450 | SetObjective(name, 1) |
| ObjectiveUncompleted | +0x74 | 0x0fd07470 | SetObjective(name, 0) |
| SetMissionStatus | +0x78 | 0x0fd07490 -> slot +0xb0 = 0x0fd075c0 | 0/1/2/3 -> +0x144 = 3/4/5/6; 0 also shows "Missionfailed" |
| MSG_TerminateLevel | +0x7c | 0x0fd07710 | TerminateLevel |
| KillPerson | +0x80 | 0x0fd07730 -> +0xb8 = 0x0fd07720 | kill table[iDNACode] += 1 (0x0fd236d0) |

Other vtable slots: +0xa8 SetObjective 0x0fd07530, +0xac AddObjective 0x0fd074b0, +0xb4 clear tables,
+0xbc TerminateLevel (0x0fcf6990 in C0_1, 0x0fd07030 base in the others; C5_1-style end with outro scene choice at 0x0fd02570).
death.rs's "slot +0x230 of vtable 0x0feb2010" is the same table entry: 0x0feb2010 + 0x230 = 0x0feb2240 =
second class's vtable 0x0feb2184 + 0xbc (V). Vtable starts (= MSG_MISSIONFAILED entry - 0x58): 0x0feb209c, 0x0feb2184, 0x0feb22cc, 0x0feb23b4, ...
(sizes differ per class).

**LevelControl+0x144 states** (V): 1 = playing (set at start), 2 = start/dress-up phase (I), 3 = failed,
4 = success (SetMissionStatus 1 / MSG_MISSIONSUCCESS), 5 / 6 = SetMissionStatus 2 / 3 (6 also = the dev cheat
Ctrl+S in the frame fn 0x0fd06a70, flag +0x1d0) (meaning of 5/6 not known, I).

**TerminateLevel 0x0fd07030** (V): global `lHitmanTerminateLevel = 1`; log "Terminatelevel"; +0x1d0 set -> state 6;
state < 4 -> 3; sends this[0xd]/this[0xc] (MSG_WRITEEXITTEXT) with success flag; vfunc +0xc4 (I: copies state and
body count into the global store); then success + an outro scene name at +0xbc -> flags +0x1d2/+0x154, load that
scene; else load the laptop scene (+0x38) or "Intro". The debriefing laptop page is `StateDebriefing`
(_ZWINGROUP_StateDebriefing 0x0fd2e0e0, handler 0x0fd2e110) and its build fn around 0x0fd2fxxx reads
objectives (0x0fd23430/0x0fd23670) and kills (0x0fd23620/0x0fd23230) and the Post_laptop strings
("%.4s/Post_laptop/Objectives", "%.4s/Post_laptop/Kills/%d", "%d  x  -%d", TotalPayment, lHitmanPayment).

So for the rating screen: hooking TerminateLevel (as death.rs does) is the right moment - it is the single exit for
success, failure, death and timeout. Read +0x144 there (>=4 = success) and the objective table (still filled:
it is cleared only on the next level start, 0x0fd06fc0 / 0x0fd23290).

## 4. Engine statistics (V)

- kills per iDNACode (`lGlobalKillsReftab`), body counter (+0x14c, counts ActorDeadRef - every reported death,
  I: guards and civilians alike), mission time (global clock), payment (`lHitmanPayment`). Nothing else.

## 5. Per-level objective + target table (V unless marked; 2026-12-02 second pass)

Sources: the per-level LevelControl classes (vtable overrides vs the base listed per level; +0x08 = Init, +0x24 =
message handler, +0x54 = ActorDeadRef, +0x60 = ExitBox, +0xbc = TerminateLevel), the level scripts (read in memory
from the clean install's level zips with `J:\Tools\re_scratch\sdlgrep.py`, outside the repo) and
`Setup/locale.zip resources.xml` (folder "Objectives" = the laptop text per objective id).

**Engine fact used by several levels (V, disassembly 0x0fd07180):** the base ActorDeadRef handler (every death a
being reports: being.sdl Dead state sends `ActorDeadRef` to the hero, line 436, and `KillPerson iDNACode`, line 437)
does body counter +0x14c += 1 and **SetSceneBool("b" + <object name>, 1)** in the scene store (store vfunc 0x5c),
object name = `*(*(obj+0x44)+0x34)`. So `b<Name>` scene bools say who died, by object name, in every level.

| level | class vtable | objectives (id, creation order) | completed by | target(s) | non-target rules / fail |
|---|---|---|---|---|---|
| C0_1 | 0x0feb209c | none | - | none | `Personel02.sdl` OnDead before the door is opened -> SetMissionStatus 0 (fail) |
| C1_1 | 0x0feb2184 | RedDragon (0), BlueLotus (1, starts DONE) | ActorDead 0x0fcf7500: object `RedDragon_ChiefNegotiator` dead -> RedDragon done; `BlueLotusNegotiator` dead -> BlueLotus UNDONE | `RedDragon_ChiefNegotiator` | killing `BlueLotusNegotiator` undoes an objective; negotiator script Leave/Flee -> fail |
| C1_2 | 0x0feb22cc | BlueLotusNegotiator (0), BlueLotusBodyGuards (1) | ActorDead 0x0fcf8030: `BlueLotusNegotiator`; bodyguards = counter +0x1d9 from 8, -1 per death of `BlueLotusMember#bg0/#bg1`, `BlueLotusMemberCarGuard`, `LimoDriver`, `BlueLotusMember#SE1..#SE4`; 0 -> done | those 9 object names | `C1_2_Limo.sdl:93` car not exploded -> fail; ExitBox 0x0fcf8190: negotiator + all 8 -> SetMissionStatus 3 |
| C1_3 | 0x0feb23b4 | RedDragonMemberKilled (0), RedDragonMemberHidden (1), PoliceChiefKilled (2), AmuletLeftInRestaurant (3) | ActorDead 0x0fcf9470 compares the dead ref with the class's ZGEOMREF properties `rRedDragonMember` / `rPoliceChief`; Hidden = a script message; Amulet = position check 0x0fcf95b0 (can flip back) | the objects behind `rRedDragonMember`, `rPoliceChief` (level data) | pedestrians / neutrals dying while 47 is not dressed as the Red Dragon member -> `MSG_C1_3_MissionFailed`; ExitBox 0x0fcf9520: counter +0x24f (3) == 0 + amulet -> status 3 |
| C1_4 | 0x0feb249c | DeliverJadeFigure, EliminateLeeHong, FindSafeCombination, FindSafeLocation (L: probe) | scripts: `C1_4_LeeHong.sdl:36` (OnDead), `C1_4_HerbShopOwner.sdl:181/273`, `C1_4_Lei.sdl:844` + C++ msg handler (combination), `C1_4_Safe.sdl:125` | the character running `C1_4_LeeHong.sdl` (object `TriadLeader`, rating.md) | HerbShopOwner / CIAAgent OnDead -> fail + MissionTimeout 120; `C1_4_Hitman.sdl:78` all 4 scene ints -> SetMissionStatus 1 |
| C2_1 | 0x0feb2584 | GangCar (0), Suitcase (1), Ivan (2) | `GangCar.sdl:73`; C++ msg handler 0x0fcfab10: message `AttachTrackingDeviceSuitcase` -> Suitcase + GangCar done; `Ivan.sdl:236` | **none** (Ivan must live: his death / attack = fail) | Stripper OnDead (before done), DutchGangMemberGuard outside the warehouse, Ivan OnDead/OnAttacked -> fail; `Ivan.sdl:284` tracking device -> SetMissionStatus 1 |
| C2_2 | 0x0feb266c | Boris killed (1), Nuke disarmed (2), Ship secured (3) (all in Init 0x0fcfb0f0) | msg handler 0x0fcfb880: `BorisKilled` (sent by `Boris.sdl:78`) -> Boris killed; `NukeDisarmed` / `ShipSecured` messages (ids registered in Init with `NukeBlown`, `BorisEscaped`; I: which field is which) | the character running `Boris.sdl` (object `Boris`) | `BorisEscaped` message (Boris.sdl:125) = he got away |
| C3_1 | 0x0feb2854 | FrantzFuchs (0), Bomb (2) | ActorDead 0x0fcffe00: base handler, then reads scene bool `bFrantz Fuchs` -> FrantzFuchs done; Bomb set in the ExitBox override 0x0fcffa30 from Kitchen / Entrance / BombXRay checks (done or not, at the exit) | object `Frantz Fuchs` (script Terrorist.sdl). NOT `FritzFuchs.sdl` (his brother) | killing Frantz makes `TerroristGuard02` hunt 47 |
| C4_1 | 0x0feb293c | Idol Secured (0) | `C4_1_IndianChief.sdl:85` | **none** | IndianChief / IndianBrother OnDead -> fail; chief's script -> status 1 + TerminateLevel |
| C4_2 | 0x0feb2a8c | Escape Through Hidden Passage (0) | msg handler 0x0fd01580: EnterTunnel + cut-sequence last frame -> done, status 3, TerminateLevel | **none** | - |
| C4_3 | 0x0feb2b74 | DrugLord (0), SecretLab (1) | msg handler 0x0fd01c80: `DrugLordKilled` (`DrugLord.sdl:122`), `LabDestroyed` (`C4_3MissionControl.sdl:60`) | the character running `DrugLord.sdl` (object `Drug_Lord`) | ExitBox override 0x0fd01d10 |
| C5_1 | 0x0feb2c5c | Kovacs (0) = "Eliminate doctor Kovacs" | **nothing**: no code or script ever completes "Kovacs" (only AddObjective 0x0fd022c0 refers to it; no script sends it) | the character running **`ProfAss.sdl`** (script `ProfAssistant`; in its dialogue it answers "Yes, I am" to "are you the only dr. Kovacs here?"; its OnDead only activates the SWAT team). Object/model `Scientist_Assistant` per rating.md + the pack's cloth list (I: object name not tied to the script by a byte read) | `EnterNextLevel.sdl:45` -> SetMissionStatus 3 + TerminateLevel whether or not Kovacs died: the laptop shows "Kovacs" NotAccomplished even after the kill |
| C5_2 | 0x0feb2d44 | none | `Scientist.sdl:364` (Ort-Meyer) -> MSG_MISSIONSUCCESS | Ort-Meyer (script Scientist.sdl) | - |

For the rating: the generic rule "objective flips to done in the death's frame" works for C1_1, C1_2 (the 8th
bodyguard only), C1_3, C1_4, C2_2, C3_1, C4_3; it does NOT work for C5_1 (never flips; keep a name rule:
ProfAss / Scientist_Assistant) and C5_2 (no objective; Ort-Meyer's death ends the mission). The C1_2 bodyguards
before the last one don't flip anything: use the name list above (or "a death decremented +0x1d9").
`SetMissionStatus 3` (= state 6) is what C1_2, C1_3, C4_2, C5_1 send for a full success; C1_4/C2_1/C4_1 send 1 (= 4).

## 6. Per-mission statistics: what the engine has (V unless marked)

| stat | engine source | exact? |
|---|---|---|
| deaths (who) | scene bool `b<object name>` + body counter LevelControl+0x14c (both in 0x0fd07180, per ActorDeadRef) | yes for every death that runs being.sdl's Dead state; deaths through the `Die` native skip it (rating.md) |
| kills by type | global `lGlobalKillsReftab` {iDNACode, count} (KillPerson); read with 0x0fd23720 | yes, same caveat; DNA_Override in level data changes codes |
| shots fired | none in the engine; the shot code 0x0fdb0220 (shot.rs hook, holder = player vtable 0x0fec9eb4) is the place to count | plugin-counted |
| disguise changes | hero fn 0x0fdd99d0: sets the dress (hero vfunc 0x504 with "AllLevels/HitmanDress.zip\Hitman..."), sends `Hitman_ChangedClothes` to the hero and broadcasts it to all TrackLinkObjects (+0x278). Current outfit = global/scene string `strHitmanDress` | hook 0x0fdd99d0 for an exact count (I: also runs for the level-start dress, skip the first) |
| bodies found / witnesses / spotted / alarms | no engine counters. NPCs get `Hitman_ChangedClothes`, `MSG_ALARM_REFPOS`, `FireWeapon`, `HelpRequest`, `ObjectVisibleInternal` message ids registered in the TrackLinkObj init 0x0fdf2360 (fields +0x859.. +0x889); the decisions are in the guard scripts (Guard.sdl ExamineBody / NewTarget / AttackTarget, where rr_stats.py already counts) | script-counted (current approach is the right one) |
| time | `[ZSysInterface]+0x37c5` (double, game time) | yes |
| money | `lHitmanPayment` (debriefing) | yes, after the laptop |

## Live check (L, 2026-12-02)

`python tools/re/objectives_probe.py C1_HongKong/C1_4.zip 8` (worktree re-objectives): serialized size 145,
4 objectives `DeliverJadeFigure, EliminateLeeHong, FindSafeCombination, FindSafeLocation`, all
**"Not accomplished"** (the localised text, note the space and lower case: compare against the locale lookup of
`Laptop_Misc/Accomplished`, not the raw id), kill table empty. So the table is filled within the first seconds
(CreateObjective at level start) and 0x0fd23720 is safe to call from another thread while the game is suspended.
Not yet seen live: an entry flipping to Accomplished, and kill entries (needs a script-driven kill, not `Die`).

## Open / next

- `objectives_probe.py` now also finds the live LevelControl (heap scan for the 13 vtables, state 1..6) and prints
  +0x144 / +0x14c / +0x148 / +0x1d0: written while game launches were on hold, **not run yet**.
- Live checks still to do: a script-driven target kill flipping an objective (C1_1 negotiator is the simplest), the
  `b<Name>` bool after a death, the C5_1 Kovacs object name (`Scientist_Assistant`?) and C5_2 Ort-Meyer's:
  `python tools/re/objectives_probe.py --names C5_Sanitarium/C5_1.zip 5` (and C5_2) once game slots are free.
- Who creates the objectives: answered, the per-level C++ Init (section 5); no script sends CreateObjective.
- rating.rs change (owner of rating.rs decides): replace `[RatingTargets]` with "objective flipped to Accomplished
  within ~1 s of a death = target", keep the ini table only as a fallback (needed for C5_1, C5_2, early C1_2 kills).

## 7. Checked against `tools/rating_targets.py` (branch rating)

| level | rating_targets.py | engine / scripts say | action |
|---|---|---|---|
| C1_1 | RedDragon_ChiefNegotiator | same (exact name compare in 0x0fcf7500) | ok |
| C1_2 | prefixes BlueLotus, LimoDriver | exactly 9: BlueLotusNegotiator, BlueLotusMember#bg0/#bg1/#SE1..#SE4, BlueLotusMemberCarGuard, LimoDriver | ok (prefix is a superset; fine unless another "BlueLotus*" character exists) |
| C1_3 | PoliceChief, RedDragonMember | the two ZGEOMREF properties rPoliceChief / rRedDragonMember | ok (I: names = the refs' objects) |
| C1_4 | TriadLeader | the character running C1_4_LeeHong.sdl | ok (name from headless runs) |
| C2_2 | Boris | Boris.sdl sends BorisKilled | ok |
| C3_1 | Frantz Fuchs | exact: scene bool `bFrantz Fuchs` (name with a space) | ok |
| C4_3 | Drug_Lord | DrugLord.sdl sends DrugLordKilled | ok |
| C5_1 | Scientist_Assistant (unverified) | target = the character running **ProfAss.sdl** (Dr. Kovacs by its own dialogue); the objective never completes | script side VERIFIED; object name still needs one live read (script name of the character called Scientist_Assistant) |
| C5_2 | none ("no kill objective") | **Ort-Meyer is the target**: Scientist.sdl `state Dead()` plays the triumph cut-sequence and sends MSG_MISSIONSUCCESS (line 364) | add Ort-Meyer's object name (live read needed) |

**C5_2 death-counting gap (V, scripts):** `Scientist.sdl:347` (Ort-Meyer) and `Clone.sdl:354` (the 48 clones) both
OVERRIDE `state Dead()`, so being.sdl's Dead code never runs for them: no ActorDeadRef (no `b<Name>`, no body
count), no KillPerson, and none of rr_stats.py's script counters. The rating's dead-flag poll (+0x76e) then counts
every clone and Ort-Meyer as "remainder = guard kills" -> Silent Assassin is impossible in C5_2 by construction
(the clones attack 47; the level is a shoot-out). These are the only two Dead overrides in all 13 levels' scripts.
Design choice for the owner: NoRating for C5_2, or count clones as neither guards nor civilians (they are enemies
that must be fought) and Ort-Meyer as the target.
