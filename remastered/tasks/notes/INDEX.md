# Index of tasks/notes (built 2026-12-24 on branch a3-notes, from swarm-next 5e5e1d9c)

One row per note (334 files: every .md / .txt here and in nightly/ and side-sessions/; this file not counted).
**Date** = the last git commit of the note, except side-sessions/ (copied in bulk from the old account on 12-23): there it
is the newest date in the note's own text, or "copied 12-23" when the text has none.
**Status:** "current" = still a fair description (with "(history)" when it records finished work nobody needs to act
on); "replaced by X" = a later note, a merged fix or the note itself closes it; "unsure (why)" = could not settle it
cheaply. A status here never changes a note: the notes themselves were not edited.
Counts: current 277 (of them "(history)" 77), replaced 26, unsure 31.

## Read these first (new helper)
1. `AGENTS.md` (project rules) and, for account-3 helpers, the rules file in your brief.
2. `tasks/HANDOVER.md` (2026-12-24 00:00): the newest handover; the account switch, who does what, the lane table.
3. `tasks/notes/coordinator-1223.md`: the coordinator's state before the switch (HANDOVER.md points to it).
4. `tasks/QUEUE.md` (ready work, claim first) and the end of `tasks/PROGRESS.md`.
5. `tasks/notes/cli-worker.md`: how the CLI worker lane runs (its open-jobs table is partly out of date, see below).
6. `tasks/notes/ready-jobs-1224.md` and `tasks/notes/review-1224.md`: the newest job list and the newest review.
7. `tasks/notes/owner-decisions-1224.md`: the questions only the owner can answer.
8. `tasks/BRIEF_TEMPLATE.md` if you write a brief for someone else.

## Contradictions found
Newer wins unless the code says otherwise. "Code" = what swarm-next 5e5e1d9c has.

1. **Third person during pickups.** fp-third-person.md (12-02): pickups switch to third person, done. fp-look.md (12-06):
   owner 015 asked for no third person, default 0. Code: `FirstPersonThirdPerson` default 0 (c47menu lib.rs, build_mod.py).
   fp-look.md is right.
2. **Saved ragdoll poses.** saves-playtest-checklist.md (12-05): "SavesRagdollPose is off". saves-solid.md (12-08/09):
   on by default. Code: `SavesRagdollPose=1` (saves.rs, build_mod.py). saves-solid.md is right. (The separate delayed
   ragdoll, LAY_RAGDOLL, is off as saves-dead.md says; both agree with checkpoint.rs.)
3. **The load lock off-by-one.** crouch-fix.md (12-22): "found, NOT fixed". sw-saves.md (12-22, Q20): fixed. Code:
   load_lock.rs reads the bridge with a signed difference (LockBridgeFix). sw-saves.md is right.
4. **Main-menu load route.** saves-fix.md (12-23 morning): "starts the profile's highlighted mission (NOT fixed)".
   menu-route.md (12-23): fixed; branch menu-route is merged into main. menu-route.md is newer.
5. **"Show mission status (F2)" key row.** keybinds.md (12-22): kept, open question. a3-keysrow.md (12-23): hidden while
   the camera mode row is on. Code: native_keys.rs hides ShowStatus. a3-keysrow.md is right.
6. **Fast forward key.** ui.md (12-02): fast forward is Left Alt. jump-key.md / q59-keys.md (12-23/24): Left Alt is Jump,
   fast forward is the middle mouse button. Code: lib.rs FastForwardKey default 0x04 (middle), jump.rs JumpKey 0xa4. The
   newer notes are right.
7. **NPC collision on or off.** npc-collision.md and fixes-audit-1219.md: prototype, default OFF. owner-decisions-1224.md
   and playtest-next-history.txt (155): on since playtest 039. Code: mod/features.ini `npc_collision = yes`. The newer
   notes are right; npc-collision.md's status section is out of date (it says so about its own first sentence).
8. **WSL.** linux-cloud.md (12-23): "WSL isn't installed, nothing has run". linux-wine.md (12-24): WSL installed, the game
   runs under Wine, 60-test sample. linux-wine.md is newer (and its branch is merged).
9. **Jungle fog colour.** fog-grade.md (12-17): bake a greener jungle fog into C4 levels. fog-grade-ao.md (12-17, later):
   fog follows the grade at run time; rr_fog_colour.py no longer bakes the green. fog-grade-ao.md is the later one; code
   not checked beyond its own statement.
10. **Minigun vanishing in C1_4.** minigun-c14.md (12-23): still open, ideas not tried. minigun-jade-1224.md (12-24): cause
    proven (zeroed hand bone matrix), cured by the merged armory fix c062c907. minigun-jade-1224.md is newer.
11. **Jade Figurine crash (J22).** a3-jadecrash.md (12-23): cause inferred from a missing "r" field-type row.
    minigun-jade-1224.md (12-24): mechanism proven, still not reproduced and not fixed. Not a reversal, but read the newer one.
12. **Playtest 018 exit crash (+0x9f710).** crash-018-exit.md (12-08): cause unknown, no fix. sw-crash-c22.md (12-22): the
    same teardown address in 041; GeomGuard prevents the crash (merged 46232bc8, QUEUE Q27 done). q44-geom-root.md /
    a3-q44.md: who garbles the block is still open. The crash is guarded; its root cause is still unknown.
13. **H2 ragdolls.** re-h2-bodies.md (12-04) says H2 has no character ragdoll; re-h2-ragdoll.md (same day, ReVa + game)
    says it does, and re-h2-bodies.md's own header says it was corrected. re-h2-ragdoll.md is right.
14. **Lightmaps.** graphics-research.md (12-02) said in places that the renderer has no lightmaps; re-lighting.md (12-02)
    shows it does (Ghidra missed register-held GL pointers). graphics-research.md now carries an inline CORRECTED mark.
15. **Font streaks.** fixes-audit-1219.md lists FIXES ~250 / 340 / 359 as OPEN; font-streaks-1219.md (same day) shows all
    were fixed by 6e3c065 (MSAA off for HUD / menus / laptop). font-streaks-1219.md is right.
16. **Stun gun.** ready-jobs-1224.md (12-24, read on main a6725e7b): "no stungun.rs". cli-worker.md: J24 "not started".
    stungun-1224.md (12-24): built; plugins/c47menu/src/stungun.rs exists on swarm-next (branch merged into swarm-next, not
    into main). Both older statements were right for main at the time; swarm-next has it.
17. **Silverballer SD preview (J23c).** cli-worker.md: "shoot the two variants next". a3-sbpreview.md (12-24): both shot,
    no difference, it is the texture's brightness. a3-sbpreview.md is newer.
18. **C1_3 bot branch.** c1_3-bot-handover.md: play-c13 "not pushed, not merged". git: play-c13 is an ancestor of main.
    QUEUE still shows Q19 claimed ([>]). The handover's merge line is out of date; whether the bot's open steps (Enter)
    were finished was not checked.
19. **Q50 game over screen.** death-1224.md: merged into main 12-23 (dd1ec0a4) and "QUEUE.md still says claimed". QUEUE
    still shows `[>] Q50`. Matches: QUEUE (not a note) is the stale one.
20. **"C5_1 loads 47 dead at y -999883".** soak-playthrough.md (12-09) lists it as a real C5_1 respawn bug for the saves
    session. saves-c5_1-load.md (12-21) shows the 12-21 nightly's "C5_1" job actually played C1_1 (47 run over by the
    limo), so not a saves bug. Unsure whether the 12-09 soak runs had the same cause: they are different runs.
21. **Derringer shot sound.** audio-009.md (12-03) builds the Derringer shot from Hitman 2's Colt Python; offswitch-audit.md
    (12-20) calls `derringer_python_shot` superseded and features.ini has it off (the Derringer uses a pitched-up Beretta shot).
    offswitch-audit.md is newer and matches the switch.
22. **Pistol slides.** fp-re.md's baked-slide fix (bake_pistol_slides) doubled the slide in playtest 035; pistol-slides.md
    (12-17) replaced it and features.ini has `bake_pistol_slides = no`. fp-re.md itself points to pistol-slides.md.
23. **a3-sound status.** a3-sound.md: "NOT yet run" (12-23 WIP). coordinator-1223.md: merged a3-sound, proven (snapshot
    stall 73 -> 11 ms). The coordinator note is newer.

Not contradictions, but easy to misread: `mod/features.ini` keeps `suspicion = no` while the notes say suspicion is on in
every playtest: the playtest preset turns it on (offswitch-audit.md). Several notes name FIXES.md line numbers: those
have moved since (fixes-triage-*.md, ready-jobs-1224.md say which commit they used).

## Saves (24)

| file | subject | date | status |
|---|---|---|---|
| hotel-doors-1224.md | doors in a save: the hotel (C3_1) | 2026-12-24 | current |
| menu-route.md | main-menu load reached only the current mission | 2026-12-23 | current (fixed) |
| playtest030-load-death-saves.md | playtest 030: load screens, death, saves | 2026-12-15 | current (history) |
| q58-saves.md | Q58 save / load tests, saves.rs audit items | 2026-12-24 | current |
| q8-thumb.md | save thumbnail without a full readback (design) | 2026-12-23 | current (design only, not coded; q58-saves.md 12-24: not measured) |
| save-scripted-moments.md | scripted moments a load must keep | 2026-12-15 | current |
| saves-browser.md | main menu save browser, permanent saves | 2026-12-23 | current |
| saves-c5_1-load.md | "C5_1 loads 47 dead" was C1_1's limo | 2026-12-21 | current |
| saves-c5_1-soak-checks.md | C5_1 soak: living where saved, dragged body | 2026-12-21 | current |
| saves-dead.md | saves-dead / drag / fix020 sessions | 2026-12-08 | current (history) |
| saves-design-v2.md | saves v2 whole-state design | 2026-12-06 | current (design history) |
| saves-fail.md | failed loads end cleanly, quicksave after load | 2026-12-22 | current |
| saves-fix.md | coordinator review of the saves menu | 2026-12-23 | current (its "NOT fixed" main-menu route item was fixed in menu-route.md) |
| saves-handoff.md | saves lane handoff 12-04 .. 12-12 | 2026-12-12 | unsure (open list from 12-04..12-12; many items fixed since in saves-solid.md, sw-saves.md, q58-saves.md) |
| saves-menu.md | quicksaves pile up (Q51), load from menu (Q52) | 2026-12-23 | current |
| saves-messy-respawn-1219.md | messy soak + respawn flake | 2026-12-20 | current |
| saves-patrol-facing.md | patrols face backwards after a load | 2026-12-22 | current |
| saves-playtest-checklist.md | saves checklist for the owner (12-05) | 2026-12-05 | replaced by saves-solid.md (ragdoll poses are now on by default) and the later playtest lists |
| saves-research.md | what a load must roll back: research | 2026-12-03 | current (research) |
| saves-solid.md | saves remember everything (milestones) | 2026-12-09 | current (history) |
| saves.md | saves session notes 12-01 .. 12-06 | 2026-12-06 | current (history) |
| side-sessions/menu-hang-uzis.md | Uzi duplicate repro after a load | 2026-12-02 | current (history) |
| side-sessions/saves.md | saves session interfaces (v1) | 2026-12-03 | replaced by saves.md and saves-handoff.md |
| sw-saves.md | Q26 / Q18 / Q20 / Q38 saves fixes | 2026-12-23 | current |

## Crashes (15)

| file | subject | date | status |
|---|---|---|---|
| a3-jadecrash.md | Jade Figurine crash J22, first analysis | 2026-12-23 | replaced by minigun-jade-1224.md (mechanism proven 12-24; still no fix) |
| a3-q44.md | GeomGuard lines in the session log (Q44) | 2026-12-24 | current |
| a3-wine-saves.md | game died around save / load on Wine: hints.rs scan | 2026-12-24 | current |
| crash-018-exit.md | playtest 018 crash on exit (+0x9f710) | 2026-12-08 | replaced by sw-crash-c22.md (GeomGuard) + q44-geom-root.md / a3-q44.md (root cause still open) |
| crash-c4-1-laptop.md | C4_1 laptop push crash (032) | 2026-12-17 | current (fixed) |
| crashes.md | laptop stack overflow (017) and a second crash | 2026-12-06 | current (history) |
| exit-vs-crash.md | exit vs crash at session end (IsBadReadPtr) | 2026-12-21 | current |
| minigun-jade-1224.md | minigun vanishing cause, Jade Figurine crash mechanism | 2026-12-24 | current |
| ptr-audit-1224.md | pointer and buffer audit of the plugins | 2026-12-24 | current |
| q28-startup-race.md | game would not start after a crash (041) | 2026-12-22 | current |
| q44-geom-root.md | what garbles a geom's extension (Q44) | 2026-12-23 | current (cause still open) |
| side-sessions/crash-018-exit.md | 018 crash first findings (old-account copy) | 2026-12-07 | replaced by crash-018-exit.md, which is in turn replaced by sw-crash-c22.md |
| side-sessions/crashes.md | crashes lane handover | copied 12-23 | replaced by crashes.md |
| startup-1224.md | "Unable to switch to fullscreen" at first start | 2026-12-24 | current |
| sw-crash-c22.md | C2_2 crash after a dog kills 47 (Q27) | 2026-12-22 | current |

## AI / guards (23)

| file | subject | date | status |
|---|---|---|---|
| agent-a54c325dbab7ca3df.md | body_blame cooldown + its test | 2026-12-21 | current (history) |
| agent-a967dc7d5d353638f.md | hunt run-stop-run: pathfinder wait tries (no gain) | 2026-12-19 | current (history; ready-jobs-1224.md job 7 reopens the subject) |
| agent-ac2f4eaa7aae893fe.md | guard snapped through a pole (npc_collide) | 2026-12-19 | current (history) |
| ai-fix.md | fixes from the AI / detection bug hunt | 2026-12-22 | current |
| alert.md | alert levels + blown-disguise memory (off) | 2026-12-02 | unsure (compile-checked 12-02, never run; alert_levels still off) |
| c5-swat.md | C5_1 SWAT fair search + ID checks (Q57) | 2026-12-23 | current |
| detection-tuning.md | detection numbers (detection_tuning) | 2026-12-03 | unsure (12-03 numbers; later suspicion work in suspicion-port-plan.md, detection-warning.md, sw-jungle.md) |
| detection-warning.md | detection warning, distance curve, camo | 2026-12-18 | current |
| disarm-pickup.md | disarm by shooting, weapon pickup AI | 2026-12-10 | current |
| guards-1224.md | C4_1: partner waits for a dead man, guard only dodges | 2026-12-24 | current |
| gun-storage-proposal.md | gun storage spots (not applied) | 2026-12-07 | unsure (never applied; Secure=0 shipped per fixes-triage-4.md) |
| hunt-ai.md | hunting AI (hunt_ai) | 2026-12-24 | current |
| jungle-radio-plan.md | owner ideas queue after 035 | 2026-12-17 | replaced by detection-warning.md + jungle-radio.md (both items built) |
| jungle-radio.md | jungle radio (C4 levels) | 2026-12-18 | current |
| jungle-suit-hostile.md | jungle suit hostile on sight | 2026-12-17 | current |
| noise.md | noise by stance, heard sounds -> suspicion (off) | 2026-12-02 | unsure (compile-checked 12-02; noise_stance still off; its tests not run per one-investigator.md) |
| notoriety.md | notoriety carry-over, witness reports | 2026-12-20 | unsure (compile-checked 12-02, never run; notoriety still off) |
| npc-collision.md | guards walk through walls: research + prototype | 2026-12-24 | unsure (says npc_collision default OFF; features.ini now has it on; walls-water-1224.md is newer) |
| one-investigator.md | one investigator per thrown-item sound | 2026-12-19 | current |
| side-sessions/disarm.md | disarm lane handover | 2026-12-06 | replaced by disarm-pickup.md |
| suspicion-port-plan.md | Blood Money suspicion model -> C47 | 2026-12-15 | current |
| sw-jungle.md | jungle detection range, guard behind a root | 2026-12-22 | current |
| walls-water-1224.md | guards through walls (042), guns on water | 2026-12-24 | current |

## Menus / HUD / controls (37)

| file | subject | date | status |
|---|---|---|---|
| a2-deathspace.md | death screen "press space to continue" (031) | 2026-12-16 | current (history) |
| a2-laptop.md | laptop map pan / zoom (021) | 2026-12-10 | current (history) |
| a3-keysrow.md | hide the "Show mission status (F2)" key row (J27) | 2026-12-23 | current |
| a3-laptopkey.md | I key opens the in-mission laptop (J23) | 2026-12-23 | current (opening in a real game still needs the owner's eyes) |
| alttab.md | Alt-Tab / Windows key mouse focus (013) | 2026-12-05 | current (history) |
| badass-rating.md | Badass Assassin rating + gunplay stats | 2026-12-11 | current |
| controller-and-ammo.md | controller fixes, pad camera, shop [FILL] | 2026-12-16 | current |
| death-1224.md | death in 042, Q50 follow-up, stale death tests | 2026-12-24 | current |
| focus.md | slow-mo bar -> "Focus", refills, regen | 2026-12-23 | current |
| font-fixes.md | ZTTFont glyph fixes (019) | 2026-12-08 | current |
| font-streaks-1219.md | font streaks: one cause (MSAA) | 2026-12-19 | current |
| gameover.md | Q50 game over screen | 2026-12-23 | current (QUEUE still shows Q50 claimed; death-1224.md says merged) |
| keybinds.md | native key list, WASD / IOI presets (Q54) | 2026-12-22 | current (its ShowStatus open question was answered by a3-keysrow.md) |
| load-speed.md | load speed lane | 2026-12-08 | current (history) |
| menu-hud-small-1219.md | stats column over the slow-mo label etc. | 2026-12-19 | current |
| menus-fix.md | fixes from the menus bug hunt | 2026-12-22 | current |
| native-keys.md | mod keys inside the game's key list | 2026-12-19 | current (keybinds.md continues it) |
| pad-sticks.md | controller sticks (032) | 2026-12-17 | current |
| profiles.md | player profiles (off) | 2026-12-02 | unsure (compile-checked 12-02; profiles still off) |
| pt018-fixes.md | playtest 018 items (waiter chat, quick keys) | 2026-12-07 | current (history) |
| q47-arrows.md | detection arrows aim at the watcher (Q47) | 2026-12-23 | current |
| q7-menu-pointer.md | menu pointer: no full scans (Q7) | 2026-12-23 | current |
| rating.md | rating session notes | 2026-12-06 | current (history) |
| second-wind.md | Second Wind + midair trophy | 2026-12-03 | current |
| side-sessions/badass-rating.md | badass-rating (old-account copy) | 2026-12-09 | replaced by badass-rating.md (same text, longer) |
| side-sessions/laptop-finish.md | laptop Back / Power buttons | copied 12-23 | current (history) |
| side-sessions/menus-gfx-004.md | playtest 004 UI list handover | 2026-12-01 | current (history) |
| side-sessions/menus-gfx.md | playtest 003 items / laptop handover | copied 12-23 | current (history) |
| side-sessions/ui-native-pause.md | ui-native: rating in the pause menu | 2026-12-07 | current (history) |
| side-sessions/widescreen-load-laptop.md | widescreen loading + laptop screens (proposal) | 2026-12-10 | unsure (proposal, no code; no later note found) |
| sw-rating.md | slow-mo level tag (Q21), take-clothes lock (Q14) | 2026-12-23 | current |
| ui-3.md | playtest 006 UI items | 2026-12-02 | current (history) |
| ui-4.md | playtest 007 UI items | 2026-12-06 | current (history) |
| ui-native.md | screens from the game's own GUI objects | 2026-12-06 | current |
| ui.md | UI / menus / camera session notes | 2026-12-02 | unsure (12-02; says fast forward is Left Alt, which jump-key.md changed to the middle button) |
| vertical-bars.md | vertical slow-mo + suspicion bars | 2026-12-19 | current |
| worktree-agent-a160450144d1c0431.md | playtest 030 menus / HUD lane | 2026-12-15 | current (history) |

## Graphics (21)

| file | subject | date | status |
|---|---|---|---|
| a2-crt.md | CRT filter setting ([Post] CRT) | 2026-12-10 | current |
| a2-grade.md | colour grade debug keys F7 / F8 | 2026-12-10 | current |
| bandana-theatre-1219.md | bandana blood, C5_1 theatre texture | 2026-12-24 | current |
| char-poly.md | character polygon count spike, smooth_head | 2026-12-05 | current (history) |
| color-grade.md | per-country colour grades | 2026-12-06 | current |
| fog-grade-ao.md | fog follows the grade, AO shimmer (034) | 2026-12-17 | current |
| fog-grade.md | fog colour per level, grade above 100 % (032) | 2026-12-17 | replaced by fog-grade-ao.md (jungle fog no longer baked green; it follows the grade at run time) |
| gfx-fix.md | fixes from the graphics bug hunt | 2026-12-22 | current |
| graphics-playtest-notes.md | opt-in graphics features, how to try them | 2026-12-03 | unsure (12-02 list; several of these switches were later removed or changed, see offswitch-audit.md) |
| graphics-research.md | graphics roadmap research | 2026-12-03 | current (its no-lightmap passages carry an inline CORRECTED mark pointing to re-lighting.md) |
| graphics-test-queue.md | graphics test queue + first results | 2026-12-06 | current (history) |
| graphics.md | graphics session notes (c47gfx) | 2026-12-06 | current (history) |
| model-fidelity-tool.md | character model fidelity tools (c47skin) | 2026-12-05 | current (history) |
| perf-c4-1.md | C4_1 jitter is ours; perf readout | 2026-12-20 | current |
| q33-lod-fade.md | smoother LOD fade-in: research | 2026-12-24 | current (owner put it off) |
| side-sessions/color-grade.md | color-grade side session status | 2026-12-06 | replaced by color-grade.md (branch merged) |
| side-sessions/gfx-menu.md | c47gfx crate + graphics menu handover | copied 12-23 | current (history) |
| side-sessions/graphics.md | graphics handover steps 1-2 | 2026-12-01 | replaced by graphics.md |
| side-sessions/pt016-decal-and-slide.md | 47's hit decal, female guard's slide (016) | 2026-12-06 | unsure (slide half answered by female-guard-slide.md; the decal half has no later note) |
| sw-gfx.md | Q30 / Q15 / Q40 / Q53 | 2026-12-22 | current |
| tex-upscale.md | texture upscaling pipeline | 2026-12-24 | current |

## Sound (11)

| file | subject | date | status |
|---|---|---|---|
| a3-sound.md | menu theme in a mission, F12 roar, grab hitches (J26) | 2026-12-23 | current (its "NOT yet run" line is older than the merge; coordinator-1223.md: merged, proven) |
| audio-009.md | Derringer sounds + sleeping sounds | 2026-12-06 | unsure (paused 12-03, tests not run; offswitch-audit.md calls derringer_python_shot superseded) |
| c4_1-guard-banter.md | C4_1 guard banter audit | 2026-12-19 | current (sound check still pending) |
| cutcontent-owner-checklist.md | cut content: what needs the owner's ears | 2026-12-02 | unsure (12-02; voice-restores-1219.md has the newer restore status) |
| fight-music.md | fight / low-health music prototype | 2026-12-02 | unsure (12-02, never tested in game) |
| levels.md | EAX reverb via DSOAL, death music findings | 2026-12-02 | current (history) |
| q61-sound-misc.md | Q61 / Q62 follow-up / Q63 | 2026-12-24 | current |
| sgt-preview.md | render DirectMusic .sgt to WAV | 2026-12-02 | current |
| sw-audio.md | pain grunt, C1_2 SWAT chatter, fair audio | 2026-12-23 | current |
| voice-restores-1219.md | voiced conversations: restore status | 2026-12-19 | current |
| weapon-audio-water.md | imported weapons silent, weapons in water | 2026-12-18 | current |

## Levels C0..C5 (27)

| file | subject | date | status |
|---|---|---|---|
| airport-mission.md | new airport mission: design draft | 2026-12-06 | current (draft; waits on the level editor) |
| bonus-jungle.md | foggy jungle bonus mission: feasibility | 2026-12-03 | current (back burner) |
| c2-2-water-ladder.md | C2_2 pier: walking on water, second ladder (030) | 2026-12-17 | current (history) |
| cutcontent-playtest-notes.md | cut content + training tips: playtest notes | 2026-12-03 | current (history) |
| fixes-009.md | fixes-009 paused (kitchen doors etc.) | 2026-12-03 | unsure (paused 12-03, items untested; no later note) |
| flyer-casings-1219.md | flyer drop, casing lifetime | 2026-12-19 | current |
| q62-c3-1-compile.md | C3_1 Bartender.sdl broken by cut_chats (Q62) | 2026-12-23 | current (test_cut_chats still needs a decision) |
| sea-bed-1220.md | C1_4 sea "bed" (NoWalk water sheet) | 2026-12-20 | current |
| side-sessions/levels.md | C1_4 Smith / pillar / skylight; playtest 004 levels | 2026-12-01 | current (history) |
| side-sessions/patdowns.md | C1_4 brothel door patdown | copied 12-23 | current |
| side-sessions/walkthrough-brief.md | brief for the walkthrough helpers | 2026-12-03 | current (history) |
| training-tips.md | C0_1 training tips table (read by the build) | 2026-12-02 | current |
| walkthrough-c1_1.md | C1_1 flow, engine state, walk data | 2026-12-03 | current (reference, written before any run) |
| walkthrough-c1_2.md | C1_2 flow, engine state, walk data | 2026-12-03 | current (reference, written before any run) |
| walkthrough-c1_3.md | C1_3 flow, engine state, walk data | 2026-12-06 | current (reference; playthrough-c1_3.md ran it for real) |
| walkthrough-c1_4.md | C1_4 flow + cheat-free driver | 2026-12-03 | current (reference) |
| walkthrough-c2_1.md | C2_1 flow, engine state, walk data | 2026-12-03 | current (reference) |
| walkthrough-c2_2.md | C2_2 flow, engine state, walk data | 2026-12-03 | current (reference) |
| walkthrough-c3_1.md | C3_1 flow, engine state, walk data | 2026-12-03 | current (reference) |
| walkthrough-c4_1.md | C4_1 flow, engine state, walk data | 2026-12-06 | current (reference) |
| walkthrough-c4_2.md | C4_2 flow, engine state, walk data | 2026-12-06 | current (reference) |
| walkthrough-c4_3.md | C4_3 flow, engine state, walk data | 2026-12-06 | current (reference) |
| walkthrough-c5_1.md | C5_1 flow + cheat-free walk | 2026-12-03 | current (reference) |
| walkthrough-c5_2.md | C5_2 flow, engine state, walk data | 2026-12-06 | current (reference) |
| walkthroughs.md | all 13 missions: walkthrough summaries | 2026-12-04 | current |
| water-guns-q48.md | guns float on the water (Q48) | 2026-12-23 | current (fixed cb9fbe00) |
| water-splash-eax.md | harbour water floor, EAX reverb tuning | 2026-12-06 | current (history) |

## Movement / camera / first person (extra group) (27)

| file | subject | date | status |
|---|---|---|---|
| animation-pipeline.md | how 47's animations work (for the owner) | 2026-12-10 | current (explainer; later clip changes in movement-pace.md, crouch-kneel.md) |
| camera-1224.md | camera floor, tower guards, recoil (jobs 10/14/11) | 2026-12-24 | current |
| contracts-walk.md | port Contracts walk cycles (a2-cwalk) | 2026-12-09 | unsure (contracts_walk is off; movement-pace.md / walk-compare.md took another route) |
| crouch-fix.md | fixes from the c47turn / menus bug hunt | 2026-12-22 | current (its "found, NOT fixed" load_lock item was fixed in sw-saves.md Q20) |
| crouch-kneel.md | crouch kneel (movement step 2) | 2026-12-21 | current |
| fp-jitter.md | first-person jitter (007) | 2026-12-06 | unsure (older first-person work; fp-walk.md and fp-snap.md are newer on the same subject) |
| fp-look.md | first person: look limits, no third person on pickups | 2026-12-06 | current |
| fp-lookdown.md | first person: look down then sideways distorts | 2026-12-23 | current |
| fp-re.md | first person RE: Q after pickup, always-aim | 2026-12-17 | current (its slide section points to pistol-slides.md itself) |
| fp-snap.md | first-person eye jumps looking down (042) | 2026-12-24 | current |
| fp-third-person.md | first person -> third person during pickups | 2026-12-06 | replaced by fp-look.md (owner 015: no third person on pickups; code default FirstPersonThirdPerson=0) |
| fp-walk.md | first-person jitter + walk feet (008/009) | 2026-12-05 | current (history; fp-snap.md is newer) |
| head-pitch.md | head follows the camera up / down | 2026-12-23 | current |
| jump-key.md | jump on Left Alt, fast forward to middle mouse | 2026-12-23 | current |
| minigun-walk.md | minigun walk cycle | 2026-12-23 | current (HeavyWalk=2 sits on minigun-contracts, not merged) |
| movement-020.md | playtest 020 movement lane | 2026-12-10 | current (history) |
| movement-pace.md | movement pace fix (step 1) | 2026-12-21 | current |
| movement.md | draw distance + movement session (12-02) | 2026-12-01 | current (history) |
| q42-sneak-nan.md | 47's position NaN on sneak (Q42) | 2026-12-22 | current |
| q43-freelook-run.md | free look while running (Q43) | 2026-12-23 | current |
| side-sessions/camera.md | camera handover, playtest 004 | copied 12-23 | current (history) |
| side-sessions/fp-look.md | fp-look handover (paused, items 3-5 open) | 2026-12-06 | unsure (longer than fp-look.md; fp-re.md 12-06 implemented the Q-after-pickup part; items 4-5 not traced) |
| side-sessions/movement.md | movement handover, playtest 004 | copied 12-23 | current (history) |
| side-sessions/wire-fixes.md | fibre wire: c47turn hook sites | copied 12-23 | current (history) |
| strafe-right-slide.md | strafe right foot slide | 2026-12-21 | current |
| sw-movement.md | crouch toe slide, stairs, strafe | 2026-12-22 | current |
| walk-compare.md | Contracts vs the mod: walk / sneak / strafe | 2026-12-20 | current |

## Weapons / items (extra group) (28)

| file | subject | date | status |
|---|---|---|---|
| a2-buymenu.md | Silverballer shop rows, buy two pistols (023) | 2026-12-10 | unsure (its open shop-preview item was worked on later in silverballer-sd-model.md and a3-sbpreview.md) |
| a3-sbpreview.md | Silverballer SD shop preview looks wrong (J23c) | 2026-12-24 | current |
| bm-throw-log.md | throwing: session log | 2026-12-07 | current (history) |
| bm-throw.md | Blood Money throwing -> C47: design | 2026-12-07 | current (design) |
| combat-fix.md | fixes from the combat bug hunt (stale throws) | 2026-12-22 | current |
| elevator-drag.md | ride an elevator with a dragged body | 2026-12-10 | current (feature off) |
| female-guard-slide.md | female guard's pistol has no slide | 2026-12-20 | current (already fixed by pistol_slide_at_rest) |
| first_shot_accuracy.md | what first_shot_accuracy does | 2026-12-02 | current |
| keyhole.md | peek through a keyhole | 2026-12-23 | current |
| knife-aim.md | knife stab as a modern melee | 2026-12-23 | current |
| knife-idle-kill.md | knife kills on idle guards | 2026-12-20 | current |
| knives.md | throwing knives: session log | 2026-12-09 | current (history) |
| minigun-c14.md | C1_4 minigun invisible, invisible bullets (042) | 2026-12-23 | replaced by minigun-jade-1224.md (the "vanishes while firing" cause is proven and cured by c062c907) |
| nonlethal.md | syringe + takedowns session | 2026-12-02 | current (history; syringe-shop.md is newer) |
| pistol-slides.md | doubled pistol slide, SD slide too high (035) | 2026-12-18 | current |
| q24-throw-after-load-antigravity.md | no throwing after a load (Q24) | 2026-12-22 | current (history; Q24 closed as a preset error) |
| re-weapons-knife.md | knife damage buff handover | 2026-12-03 | current (history) |
| re-weapons-syringe-coin.md | syringe knock-out + coin lure | 2026-12-03 | current (history; syringe-shop.md is newer) |
| re-weapons.md | fire modes, ladders, drop spot, SD sounds | 2026-12-03 | current (history) |
| side-sessions/elevator-drag.md | elevator-drag handover | 2026-12-10 | replaced by elevator-drag.md (branch merged) |
| side-sessions/knives.md | knives handover | 2026-12-06 | replaced by knives.md |
| silverballer-sd-model.md | Silverballer SD model, pistol audio (030) | 2026-12-16 | current |
| stungun-1224.md | stun gun puts people to sleep (J24) | 2026-12-24 | current (on swarm-next, not on main yet) |
| sw-firemode.md | fire mode in the weapon name (Q34) | 2026-12-22 | current |
| sw-firemode2.md | fire mode jam, uneven dual clips (042) | 2026-12-23 | current |
| sw-m60.md | hi-res M60 (Q35) | 2026-12-22 | current |
| syringe-shop.md | syringe sedates, two per mission (J25) | 2026-12-23 | current |
| throwing-knives.md | throwing knives: BM research + plan | 2026-12-06 | current |

## Tests / harness (50)

| file | subject | date | status |
|---|---|---|---|
| a2-harness.md | 9 never-passing tests blamed on posted input | 2026-12-10 | current (history) |
| agent-a3617f7c762543aa6.md | nightly 12-21 item tests: Hitman.cfg key leak | 2026-12-21 | current (history) |
| agent-a3d6da8bb7451cbcd.md | lockstep not repeatable (System.dll gate) | 2026-12-21 | current (history) |
| agent-a7cd7c079e8cd9604.md | walk tests after the System.dll gate | 2026-12-21 | current (history) |
| agent-a95297e92fe8c5078.md | failing-tests helper 12-20 | 2026-12-20 | current (history) |
| agent-ad651fc6ffd4715ef.md | laptop "no first frame" under load | 2026-12-21 | current (history) |
| agent-ad78c30b31095a6df.md | test_detection_warning d200: two watchers | 2026-12-21 | current (history) |
| agent-aeb835052eba799ef.md | crouch_turn regression + lockstep flake | 2026-12-21 | current (history) |
| agent-afbdad6a03a8022a4.md | test_ao_shimmer regression after the gate | 2026-12-21 | current (history) |
| audit-batch10.md | test audit batch 10 (game-free) | 2026-12-21 | current |
| audit-batch11.md | test audit batch 11 (game-free) | 2026-12-21 | current |
| audit-batch12.md | test audit batch 12 (game-free) | 2026-12-21 | current |
| audit-batch13.md | test audit batch 13 (game-free) | 2026-12-21 | current |
| audit-batch9.md | test audit batch 9 (game-free) | 2026-12-21 | current (its quick_items baseline note is closed by q3-quick-items.md) |
| c1_3-bot-handover.md | C1_3 play bot handover (Q19) | 2026-12-23 | unsure (says play-c13 is not merged; git shows it merged into main; Q19 still claimed in QUEUE) |
| f9-early-scene.md | test_saves_f9_early: laptop check by scene stack | 2026-12-23 | current |
| flake-audit-1223.md | flake audit 12-20 .. 12-23 | 2026-12-23 | current |
| flake-model-antigravity.md | flakes that are real bugs (Antigravity J5) | 2026-12-22 | unsure (flake-audit-1223.md is newer and uses more data) |
| game-lock.md | shared game lock (_Slots) | 2026-12-12 | current (history; slot rules since changed, see test-throughput.md and AGENTS.md) |
| golden.md | golden-picture checks (tools/re/golden.py) | 2026-12-21 | current |
| known-fail-triage-1219.md | known-fail triage 12-19/20 | 2026-12-20 | current (history) |
| linux-cloud.md | tests in Claude cloud sessions: plan | 2026-12-23 | unsure (says WSL is not installed; linux-wine.md 12-24 says it is and the lanes work) |
| linux-wine.md | Linux / Wine test lanes (WSL) | 2026-12-24 | current |
| menu-overlap-keysflake.md | menu_overlap "screen did not open" | 2026-12-12 | current (resolved 12-12) |
| movement-tests-step5.md | the 4 weak movement tests get real checks | 2026-12-21 | current |
| nightly-1221-triage.md | nightly 12-21 triage | 2026-12-21 | current (history) |
| nightly/20261222.md | nightly 12-22 review | 2026-12-22 | current (history) |
| playtest-022-checks.md | playtest 022 full checks | 2026-12-10 | current (history) |
| playtest-023-checks.md | playtest 023 full checks | 2026-12-12 | current (history) |
| playthrough-c1_3.md | bot plays C1_3 for real | 2026-12-23 | current |
| q12-pause-difficulty.md | test_pause_difficulty: harness bug (Q12) | 2026-12-22 | current (history) |
| q13-keys-page.md | test_keys_page rebind fail (Q13) | 2026-12-22 | current (history) |
| q21-q25-antigravity.md | Q21 slow-mo frames, Q25 C1_4 HUD (Antigravity) | 2026-12-22 | unsure (sw-rating.md has the Q21 cause; QUEUE puts Q25 on the missing preset) |
| q23-parity-antigravity.md | does the TEST install match the owner's (Q23) | 2026-12-22 | replaced by sw-tools.md (Q23 decision, 095353f0) |
| q3-quick-items.md | test_quick_items (Q3) | 2026-12-22 | current (history) |
| q5-judging-checks.md | two checks that could not fail (Q5) | 2026-12-22 | current |
| q54c-test-fix.md | three tests red after Q54 | 2026-12-23 | current |
| q59-keys.md | Q59 / Q60 checks, jump clock finding | 2026-12-24 | current |
| q6-stock-switches.md | stale --stock switches (Q6) | 2026-12-22 | current |
| q60-take-menu.md | test_take_menu_lock fails (Q60) | 2026-12-23 | current |
| q60b-take-timing.md | Q60 follow-ups: take timing | 2026-12-23 | current |
| qa-research.md | how good game QA is done | 2026-12-20 | current |
| rating-off-crash.md | Rating=0 crash in a test | 2026-12-21 | current |
| ship-test-step-antigravity.md | quick-ship test step design (Antigravity) | 2026-12-22 | unsure (design; sw-tools.md built a budgeted quick ship, unproven there) |
| side-sessions/runner.md | laptop as a second test machine | 2026-12-01 | current (history) |
| side-sessions/saves-solid-021-regressions.md | 021 ship failures: bisect | 2026-12-09 | current (history) |
| side-sessions/soak-playthrough.md | soak session handover | 2026-12-09 | replaced by soak-playthrough.md |
| soak-playthrough.md | messy playthrough soak test | 2026-12-15 | current (history) |
| test-audit-antigravity.md | test-quality audit (Antigravity) | 2026-12-21 | current |
| test-throughput.md | game tests faster across sessions | 2026-12-23 | current |

## Tools / installer (18)

| file | subject | date | status |
|---|---|---|---|
| agent-aa1e3bcaeecb2354d.md | playtest 041 QC showcase page | 2026-12-19 | current (history) |
| dashboard.md | local dashboard (tools/dashboard) | 2026-12-02 | current |
| level-editor.md | level editor: research + plan | 2026-12-06 | unsure (waited for an OK on 12-06; no later note) |
| levelmap.md | top-down level map (tools/levelmap.py) | 2026-12-18 | current |
| q10-worktree-hygiene.md | worktree hygiene tool (Q10) | 2026-12-23 | current |
| q54b-installer-keys.md | installer starts on WASD (Q54b) | 2026-12-23 | current |
| quick-playtest.md | quick playtests + presets | 2026-12-20 | current |
| settings-launcher.md | Setup.exe -> the mod's settings window | 2026-12-12 | current (merged 6aad120e) |
| ship-lock.md | ship / backup lock race (Q11) | 2026-12-22 | current |
| ship-speed.md | faster ship / test loop | 2026-12-02 | current (history) |
| side-sessions/fp-sprint.md | worktree c47_pics path snag | copied 12-23 | current (history) |
| side-sessions/h2-contracts-steam-fixes.md | H2 / Contracts Steam installs set up for RE | 2026-12-17 | current |
| side-sessions/level-editor.md | level-editor session | 2026-12-06 | replaced by level-editor.md |
| side-sessions/settings-launcher.md | stock Setup.exe research | 2026-12-12 | replaced by settings-launcher.md (merged 6aad120e) |
| side-sessions/ship-speed.md | ship-speed handover | 2026-12-03 | replaced by ship-speed.md |
| side-sessions/steam.md | Steam support (see tasks/STEAM_SUPPORT.md) | 2026-12-01 | current |
| sw-tools.md | Q29 / Q41 / Q22 / Q39 / Q23 tools | 2026-12-22 | current |
| worktree-hygiene.md | worktree hygiene report (generated) | 2026-12-23 | current (snapshot of 12-23) |

## Process / coordination (22)

| file | subject | date | status |
|---|---|---|---|
| README.md | what this folder is (one notes file per lane) | 2026-12-01 | current |
| cli-worker.md | CLI worker lane (account 3): practice + open jobs | 2026-12-23 | unsure (practice current; its open-jobs table predates stungun-1224.md (J24) and a3-sbpreview.md 12-24 (J23c)) |
| coordinator-1223.md | coordinator handover before the 12-23 restart | 2026-12-23 | current (tasks/HANDOVER.md points here) |
| fixes-audit-1219.md | FIXES.md open-item audit | 2026-12-19 | replaced by fixes-triage-1.md .. fixes-triage-4.md (12-21); font rows by font-streaks-1219.md |
| fixes-triage-1.md | FIXES.md triage lines 1-736 | 2026-12-21 | unsure (FIXES line numbers have moved; ready-jobs-1224.md section 2 is newer) |
| fixes-triage-2.md | FIXES.md triage lines 737-1723 | 2026-12-21 | unsure (FIXES line numbers have moved) |
| fixes-triage-3.md | FIXES.md triage lines 1724-2684 | 2026-12-21 | unsure (FIXES line numbers have moved) |
| fixes-triage-4.md | FIXES.md triage lines 2685-end | 2026-12-21 | unsure (FIXES line numbers have moved) |
| night-summary-1220.md | night of 12-19 -> 20 for the owner | 2026-12-20 | current (history) |
| offswitch-audit.md | switched-off features audit | 2026-12-20 | current |
| owner-decisions-1224.md | 55 open questions for the owner | 2026-12-22 | current (no answers recorded in the notes) |
| owner-decisions.md | how owner-decisions-1224.md was made | 2026-12-22 | current |
| playtest-022-plan.md | playtest 022 plan | 2026-12-10 | current (history) |
| playtest-023-plan.md | playtest 023 plan | 2026-12-10 | current (history) |
| playtest-042-eyes-draft.md | playtest 042 eyes-on list (draft) | 2026-12-23 | replaced by tasks/PLAYTEST NEXT.txt (its 042 list) |
| playtest-next-history.txt | older "FOR PLAYTEST" lists | 2026-12-22 | current (history) |
| prompting-research.md | prompting and agent management research | 2026-12-21 | current |
| ready-jobs-1224.md | jobs a helper can start (12-24) | 2026-12-24 | current (jobs 1, 2, 3, 4, 6, 10, 11, 14 have notes of their own since) |
| review-1224.md | review of the night's merged work | 2026-12-24 | current |
| side-sessions/coordinator-restart-1223.md | coordinator handover 12-23 (copy) | 2026-12-23 | replaced by coordinator-1223.md (identical copy) |
| swarm-plan-1222.md | swarm plan 12-22 | 2026-12-22 | current (history) |
| whats-new-041.md | what's new in playtest 041 | 2026-12-22 | current (history) |

## Research / RE (31)

| file | subject | date | status |
|---|---|---|---|
| community-research.md | community Hitman RE tools survey | 2026-12-17 | current |
| re-anim-blend.md | cross-fading 47's clips | 2026-12-11 | current |
| re-animation.md | how C47 animates 47, crouch leg | 2026-12-02 | current |
| re-armory.md | armory research + plan | 2026-12-10 | current |
| re-asleep.md | knocked-out characters H2 / Contracts / C47 | 2026-12-03 | current |
| re-bloodmoney-ai.md | Blood Money guard AI and stealth | 2026-12-06 | current |
| re-bloodmoney-blood.md | Blood Money blood splatter | 2026-12-04 | current |
| re-contracts-animations.md | porting Contracts animations | 2026-12-05 | current |
| re-contracts-disguise.md | how Contracts sees through disguises | 2026-12-16 | current |
| re-contracts-syringe.md | Contracts syringe, bodies, rating | 2026-12-04 | current |
| re-controller.md | rebinding screen, glyphs, weapon wheel | 2026-12-02 | current (history; much of it built since) |
| re-coop.md | co-op split screen feasibility | 2026-12-02 | current |
| re-cutcontent.md | cut / unused content | 2026-12-03 | current |
| re-draw-distance.md | draw distance / pop-in by angle | 2026-12-10 | current |
| re-elevator.md | elevators: throws and drags | 2026-12-10 | current |
| re-gameplay-upgrades.md | Contracts / BM style AI upgrades | 2026-12-02 | current |
| re-h2-bodies.md | H2 vs C47 bodies in saves | 2026-12-04 | replaced by re-h2-ragdoll.md (its own header: corrected, H2 does have a ragdoll) |
| re-h2-ragdoll.md | H2 ragdoll bodies in saves + port | 2026-12-04 | current |
| re-h2-saves.md | Hitman 2 mid-mission save / load | 2026-12-04 | current |
| re-h2-walkers.md | H2 walking characters after a load | 2026-12-04 | current |
| re-lean.md | lean / peek | 2026-12-02 | current |
| re-lighting.md | lighting, lightmaps, shadows | 2026-12-02 | current |
| re-mission-grade.md | vanilla mission grade, shop tiers | 2026-12-10 | current |
| re-model-fidelity.md | character model quality feasibility | 2026-12-02 | current |
| re-nonlethal.md | syringe + takedowns feasibility | 2026-12-02 | current |
| re-objectives.md | objectives, targets, mission end | 2026-12-02 | current |
| re-profiles.md | player profiles in the engine | 2026-12-16 | current |
| re-quick-restart.md | vanilla Shift+Esc restart | 2026-12-10 | current |
| re-saves-engine.md | saves: what "the whole state" is | 2026-12-03 | current |
| side-sessions/re-bm-ai.md | re-bm-ai handover | 2026-12-04 | replaced by re-bloodmoney-ai.md |
| steam-reviews.md | what players say (Steam reviews) | 2026-12-04 | current |
