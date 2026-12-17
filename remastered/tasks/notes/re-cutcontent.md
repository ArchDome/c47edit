# re-cutcontent: cut / unused content in the Glacier 1 games (2026-12-02, read-only research)

Owner's question: "Are there any hints or scraps of cut levels from any game in the series?"
Short answer: **no cut C47 level survives as data**. What survives: whole voiced conversations no script plays,
a few cut cutscene/scene leftovers, the engine's attract-mode demo player (its recordings were not shipped), one
unused music track, and in the later games, leftover level-control classes for missions that were removed
(Blood Money M07, H2SA "32") plus a numbering gap in Contracts (C04/C05).

Method (scratch scripts in the session scratchpad, not in the repo): English.idx names vs every string literal
in all level .sdl / Pack.SPK and all DLLs (prefix match, so folder references count as used); .sdl files no level
loads; area-zip names inside each Pack.SPK; DLL strings (HitmanDlc, gsc, system, EngineData, hitman.exe);
Contracts exe + the H2SA / Blood Money memory dumps (`other ioi games/_dumps`) for scene / level-control names vs
the Scenes folders. Confidence: **High** = two independent signs, **Med** = string scan only (a script could
still build the id at run time), **Low** = a hint.

## Top 5 restorable

| # | What | Where | Sure? | Effort |
|---|---|---|---|---|
| 1 | **Voiced conversations no script plays** (full sets, all lines present in English.bin) | see list A | Med-High | Easy: one `Dialog.ShowText` / dialog state per NPC in the level .sdl (same route as `guard_small_talk`, `tzun_warnings`). Hours per scene. |
| 2 | **C1_4 basement password scene**: `C1_4/Dialogs_1/BasementGuard/Password`, `NoPassword`, `GuardShift` (RDM guard + 47) | C1_4, English.idx | Med-High (no script or SPK string names it) | Medium: a guard at the basement door that asks for a password (the C2_2 gate mechanic in Hong Kong). Needs a password source (Lei / CIA agent line) + door lock. 1-2 sessions. |
| 3 | **47's combat one-liners**: `AllLevels/Hitman/OnelineFight` 1H-18H, `OnelineAfterFight` 1H-22H (40 lines), plus `Hitman/Shot`, `Hitman/wound` 1H-6H | English.idx | Med (gsc has a `Dialog.OneLiner` call; nothing references these folders) | Easy-medium: plugin or Guard.sdl hook "47 killed an attacker / took a hit -> random line, 30 s cooldown". Listen first: some may be cheesy. Make it a switch. |
| 4 | **Attract-mode demos**: HitmanDlc has DemoMode / `lOnlyDemoLevels` / `PlayDemo1-9`, `RecordDemo1-9` (Shift+digit keys, Ctrl+Shift+D = "DemoLevels") and a playlist of `<level dir>\Demo1.rec` (C0, C1 x2, C2 x2, C3 x2, C4, C5); no `.rec` file ships | HitmanDlc strings | High that it exists; unknown whether it still works | Medium: try `RecordDemo1` headless, check a .rec is written and plays back; then ship our own recorded demos as a title-screen attract loop. |
| 5 | **Unused music**: `Music/Romania/Mellow Fighting.sgt` (+ Low copy). No name reference anywhere (levels-2 found it) | Music | High that it is unused; its purpose (death / mellow fight) is a guess | Easy once the mood id call is found (FIXES "Death music"): register it under a free id and play it on death or as a C5 low-alert fight track. |

## A. Voiced but never referenced (English.idx ids; whole conversations unless noted)
Checked against every .sdl / Pack.SPK / DLL string. Entries where some lines of a set ARE referenced are marked
"partial" (the unreferenced ones may be 47's replies played by the dialog system, so lower confidence).
- **C1_4**: `ZunPoisonCut/1` (1L Lee, 2Z Zun: lines for the poison-Zun cut sequence, group `C1_4_PoisonZun.zip` exists
  in the level; the cutscene plays mute). `Waiter/WaiterWaiter` (5 lines, two waiters talking). `Lei/KilledMadame`
  (3 x 47). `Bartender/Brothel1`. `BasementGuard/*` (Top 5 #2). `Hitman/1`, `Hitman/2`, `LeeHong` 1L, `Zun` 1Z/2Z,
  `CIAAgent` 6H (partial).
- **C2_1**: `Ivan/2..5` (single Ivan lines; Ivan/1 is used). `Dogs/1` 1H-4H (47 to the dogs; already in FIXES).
- **C3_1**: `Dentist/2,3,4,6,8` (scripts use 1, 5, 7 only: 5 more 4-line dentist chats), `BellboyReceptionist/1`,
  `TerroristGuard/4`, `Bartender/1`, `Hitman/1` 2H.
- **C4_1**: `Guard/1..4` (GA/GB two-guard chats), `Guard/5` (12 lines), `Guard/6`, `Guard/7`, `Hitman/1` 2H-5H.
  Whole C4_1 guard banter is unused: biggest single set.
- **C4_2**: `Jaguar/1` 1H-4H (47 to the jaguar/panther; `Die_Panther.zip` scene exists).
- **C5_1**: `SwatOfficer/ShowID`, `Walkie`, `Yell` (10 lines: a SWAT ID check, cf. patdowns), `Doctor/1`, `Doctor/2`
  (6 lines each; only `Doctor/3` is used), `CIAAgent/GiveDoteCut` 1C.
- **C5_2**: `Clone/1..7` (15 lines, 47 / Professor to a clone), `Professor/5..8` (partial, 47's 2H replies).
- **AllLevels**: `Flashbacks/C1_4` (one flashback line), `Hitman/IntroSpeak/1`, test ids `C1_2/test/test`, `Test/1`.
- Generic guard / civilian sets (`GuardsChinese|Europeans|SouthAmerican/Action|IntoAlarm|Shot|NoEntrance`,
  `Civilians/*/Panic|Shot`) also show as unreferenced, but guards plainly shout in game: they are probably picked by
  the engine through SoundInfo objects, not by name. **Not cut** - ignore. (Provocation / Repel / GoAway / Frisk were
  already confirmed cut and restored: `guard_small_talk`, patdowns.)
Check before building: listen to each set (tools/rr_voice.py can decode) and confirm in game that it never plays.

## B. Scenes, cutscenes, scripts
- `C5_Sanitarium/Guard_Call_Professor.zip` (`Cut_Guard_Call.sdl`, script GuardCall: guard calls the doctor, professor
  calls the police, 4 voiced lines). Name says "Cut" but C5_1's Pack.SPK references it 9x and the lines exist: it is
  most likely the C5_1 cut SEQUENCE (cutscene), not cut content. Low.
- `CutScenes/C2_RotterdamHarbor/C2_1_PlaceTrackingDeviceSuitcase.zip` is named in HitmanDlc, but the install has
  no `Cutscenes/C2_RotterdamHarbor` folder. C2_1's Pack.SPK carries an area group of the same name, so the
  sequence probably plays from inside the level. Leftover path, Low-Med. Nothing to restore unless the in-level one
  turns out to be a stub (check in game: placing the tracker in the suitcase).
- `OLD_CutSequenceList_02/03/04`: these sit in `CutScenes/HitmanDying.zip`, which every level carries (the death
  cutscene), next to the live `CutSequenceList_01-04` (corrected 2026-12-02; first read as C1_1/C1_2 intro lists).
  Old camera cuts of 47's death. Low value.
- Old props in the scene trees: `Clothes_AsianBodyguard_Old` (C0_1, C1_4 `AsianBodyguard_Old`), `BombRemote
  Remote_old` (C1_2), `GiveInvitation_old()` (C1_4 script function). Low value.
- Flashbacks: 4 flashback scenes (1_4, 2_2, 3_1, 5_1); `FlashBack5_1.zip` carries the C2_2 flashback script (copy).
  The 9 loose Italian flashback waves (`Sounds/Italian/.../Flashbacks/_1_Boris01` ... `_9_Professor03`: Boris, Hong x2,
  Professor x3, Druglord x2, Frantz) suggest one flashback per target was planned; only 4 scenes exist. Low-Med.
- Every level's Pack.SPK lists the area zips of ALL levels (C0_1 knows `C1_4-Brothel.zip` etc.): editor
  catalogue, not hidden geometry. No unknown area names (no C6 / bonus / multiplayer area) appear in any of them.
- `C4_1 Level control : MAA IKKE KOMME HER !!!!` (Danish "must not get here") and `C1_3 MSG_1_3_CANCELMISSION` /
  `MeetingCancelled` / `RedDragonMemberHidden`: dev asserts / mission-fail states of shipped content, not cut.
- No C6 / C7 / bonus / multiplayer / test-map names exist in any C47 binary (`TreeTopC6_00` in C4_1 = a tree
  mesh). `DirectPlay.dll` ships, but HitmanDlc has no multiplayer strings. Kim Bo Kastekniv / Lee Hong poison path:
  nothing in the data (the poison soup path is shipped content; "Kastekniv" = Danish "throwing knife", no hits).

## C. Hitman 2: Silent Assassin (memory dump strings vs Scenes)
- Scenes C0-1, C0-2, C1-1, C2-1..4, C3-1, C3-2a, C3-2b, C3-3, C4-1..3, C5-1..3, C6-1..3, C7-1, C8-1: all
  missions have data. **`LevelControl32` exists next to `LevelControl32a` / `32b`**: mission 3-2 was first one
  level and later split into a/b. The class is a leftover; no data. High, not restorable.
- `RemoveDebugCommands`, `CHEAT:` strings (Megaforce, Nailgun, Bomb, Gravity, Slomo, "Hitman Ali"): the known
  shipped cheat set, not cut.

## D. Hitman: Contracts (exe strings vs Scenes)
- Scenes C00-1, C01-1, C01-2, C02-1, C03-1, C06-1, C06-2, C07-1, C08-1..4, C09-1; the exe's level-menu table lists
  exactly these. **C04 and C05 are skipped**: no strings, no data. The gap means chapters 4-5 were cut or renumbered.
  Low-Med, nothing to restore.
- Cheat menu (`ZWINDOW_CheatMenu`, `MSG_SHOWCHEATMENU`, `EnableCheats`, button-sequence codes) and `BonusWeapon`:
  shipped / known.

## E. Hitman: Blood Money (memory dump strings vs Scenes)
- Scenes M00-M06, M08-M13 + hideout. **No M07 folder, but the exe still has `ZHM3LevelControlM07`** (RTTI +
  ZBoxPrimitive class info, like Hideout and M00-M13). Other missions have strings such as `M08/M08_Premission`;
  M07 has none. A mission was cut after its level-control class was written;
  its data is gone. High, not restorable (no data).
- `DebugAnimPack`, `/_Special/CIA_Removed(_02)` text ids: debug leftovers.

## Not done / open
- Listen to the list-A sets and confirm in game (headless + script log) that none plays. Effort: small.
- Test the demo recorder (Top 5 #4) headless.
- Contracts / BM resource text (`.LOC`, pc_eng.str 1.8 GB) not scanned for cut mission titles.

# Restore plans (2026-12-02, part 2: script / data reading only, nothing run in game)

Source of truth for subtitles: `Setup/locale.zip` resources.xml (`<folder id=..>` per path part, `<resource id=..>`),
voice: `Sounds/Speech/English.idx/.bin` (rr_voice.py layout). Durations below are idx size / 11.1 KB/s (IMA ADPCM
22 kHz), so +-10%. Scratch readers (outside the repo): scratchpad `loc_dump.py PREFIX...` (subtitle + duration per id),
`refs.py LEVEL REGEX` (script lines in a level zip), `cut_tree.py` / `cut_snd.py` (SPK cutscene objects).

**New finding that changes the ranking: many "unused" sets carry the subtitle `RESOURCE DEPRECATED!`** (the voice
is still in English.bin). The developers retired those lines on purpose; restoring them needs our own transcription
of the audio (listen first) and a resources.xml text patch (the leehong_voice route already edits resources.xml).
Fully deprecated (low priority): C4_2 `Jaguar/1` (all 4), C1_4 `Lei/KilledMadame` (all 3), C1_4
`BasementGuard/Password` + `NoPassword` (all but one), C3_1 `Dentist/4` (all) and `Dentist/8` (3 of 4), C5_2
`Clone/1..3` (mostly), `Professor/5,6,8` 2H replies, C5_1 `Doctor/1,2` (first two lines), C2_1 `Dogs/1/4H`.

Restoration machinery (all already proven by shipped features): modified `.sdl` in the level zip + its entry removed
from `PSCR` (`tools/pscr.py`, SCRIPTS_RESEARCH.md); in-world speech `Dialog.SetActorA(ref); Dialog.SetActorB(0);
t = Dialog.ShowText(res); sleep(t); Dialog.RemoveText();` (rr_free_speech / rr_small_talk); level-wide turn taking
via scene float `RR_SpeechUntil`, subtitle ownership `RR_SubOwner`; `Dialog.OneLiner(res)` = 47's own voice-over
line, no actors needed (shipped use: C2_1 `HitmanStartDialog.sdl`, C3_1 `C3_1_IntroSequence.sdl`, C2_2 `Enemy.sdl`
combat call-outs with a 5 s scene-float cooldown `DialogTimeStamp`). Script size limit is raised (`script_size_limit`).

## P1. Mute C1_4 poison cutscene -> voiced (Value high, Effort low, Sure: high)
- Content: `C1_4/Dialogs_1/ZunPoisonCut/1/1L` (Lee Hong admires the soup, ~2.5 s) and `/2Z` (Tzun insists on tasting
  first because of the triad war, then chokes and tells his master to flee, ~11.5 s). Matches the cut sequence
  exactly (Tzun tastes, dies; Lee Hong runs to his HQ).
- Why it is mute: the cut sequence is pure animation. `CutScenes/C1_HongKong/C1_4_PoisonZun.zip` in C1_4's Pack.SPK
  = `CutSequenceList` (routines `ZLIST_CutSequenceList` + 36 `ZLIST_CutSequenceSound` entries: frame, SND id from the
  level sound bank, position ref) + `CutSequence1` (actors `Poison_Zun_Zun`, `TriadLeader`/`Poison_Zun_Triad`,
  `Hero`/`Poison_Zun_Hm`, bowl, Desert Eagle, blood vertanims). The sound entries are foley only; cut sequences have
  no speech channel. Same pattern as C5_1's `GiveDoteCut/1C` (CIA agent after the antidote; `CIAAgent.sdl`
  `AntidoteDialog` plays its cut sequence and then a normal dialog, the "Cut" line is never played).
- Trigger today: `C1_4_Zun.sdl` `DinnerCheck` (47 in `AsianWaiter_Yellow/Green` with `SoupBowl`) ->
  `state PlayCutSeq_PoisonZun`: `WaitForNifEvent(CutSequence_End, GeomObj.SendCommand_i(rCutSeq,
  "CutSequence_Start", r))`, then `SendCommand(rHong, "SpawnHQ")`, `C1_4_Alarm` to `rTargetList`, gun back to 47,
  Tzun -> `Killed`. Tzun.sdl is already rebuilt by `tzun_warnings` (so no new PSCR removal needed).
- Patch (in the tzun_warnings / leehong_voice builder, feature `poison_cut_voice`): replace the WaitForNifEvent with
  `GeomObj.SendCommand_i(rCutSeq, "CutSequence_Start", r);` then a timed script in the same state:
  sleep(t1); `SetActorA(rHong)`, ShowText(1L); sleep; RemoveText; `SetActorA(own ref)`, ShowText(2Z); then
  `while (!bRRCutEnd) sleep(0.1);` with a state-local `handleEvent { CutSequence_End: { bRRCutEnd = true; }
  UnknownEvent: { parentHandler(); } }` (state-local handlers exist in shipped code, e.g. C5_1 CIAAgent
  `ShowWayToElevator`). RemoveText on CutSequence_End in any case. Set `RR_SpeechUntil` so leehong_voice's escape
  shout (sent after SpawnHQ) waits for Tzun's line.
- Timing: the sound list's last frames are ~650; frame rate unknown. Measure first: log `System.GetTime()` at
  start / CutSequence_End in a test copy; pick t1 so 2Z's "tasting" part lands on the tasting animation. If the
  cutscene is shorter than ~14 s, trim with a second sleep or let RemoveText cut the tail.
- Risks: ShowText during a cut sequence camera (subtitle should draw; the dialog camera is not used since no
  Dialog.Enter). `SetActorA` on an actor the cutscene animates may start a talk animation over the cut animation
  (rr_free_speech saw talk loops on actor B) - if so, use `SetActorA(0)` and accept no lip movement. Missing the
  CutSequence_End event is impossible with the flag handler (events during sleep go to the state handler).
- Test: test copy (like `tools/test_dinner_copy.py`) that puts 47 at the table in waiter clothes with the SoupBowl and
  calls DinnerCheck; headless lockstep run, assert script log shows `RRSAY ...ZunPoisonCut/1/1L` then `/2Z`, both
  before CutSequence_End + 1 s, and Lee Hong's escape line after. Then one look in game for lip / anim conflicts.

## P2. 47's combat one-liners (Value medium, Effort low-medium, Sure: high that nothing plays them)
- Content: `AllLevels/Hitman/OnelineFight/1H-18H` (taunts while fighting, 1.3-3.2 s), `OnelineAfterFight/1H-22H`
  (quips after a kill, 1.3-4 s), `Shot/1H-6H`, `wound/1H-6H` (grunts, 0.4-0.8 s, subtitle "Arrghh!"). Tone is
  action-movie cheesy: ship as an option, default off (owner's call).
- No engine path: C47's gsc has `Dialog.OneLiner` but no script or DLL names these folders.
- Hooks (shared `Guard.sdl`, same builder pattern as rr_small_talk: every level's Guard.sdl and its includers):
  - Fight: `state AttackTarget()` already calls `OnAttackTargetPlaySound()` (guard's own "*Attack*" bark). Add
    `RRQuipFight()` there when `iRefTarget == iRefHitman`: 20-30 % chance, scene-float cooldown `RR_QuipNext`
    (45-90 s), not while `RR_SpeechUntil` is in the future, then `Dialog.OneLiner("AllLevels/Hitman/OnelineFight/" #
    n # "H")` (n = 1..18).
  - After fight: capture the shooter in Guard's handleEvent `SE_ProjectileHit` (event has `owner`; StdEvents.sdl) into
    a member, then parentHandler(); override `function OnDead()` (being.sdl `Dead` state calls it; empty in Being)
    -> if shooter == iRefHitman and the guard was attacking (iStatus == 1): sleep ~1 s, cooldown as above, OneLiner
    `OnelineAfterFight/n H` (1..22). Fibre-wire kills arrive with damage -1 (`Strangulated`): skip or allow, test both.
  - Shot / wound: guard's `HitObject` feedback (Guard.sdl `HitObject:` handler, `ev.iRefObject == iRefHitman`) ->
    OneLiner `Shot/n H`, 3-4 s cooldown. **Check first** whether 47 already grunts when hit (engine SoundInfo for the
    hero); if he does, skip these 12 lines.
- Risks: `OneLiner` shows a subtitle (fine for quips, noisy for grunts: maybe ShowText-free alternative needed, e.g.
  `TrackLinkObj.PlaySound` cannot reach speech ids). Script size (+~1 KB per guard script; limit raised). `&&` does
  not short-circuit: keep the `Dialog` call in a nested if. Must not fire during cutscenes / dialogs (check
  `DlgInProgress`).
- Test: headless, `god 1`, level with an alert guard group (C1_1 or C2_2); force a fight, log `RRSAY`; assert at most
  one quip per cooldown and that kill quips only follow 47's kills.

## P3. C2_1 Ivan: lines 2-5 + a shipped typo (Value medium-high, Effort low, Sure: high) - NEW, ranks above P4/P5
- Content: `Ivan/2` (laugh), `Ivan/3` (calls out "where is everybody", threatens to leave), `Ivan/4` (spots a dead
  body, wants out), `Ivan/5` (no money: the suitcase must turn up within 30 s or the deal is off). All have text.
- Script: C2_1 `Ivan.sdl`. `CompleteDeal` waits up to 60 s for 47 (`ObjectVisible`), else `LeaveDeal`;
  `CompleteDealWithHitman` -> dialog `Ivan/1`; `DialogEnd` takes `SuitcaseMoney` from 47 **or silently uses the
  level's own suitcase** when 47 has none; `SawDeadGangMember` (Spot_Body anim, `C2_1/Info/IvanSawDeadGangmember`,
  leaves) is **unreachable**: the ObjectVisible handler tests `if(!!bLookingAtBody && ...)` (double negation of a
  false flag), so Ivan never reacts to bodies. Almost certainly a typo for `!bLookingAtBody`.
- Patch: `Ivan/3` at the top of `CompleteDeal` when 47 is not visible (in-world ShowText; maybe shorten the 60 s wait
  to match "ten seconds" - owner's call); fix the `!!` and say `Ivan/4` after Spot_Body; in `DialogEnd`, if 47 has no
  `SuitcaseMoney`, say `Ivan/5`, wait up to 30 s for 47 to bring it, else LeaveDeal; `Ivan/2` laugh when he gets
  the case. Gameplay effect: bodies near the deal now cost the tracker; make the typo fix its own switch.
- Risks: fixing `!!` makes Ivan react to every non-Doberman body, including ones 47 left long before; restrict to
  `DutchGangmember` (the counter already exists). Check the PSCR entry really is this source (C1_4 round-trip was
  byte-identical, C2_1 not checked).
- Test: headless test copy: (a) kill a gang member in view of the deal spot -> `IvanSawDeadGangmember` info + line 4;
  (b) meet Ivan without the case -> line 5, then hand it over within 30 s -> deal completes.

## P4. C1_4 basement password scene (Value medium, Effort high, Sure: med) - downgraded
- Content: `BasementGuard/GuardShift/1A` (relief guard arrives and says the password, ~4 s) + `2B` (the other guard
  thanks him and leaves, ~4 s): full text. `Password/1RDM, 2H` and `NoPassword/1RDM, 2H, 3RDM`: subtitles
  deprecated (NoPassword/2H has mock-Chinese text: 47 bluffing?). Voice exists for all; listen before deciding.
- Place: C1_4's basement area is literally `C1_4-Basement.zip/C1-4_Basement_AltHQAccess` (+ Corridor01-05): an
  alternative route into Lee Hong's HQ. 18 Red Dragon guards are posted there (`Lists/ActionControlRedDragonBasement`
  lists `RedDragonMemberBsmtCorr03`, `..._sf_strg_BsmtStairs2`, `BsmtPtrl1/2`, `BsmtElShaft*`, ...), RDM = the
  speaker tag of the password lines. NoGo boxes `CheckInsideBoxes/NoGos/NoGoBasement1-3` exist.
- Plan: (1) shift change: a patrol RDM (`BsmtPtrl1`) walks to the `BsmtStairs2` post every few minutes, plays
  GuardShift 1A/2B in-world; if 47 is within ~8 m (hearing), set scene int `RR_KnowsBasementPassword`. (2) At the
  post: 47 in Red Dragon clothes within 3 m -> guard asks (Password/1RDM); known -> 47's reply (Password/2H), guard
  steps aside; unknown -> NoPassword set, then the existing trespass warning / `guard_escort` path. (3) Locale text
  for the deprecated lines from our own transcription.
- Risks: it makes the basement harder than shipped (RDM disguise currently walks through); deprecated text means the
  designers may have recorded lines that no longer fit; route timing with the CIA-escape (`FIXES` smith/CIA escape
  uses this stairwell). Effort: 2+ sessions. Recommend after P1-P3, and only if the audio is good.
- Test: headless: put 47 in RDM suit near the post; without the shift heard -> NoPassword + warning; after
  triggering the shift within 8 m -> Password lines and no warning.

## P5. Voiced conversations, set by set
| Set | Text? | Where it fits (script, state) | Patch | Effort | Value |
|---|---|---|---|---|---|
| C3_1 `Dentist/2, 3, 6` | yes (6 has one deprecated line, 3D) | `FritzFuchs.sdl` `DialogInit`: `iDialog` 1 sauna -> set 1, 2 restaurant -> 7, 3 casino -> 5. Sets 2, 3 are sauna/bath alternatives, 6 a casino one | pick randomly per location (`System.random()`): sauna 1/2/3, casino 5/6; leave 4 and 8 out | trivial | low-med (variety) |
| C5_1 `Doctor/1, 2` | partly (first 2 lines deprecated) | `ProfAss.sdl` `InitialDialog` plays `Doctor/3` (the old hardcoded text is still there, commented `Dialog31`). 1/2 are alternate takes with different endings (5D, 6H) | low value; at most splice 2/5D as a random variant ending | low | low |
| C5_2 `Professor/5, 6, 8` 1P | yes (2H deprecated) | `ScientistMonologues.sdl`: devs commented out "Professor/5/1P or 7/1P while he walks toward 47"; `Monologue()` steps by 2, so 47's even-numbered replies never play anyway. `Scientist.sdl` `CloneShowDown` already uses 4 and 7 | add 5, 6, 8 to the random pick in `CloneShowDown` (`upto` table) | trivial | low-med |
| C5_2 `Clone/4-7` (P orders, C replies) | yes; 1-3 mostly deprecated | `Scientist.sdl` `ReleaseClones` (cut sequence + `C5_2/Info/ReleaseClone`, then `MSG_CLONEACTIVATE`) | before each release: Professor line (ActorA = professor), clone reply (ActorA = clone ref from `iRefCloneArray`) in-world | low | medium (flavour for the finale) |
| C5_1 `SwatOfficer/ShowID 1-4, Walkie 1-3, Yell 1-3` | yes | C5_1 SWAT (`SwatControl` "ActivateSwats", from ProfAss `RunCutSequence`). ShowID = challenge a suspect, Walkie = radio description of 47, Yell = attack / kill confirm | Walkie on activation (one officer, in-world); ShowID when an officer sees 47 disguised within ~5 m (like patdowns: ask, then let go); Yell 1 on attack, 2 after 47 dies (HITMAN_DEAD), 3 while 47 hides | medium (C5_1 `SwatActivate.sdl` = `SwatActivator` handles `ActivateSwats`; officers are `SwatMember.sdl` `Swat extends SwatBase extends ArmedPerson`: hook there) | medium-high (C5_1 police get a voice) |
| C4_1 `Guard/1-4` (GA/GB pairs) | yes | C4_1 guard scripts; pairs of relaxed guards | offline: find guard pairs whose GuardPoints are < 5 m apart (c47spk), write pair names into a C4_1 builder; at idle, guard A (`GetObjectRef(partner)`) plays line 1 with ActorA = self, line 2 with ActorA = partner, RR_SpeechUntil turn taking | medium | medium |
| C4_1 `Guard/5/1G-12G` | yes (Spanish curses) | combat barks | add to C4_1 guards' `OnAttackTargetPlaySound` as an in-world line (25 %, scene cooldown, as C2_2 Enemy.sdl) | low | medium |
| C4_1 `Guard/6, 7` ("found the idol, back to the bridge") | yes | a soldier who finds a dropped idol | needs an idol-search state; skip unless C4_1 gets idol logic | high | low |
| C1_4 `Waiter/WaiterWaiter` (5 lines, 2 waiters: the American prisoner in the basement) | yes | C1_4 has exactly two waiters (`AsianWaiter_Yellow`, `AsianWaiter_Green`, `C1_4_Waiter.sdl`) | in their idle loop, when both are within 4 m and 47 does not yet know about the agent (scene int `HitmanKnowsOfCIA` == 0, set to 1 by `C1_4_Bartender.sdl`), play the 5 lines once | low | medium (hints at the CIA agent) |
| C1_4 `Bartender/Brothel1` | voice, no text entry | `C1_4_Bartender.sdl` uses Brothel3/4, CIAAgent1-3, ChitChat1/2 | listen; likely an early take of Brothel3/4 | - | low |
| C4_2 `Jaguar`, C1_4 `Lei/KilledMadame`, C2_1 `Dogs/1/4H` | deprecated | - | only after listening | - | low |

## Suggested order
1. P1 poison cutscene: one state in an already rebuilt script, high payoff, testable headless.
2. P3 Ivan (typo fix + 4 lines): small, real behaviour that was meant to ship.
3. P5 trivial ones together: Dentist variants, Professor 5/6/8, Clone orders, WaiterWaiter.
4. P5 SWAT voice for C5_1, C4_1 Spanish combat barks.
5. P2 combat one-liners (switch, default off), after the owner listens to a sample.
6. P4 basement password and C4_1 two-guard chats last (design work + transcription).

# Implemented (2026-12-02, part 3) - built offline, NOT run in game

| Feature (features.ini) | Code | State |
|---|---|---|
| `poison_cut_voice = yes` (C1_4, needs tzun_warnings) | `tools/rr_poison_cut.py`, build_mod after dinner_paths | offline build of C1_4 ok; Tzun's script patched, its PSCR entry dropped. Timing constants DELAY1 1.0 s / GAP 0.3 s are guesses |
| `hitman_oneliners = yes` (all levels, needs script_size_limit) | `tools/rr_hitman_oneliners.py`, build_mod after garrote_drag | offline builds of C0_1, C1_4, C4_1 ok; Guard.sdl hooked (AttackTarget -> OnelineFight 25 %, SE_ProjectileHit after inherited handler -> OnelineAfterFight 50 %, cooldown RR_QuipNext 40-80 s) |
| `ivan_lines = yes`, `ivan_body_reaction = yes` (C2_1) | `tools/rr_ivan.py`, build_mod before hitman_oneliners | offline build of C2_1 ok; lines 3 (empty deal spot), 4 (after Spot_Body), 5 (no case: waits 30 s, then takes the level's case as shipped), 2 (laugh leaving); typo `!!bLookingAtBody` fixed, limited to bodies named Dutch* once Ivan is at the deal |
| `dialog_variants = yes` (C3_1, C5_2) | `tools/rr_dialog_variants.py` | offline builds ok; dentist sauna chat 1/2/3 at random (FritzFuchs DialogInit), Professor's final-battle line 5/6/7/8 at random (Scientist FinalBattle, restores the devs' commented-out pick) |
| `clone_orders = yes` (C5_2) | `tools/rr_clone_orders.py` | offline build ok; Clone/4-7: Professor's order + clone's answer for the first four clones, between the scan-room door closing and MSG_CLONEACTIVATE (adds ~5-11 s before each of those clones moves) |
| `waiter_chat = yes` (C1_4) | `tools/rr_waiter_chat.py` | offline build ok; WaiterWaiter 1A-5A once, when the two waiters are within 4 m, 47 within 10 m and HitmanKnowsOfCIA is still 0 (poll between DoWork jobs) |
| `guard_curses = yes` (C4_1-C4_3) | `tools/rr_guard_curses.py` | offline build of C4_1 ok; Guard.sdl OnAttackTargetPlaySound: Colombian outfits (Clothes_Columbian*) say C4_1/Dialog/Guard/5/1-12G via Dialog.OneLiner instead of "*Attack*" (35 %, cooldown RR_CurseNext 8-16 s) |
| `guard_chat = yes` (C4_1, needs guard_small_talk) | `tools/rr_guard_chat.py` | offline build ok; Guard/1-4 (1GA + 2GB) once each: relaxed Colombian soldiers pair up at run time (scene ints RR_ChatSeek / RR_ChatSeekT, partner within 5 m, 47 within 15 m, 60-120 s gap), polled from small talk's hooks |
| `intro_lines = yes` (C1_1, C4_1) | `tools/rr_intro_lines.py` | offline builds ok; 47's arrival monologue (C1_1/Dialogs_1/Hitman/1/1H, C4_1/Dialog/Hitman/1/1H) via Dialog.OneLiner like C2_1/C3_1's intro scripts; hosted by a new start state RRIntro in C1_1 Pedestrian.sdl / C4_1_IndianChief.sdl (scene int RR_Intro: once) |
| `small_lines = yes` (C1_4, C3_1, C5_1) | `tools/rr_small_lines.py` | offline builds ok; Dialog.OneLiner at the written moment: 47's soup quip after the put-poison cut sequence (Chef), Lee Hong's food threat 20 s into dinner (once, 47 within 20 m, nobody else speaking), TerroristGuard/4 in GuardDoorAgain, CIA agent GiveDoteCut after the antidote cut sequence (dialog waits 4.5 s) |
| `dog_lines = yes` (C2_1, C2_2) | `tools/rr_dog_lines.py` | offline builds ok; GuardDog.sdl BiteHitman -> 47's Dogs/1/1H-3H via OneLiner (50 %, RR_DogNext 20-40 s) |
| `hitman_pain_voice = no` | same module, HitObject hook (Shot / wound, RR_PainNext 2-4 s) | off until someone checks whether 47 already grunts when hit |

Test-copy flags added to `tools/test_dinner_copy.py`: `--poison SECONDS` (Tzun plays the poison cut sequence that
long after sitting down) and `--quips` (one-liner chances = 1). Both checked offline on a scratch build.

## First run results (A2, tip 7bd6e30, 2026-12-02) and what changed (round 5)
PASS: dialog_variants, guard_curses, small_lines, dog_lines, attract_demos. FAIL, with the diagnosis:
- **Every failing script that has AI descends from Guard.sdl** (Tzun -> poison_cut + hitman_oneliners' ZunAttacks,
  Ivan -> ivan, the C1_4 door / alarm guards -> escort, free_speech, dinner, the C4_1 soldiers -> guard_chat). Lee Hong
  (ArmedPerson) and the waiters (Neutral) worked. So Guard.sdl most likely fails to compile at load (a failed script =
  no AI, and the compiler's errors come before the test's log capture, so the tests show "nothing happened", not an
  error). This branch's only Guard.sdl change in C1_4 / C2_1 is `hitman_oneliners` -> **now off by default**. I could
  not find the error by reading it (fields, natives and handler keywords all match shipped use). Also, the "local
  declarations only at the top of a block" rule in SCRIPTS_RESEARCH.md is wrong as stated: shipped Tzun has
  `int r = GeomObj.Ref();` after statements, and guard_curses passed with the same pattern.
- poison_cut: the "RRSAY 1L at 46 s" was **Lee Hong's small_lines line `LeeHong/1L`**: the test keyed lines by their
  last path part. Fixed (only ZunPoisonCut lines count). The cut itself never started (Tzun = Guard, see above).
- training_tips: Dialog.ShowText is voice-driven, so a text-only line shows an empty subtitle. Now MissionControl posts
  scene int `RR_TipShow = tip number * 2 (+1 = pad text)` and the training dummies (Dummy.sdl: actors that never
  die, idle loop) show it with `TrackLinkObj.DisplayInfo` (the HUD info box, the game's own info style). Prints
  `RRTIP <id> <code>` (MissionControl) and `RRTIPSHOW <id>K|P` (dummy). c47menu: tt_input_pad = LAST_PAD (the controller is merged).
- waiter_chat: `DialogScript.cpp:182 Unable to locate actor B` - **a resource's last letter names the dialog actor**
  (…A = actor A, …B = actor B; other letters such as H, L, Z, P need neither). B lines now set only actor B (A = 0),
  A lines only actor A: one actor per line, no talk loop. Same fix in guard_chat's `2GB`.
- intro_lines: the line printed 0.2 s into the level, before the test attaches the log. Now 2 s (the screen has
  faded in too); the test allows up to 12 s.

### Re-run, in this order (build/release from the branch first)
1. `python tools/re/compile_check.py C1_HongKong/C1_4.zip C2_RotterdamHarbor/C2_1.zip C4_ColombianRainForest/C4_1.zip --errors`
   - "MISSING n" + the compiler's lines tell exactly which script fails. Then once more with `hitman_oneliners = yes`
   in mod/features.ini: if Guard.sdl is only missing with it on, that is the bug (send me the error line).
2. Regressions with one-liners off: `test_escort.py`, `test_free_speech.py`, `test_dinner.py`, `test_leehong_voice.py`.
3. `test_poison_cut.py`, `test_ivan.py`, `test_guard_chat.py` (all Guard-derived), `test_waiter_chat.py` (actor fix),
   `test_intro_lines.py` (2 s), `test_training_tips.py` (DisplayInfo route; if RRTIP prints but RRTIPSHOW never does,
   the dummies' scripts don't run while 47 is far away).
4. `test_hitman_oneliners.py` only after 1. shows Guard.sdl compiling with the feature on.

### Round 6 (static, 2026-12-02)
- The features that failed the first run are now **off** in features.ini: poison_cut_voice, waiter_chat, ivan_lines,
  ivan_body_reaction, intro_lines, training_tips, guard_chat (and hitman_oneliners, already off). For the re-run,
  set the one under test to `yes` and rebuild. Playtest notes: cutcontent-playtest-notes.md.
- Poison cut trigger:
  - The patched state itself matches shipped syntax: state-level handleEvent as in C1_1_BlueLotusMember, and
    `parentHandler` exists.
  - In the test copy the cut can only start once Tzun is seated, and two things could stop him before that:
    (a) his script / Guard.sdl does not compile, so GoToDinner never reaches him;
    (b) the old `sleep(2)` after sitting down let the main handler switch him away first (CheckInsideEnter ->
    DinnerCheck -> AttackTarget, with 47 in his suit 2.5 m from the table).
  - The test copy now switches with no sleep, prints `RRTEST walk` (GoToDinner arrived) and `RRTEST poison` (seated),
    and test_poison_cut runs it with `--suit AsianWaiter_Green`, so Tzun's checks don't fire. The test now says which
    of the two it was.
- Fight music: prototype in c47menu fight_music.rs (feature `fight_music`, off). Design and route A (the DirectMusic
  mood stack) in fight-music.md.

## Tests to run (coordinator: needs a game slot; build/release first with build_mod.py)
1. `python tools/tests/test_poison_cut.py` - expects RRCUT start, RRSAY .../ZunPoisonCut/1/1L, .../2Z, RRCUT end
   in order, no script errors. **Read its output for the measured cut-sequence length and "2Z ends x s
   before/after"**; then tune `rr_poison_cut.DELAY1` / `GAP` (2Z is ~11.5 s; if the cut sequence is shorter, start
   1L at ~0.2 s and/or accept the HOLD tail). First risk to look at: a compile error (both new scripts were only
   syntax-checked by eye against the GSC rules in tools/re/SCRIPTS_RESEARCH.md - if a level loses its AI, run
   `tools/scratch/compile_member.py` on the changed script).
2. `python tools/tests/test_hitman_oneliners.py` - expects Tzun's ZunAttacks then one OnelineFight line, quips
   >= 40 s apart, no script errors; `--static` part checks every level's Guard.sdl and PSCR.
2b. `python tools/tests/test_ivan.py` - test copy sends Ivan straight to the deal; expects RRSAY C2_1/Dialog/Ivan/3/1I, no
   script errors. Playtest: meet Ivan without the case (line 5, 30 s wait), kill a gang member in his view at the deal
   (line 4 + HUD IvanSawDeadGangmember + he leaves: mission fails without the tracker - intended, switchable).
2c. `python tools/tests/test_dialog_variants.py` (dialog_variants + clone_orders) - static + loads C3_1 / C5_2 for 15 s each: no script errors (compile check).
2d. `python tools/tests/test_waiter_chat.py` - test copy opens the distance limits; expects 1A,2B,3A,4B,5A once, no errors.
2e. `python tools/tests/test_guard_curses.py` - static (C4 only) + C4_1 runs 40 s without script errors.
2f. `python tools/tests/test_guard_chat.py` - test copy opens the distances; expects Guard/1/1GA then 1/2GB, no errors.
2g. `python tools/tests/test_intro_lines.py` - loads C1_1 and C4_1: the line once within 5 s, no errors (if C1_1 is late, its
   pedestrians spawn later than load: move the host to C1_1_Limo.sdl, start state Wait).
2h. `python tools/tests/test_small_lines.py` - static + C1_4/C3_1/C5_1 run 15 s without script errors.
2i. `python tools/tests/test_dog_lines.py` - static + C2_1/C2_2 run 15 s without script errors.
2j. `python tools/tests/test_training_tips.py` - C0_1: Camera + Saves tips after the wake-up lines (also tells whether a
   text-only resource shows through Dialog.ShowText - if not, switch rr_training_tips to DisplayInfo from a character
   script). Then by hand with c47menu: [TrainingTips] Seen fills in, a second visit shows no tips. Rebuild c47menu.asi.
2k. `python tools/tests/test_attract_demos.py` - ships any recordings in mod/assets/demos (none yet: passes).
3. Regression: `tools/tests/test_dinner.py` (now skips 47's `AllLevels/Hitman/` quips in its turn-taking rule),
   `test_leehong_voice.py`, `test_free_speech.py`, `test_escort.py`.
4. Playtest (owner): (a) serve the soup - lines audible, subtitles, Lee Hong/Tzun don't get a talk loop over the
   cut animation; (b) fight guards in any level - does 47 quip, is it too often/cheesy; shoot an alerted guard dead
   and look for `RRQUIPKILL <owner> <hitman>` in the script log: if the two numbers differ, SE_ProjectileHit's
   `owner` is not 47's ref and the after-kill hook needs another source (e.g. ev.owner's parent).

Not implemented, needs listening first: **C5_1 SwatOfficer ShowID / Walkie / Yell**. The SWAT scripts (SwatBase.sdl /
SwatMember.sdl, ArmedPerson-based, not Guard) already play sound-bank barks `SwatContact`, `SwatCover`, `SwatFallback`,
`SwatManDown`, `SwatNeutralized` - those may be the very same recordings (Yell/2S "Threat neutralized" =
SwatNeutralized?). Listen to both before adding speech lines, or SWAT would say things twice.

## Left for the owner (needs listening or a decision)
- `AllLevels/Hitman/IntroSpeak/1` (29.5 s, 47's "I'm a killer" monologue, has subtitles, unused): where should it play -
  new game before C0_1 / C1_1, or the main menu? Then it is one `Dialog.OneLiner` (rr_intro_lines.py pattern).
- C1_4 basement password scene (plan P4): most lines' subtitles are deprecated - listen to
  `BasementGuard/Password`, `NoPassword` first.
- C5_1 SWAT speech: compare with the sound-bank barks (see above) before adding.
- Also unused, low value: `C1_4/Dialogs_1/Hitman/2/1H` ("Sshh!"), `C3_1/Dialog/Hitman/1/2H` ("Rest in peace"),
  C4_1 `Hitman/1/2H-5H` (voice without subtitle entries), `C3_1/Dialog/BellboyReceptionist/1` (2R has no voice).

## Part 4 (2026-12-02): the rest of the list - findings, why not built here
- **Mellow Fighting -> death music: not cheap.** The death jingle (c47menu death_music.rs) plays a WAV through winmm
  PlaySoundA; `Music/Romania/Mellow Fighting.sgt` is a DirectMusic segment (needs `Hospital Samples.dls` + style), so it
  cannot go down that path without rendering it to WAV first (needs DirectMusic: in game or a DirectMusic player, i.e.
  a game slot). In-engine route: HitmanDlc FUN_0fd07950 hard-codes each region's (dir, file, level, mood id) list on the
  music object (vfunc 0x10c); music changes come from in-level MusicControl objects (`_ZGEOM_MusicControl`,
  `MSG_CHANGEMUSIC`, `lDefaultMusicNr`), no script uses them. Adding the segment = patching one registration in
  HitmanDlc (e.g. a free mood id for Romania) + sending MSG_CHANGEMUSIC on death: dynamic RE + game testing. Cheapest real
  option: owner renders Mellow Fighting to a WAV (any DirectMusic player) and drops it in as Sounds/DeathJingle.wav.
- **Attract-mode demos: need recordings made in game.** `Intro.zip` (the main menu) has object `DemoModeControl`
  (`ZGEOM_DemoMode`, member -> StateIntro). HitmanDlc `_ZGEOM_DemoMode` (0x0fcc26d0) + FUN_0fcc3090: a playlist of 9
  (level, recording) pairs - C0_1 Demo1, C1_1 Demo1, C1_4 Demo4, C2_1 Demo1, C2_2 Demo2, C3_1 Demo1, C3_1_Laptop Demo2,
  C4_1 Demo1, C5_1 Demo1 (`<level dir>\DemoN.rec`; corrected 2026-12-02 from the strings); setting `lOnlyDemoLevels`
  swaps to a short list (C0_1, C3_1, C3_1 laptop);
  `lDemomodeActive`, `lDemomodeCounter` (next entry, wraps at 10) in the options store; input context
  `DemomodeControls` with `RecordDemo1-9` / `PlayDemo1-9` bound to VK_SHIFT + digit and VK_<digit>. No .rec ships, so
  the menu never starts a demo. To try (game slot): in a level press Shift+1, play ~1 min, press 1 -> check that
  `<level dir>\Demo1.rec` appears and plays back; if it does, record one per playlist slot and ship them (data only).
  Test idea: headless `tests/test_demo_record.py` - load C0_1, send Shift+1 via the key helper, advance 20 s, send 1,
  assert C0_Training\Demo1.rec exists and grows; then menu idle -> `lDemomodeActive` 1 and the level loads.
- **C5_1 Doctor/1, /2:** alternate takes of the Doctor/3 talk (ProfAss.sdl InitialDialog); their openers are
  deprecated subtitles and DialogRun plays one prefix straight through, so a variant = a hand-written RRSpeech
  sequence mixing sets. Low value: skipped.
- **C4_2 Jaguar/1 (4 x 47), C1_4 Lei/KilledMadame, BasementGuard Password/NoPassword:** every subtitle deprecated;
  needs listening + our own subtitle text (resources.xml, rr_voice.locale_xml pattern) before building.
- **C5_1 SWAT:** bark names (SwatContact/SwatCover/SwatFallback/SwatManDown/SwatNeutralized) exist only inside the
  precompiled SWAT scripts; their sound bank was not located offline, so whether the SwatOfficer speech is the same
  recording is still open (listen).
- `IntroSpeak/1` is really unused: cross-correlated with `Sounds/Speech/HitmanIntro.wav` (the 51.6 s intro track),
  no match (r = 0.02).

Owner checklist (needs listening / needs the game): tasks/notes/cutcontent-owner-checklist.md.

# Playtest 007 owner feedback: dialogue / cutscene lane (2026-12-02 night, static; offline builds of C1_2 / C1_4 / C4_3)
1. **Female guard used a male bark (C1_4).** Lee Hong's female bodyguards wear suit `AsianBodyguard_Female`. The
   small-talk outfit check (`sGuardDress.contains("Bodyguard")`) let them in. Sounds/Speech has no female guard set
   at all (only male GuardsChinese / Europeans / SouthAmerican). Fixed:
   - Small talk: a guard whose suit contains "Female" says nothing.
   - The trespass escort (rr_trespass): a female bodyguard warns with the HUD text and the gesture only.
   - Smith's curse: a female shooter never becomes the curser.
   rr_door_guard / rr_patdown speak through named male characters (door guard, pimp): unchanged.
2. **Mouths in ambient dialogue (findings + prototype `talk_anims`, off).**
   - Faces are morph targets on the Head mesh. Skeleton_NN.mor keys, per body animation, the weights of Blink,
     Happy, Rage, pain, Stern, Talk01-03 and others. The mouth shapes come with UB_Talking01-04.
   - There is no lip sync and no phoneme data in Glacier 1.
   - Dialog.ShowText starts the talk loop (actor vfunc 0x6f4) only when both dialog actors are set (gsc.dll
     0xfbf2f89). Our in-world lines set only the speaker (two actors left a loop running on 47), so the mouth stays
     still.
   - Prototype (tools/rr_talk_anims.py): `TrackLinkObj.PlayAnim("UB_Talking0N")` before each of our ShowText lines
     spoken by the script's own character. It skips 47's lines and OneLiners hosted for someone else, B-actor lines
     and the poison cut.
   - Risks: the animation lasts ~2-3 s (longer lines finish with a still mouth), and it may drop a raised gun for its
     length.
3. **Smith's "Damn you!" too late (C1_4).** It came only when RR_SmithRef went to 0, ~100 s later, when he vanished
   round the far corner. The fix:
   - rr_smith_escape sets scene int RR_SmithOut = 1 (prints `RRSMITH out`) on the restaurant's front steps.
   - The last (male) shooter stops shooting then and curses at once, only once per escape (RR_SmithCursed).
   - While RRShootSmith runs, gunfire (Msg_Sound) only counts if 47 himself is in view. Before, other guards' shots at
     Smith could send the shooter off to investigate, so the curse never came. That cause is a guess.
   - test_smith_escape now asks for the curse within 6 s of `RRSMITH out`.
4. **C1_2 bomb-placing cutscene.**
   - It already cannot be skipped: PlaceBomb (and CarArrival) ship with MustFinish = 1, unchanged in our build.
   - What made it look skippable: c47menu's "Esc to skip" prompt appeared in every cut sequence. skip_hint.rs now
     reads MustFinish at [seq+0x5e], the byte HitmanDlc 0xfe13820 checks before honouring DropCutSequence, and shows
     no prompt in must-finish sequences.
   - **Can 47 be detected during it?** Yes, decided when the bomb is placed (C1_2_MissionControl MSG_PLACEITEM sends
     PlaceBomb):
     - The car guard (C1_2_BlueLotusMember) attacks after a wait if 47 is NOT wearing `LimoDriver`, wherever he is,
       with no sight check.
     - The limo driver (if still around) attacks if 47 is within 8 m.
     - The negotiator heads for the car early either way.
     - In the driver's suit, with the driver gone, nobody reacts.
   - **Detonator in hand:** the BombCarIgnition model is 49 cm long and was mounted across the grip (z -45..4 in the
     hand frame, where every other small item is centred). Feature `detonator_grip` (rr_detonator_grip.py) gives it
     its own transform, along the grip's forward axis like a pistol barrel, centred across. Not seen in game.
5. **C4_3 drug lord's taunts.**
   - DrugLord.sdl's Mocking state (when 47 shoots him inside the mansion) played `C4_3/Druglord/2..10/` through
     DialogRun, the dialog camera.
   - Feature `druglord_taunts`: rr_free_speech's in-world RRSpeech instead. He mocks, then takes cover, as after
     DialogRun.
   - Unchanged: his opening line as 47 enters (HitmanEnter, Dialog.Enter), and his invulnerability while mocking
     (bDialogMode, stock).
   - Side find: `DialogPostfixB = "vaekH"`, so 47's replies (…/2H) never play, in stock either.

Tests to run (game slot):
- test_playtest007_lines.py (static, build/release) - PASS on the offline builds.
- test_smith_escape.py (curse within 6 s of RRSMITH out).
- test_skip_smith_cutscene.py, with `c47menu_cutscene_must()` = 0 there (the prompt still shows for skippable ones).
- Screenshots: 47 holding the C1_2 detonator (idle, walking); C4_3 shoot the drug lord inside (lines play, no camera
  cut); with talk_anims on, a C1_4 door guard warning (mouth / gun pose).

## Ideas inbox 2026-12-03: Tzun's golden Deagle, bonus jungle note

- **Tzun's golden Deagle:** new switch `tzun_golden_deagle`, default off until seen in game. The existing `tzun_deagle`
  (Tzun's `Weapon` is the Deagle item, verified booting) is unchanged and is still required.
  - Tzun is in C1_4. His gameplay gun is `Items/GunDeserteagle`; with `tzun_deagle` his Ground `Weapon` points at it.
  - The poison cut sequence (C1_4_PoisonZun, where he draws on 47) has its own mesh copies `MatPos_DesertEagle` and
    `MatPos_DesertEagle_Slide`, so both places are re-meshed.
  - The owner's `Golden Deagle.glb` and `Golden Deagle Slide.glb` (source-art HiRes/Desert Eagle, copied to
    mod/assets/models) sit in the stock Deagle's frame: within 0.15 cm after glTF's flipped z. So `c47_glb.apply`
    goes straight onto the 5 objects (base, slide, slide MatPos x2), like the Silverballer.
  - It only applies to C1_4's Deagle item, so the gun 47 picks up from Tzun is golden too. The inventory icon stays
    stock.
  - Test: `tools/tests/test_tzun_golden_deagle.py --level BUILT_C1_4.zip`. It passes on an offline C1_4 build with
    the switch forced on (712 / 208 verts, golden textures in Pack.PAL).
  - Not seen in game: screenshot Tzun holding it, draw / fire / slide, and the poison cutscene. The poison
    cutscene still doesn't start in test copies (round 6 diagnosis).
- **Bonus jungle mission:** feasibility note in `tasks/notes/bonus-jungle.md`.

## In-game re-run 2026-12-03 (merge of main + branch)

Final run on the default build (`run_all.py`, 22 tests): **22 of 22 pass**. test_dinner and test_leehong_voice
failed on the laptop and passed alone here. `compile_check.py all`: every level's scripts compile.

Back on by default (each passed its in-game test): poison_cut_voice, waiter_chat, ivan_lines, ivan_body_reaction,
intro_lines, training_tips, guard_chat, hitman_oneliners, tzun_golden_deagle. Still off: fight_music (passes; off
until the owner has heard it over the level music), talk_anims.

What the re-run found and fixed:
- **"Unable to locate actor A/B"** (DialogScript.cpp:154 / 182): the engine logs it when our one-actor in-world
  lines call `Dialog.SetActorA(0)` / `SetActorB(0)` (by design: no talk loop), before the line plays. Harmless.
  The six tests that counted it as a script error now ignore that one message (free_speech / escort already did).
- **poison_cut:** the cut sequence started, but neither line played. **An actor in a running cut sequence has his
  script frozen.** Tzun's sleep(1.0) returned only when the 27.1 s cut sequence ended, so both lines were skipped.
  Now Tzun raises scene int RR_PoisonCut. A relaxed guard (RRPoisonPoll at small talk's RRBarkPoll hooks) claims
  RR_PoisonHost, re-checks the claim and says 1L at 1 s, then 2Z, in-world (rr_poison_cut.patch_guards; build_mod
  wires it after guard_chat). Test: 1L, 2Z, then the cut end, in order.
- **guard_chat:** two soldiers answered one advertiser in the same frame and both said line 1. Now the answerer only
  nominates himself (RR_ChatReply), and the advertiser starts the exchange with whoever answered last. The test
  judges the first complete exchange: the first one can start before the log is attached.
- **intro_lines:** the line plays (the engine's own `OneLiner:` log entry was there), but `System.print` only reaches
  the log once capture_log has turned script printing on, and the level can already be past 2 s by then. The test
  now uses a test copy with an 8 s delay. Shipped timing unchanged.
- **ivan:** the "typo fixed" check belongs to ivan_body_reaction (skipped when that is off). The drive marker prints
  before the log is attached, so an Ivan line now counts as proof of the drive.
- **fight_music:** works. StopSecs counts wall-clock time, and the test now waits on the wall clock: lockstep game
  time runs faster. build_mod finds music-preview/ in the main checkout from a worktree.
- **golden Deagle in game:** test_tzun_golden_deagle runs test_glb_import.part3 (new `item` / `fp_keys` arguments):
  47 takes the Deagle and fires 3 shots in first person (F1). Screenshots in test-results/golden_deagle/ show it gold,
  with the muzzle flash at the barrel and the shell ejected. Not seen yet: Tzun holding it, or the poison cutscene.
