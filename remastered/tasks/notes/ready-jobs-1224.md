# Jobs a helper can start tonight (2026-12-24)

Made by reading only: the owner's lists and voice notes (042, 041, 040, 038, 032 and older), FIXES.md, QUEUE.md,
the code on main (a6725e7b) and the built C4_1. **No game was run**, so every cause below marked "likely" is unproven.
FIXES line numbers are those of a6725e7b. Commits were checked with `git merge-base --is-ancestor <hash> main`.

Left out on purpose (being worked on tonight): saves and thumbnails, jump and keys, sound / cut_chats / M60, death scene,
first-person camera, vanishing minigun, Jade crash, guards through walls, guns on water, GeomGuard.

**Overlap:** jobs 3, 4, 5 and 7 touch the hunt / guard scripts. The walls helper (worktree agent-af85958be996f28fd) is
editing hunt.rs, npc_collide.rs and build_mod.py and has just changed ChaseDirect to C4 levels only. Start those four from
its branch or after it lands. One helper should take 3 + 4, another 5 + 7.

## 1. Jobs, most noticeable first

### 1. The first start fails with an OpenGL error
- **Player sees:** the game doesn't start the first time; an "Unable to switch to fullscreen" box. The second start works.
- **Owner:** "Just starts with that, full screen, open GL error" (042, 12:19). First reported in 030.
- **Still open because:** FIXES:65 is ticked for ae63c174 (retry up to 12 x 250 ms, plugins/c47gfx/src/focus.rs:120-131), but
  it happened again in 042, which has that code. The tick is wrong. No test forces a failed switch.
- **Could not tell:** which mode was asked for and what Windows answered; nothing logs it, and 042's Feedback folder has no
  startup file from 12:19. The 042 settings were 1600x1200, exclusive fullscreen, on a 2560x1440 screen.
- **Fix:** in `g_cds`, log mode, result code and retry count. After the last retry, use the borderless route for this run
  (borderless.rs `skip_switch` already reports success without switching). The fallback needs owner question 1; the log doesn't.
- **Done when:** a new test makes ChangeDisplaySettingsA fail (a) twice, then succeed, (b) always. In (a) the game starts
  fullscreen; in (b) it reaches the menu borderless and the log has the code. Both fail on the old code where they should.
- **Game:** yes. **Size:** small to medium.

### 2. The stun gun does nothing
- **Player sees:** 47 holds his arm out, a sound plays, the victim is unharmed.
- **Owner:** "Stun gun does not seem to be working" (042, 12:35); "47 only holds his arm out" (030, FIXES:97).
- **Still open because:** no stungun.rs in plugins/c47menu/src, no stun gun test. Job J24 in tasks/notes/cli-worker.md is
  "not started; the coordinator approved the design". It is an NPC-only weapon in the stock game (re-nonlethal.md).
- **Fix:** new plugins/c47menu/src/stungun.rs: on fire, find the man in front within 3 m and put him to sleep through the
  syringe's path (sedative.rs). `[Stungun] Enabled` plus a features.ini switch; needs `syringe = yes` (it is).
- **Done when:** new test_stungun: fired 1-2 m from a guard he goes down and stays alive; at 5 m, or facing away, nothing;
  fails with Enabled=0. The arm animation from Contracts is a later job.
- **Game:** yes. **Size:** medium.

### 3. Guards stare at nothing after their friend is shot
- **Player sees:** you shoot one of two talking guards; the other keeps standing there, facing nobody.
- **Owner:** "I just shot their friends and they're looking at nothing right now" (038, 18:08; FIXES:3189).
- **Still open because:** no commit or test. **Likely cause, found in the built C4_1 script** C4_1_ColumbianPairedGuard.sdl:
  states `Listen` and `WaitingToTalk` loop forever, facing the partner, and only leave on a message from him. The
  `PartnerDeath` handler only clears the partner. So the survivor waits for a dead man unless something else alarms him.
- **Evidence from play:** the 038 session log has ColumbianSoldier_01 / _02 cycling Talk, Listen and WaitingToTalk at
  18:08:37-46 while a ColumbianSoldier_02 is killed 5.6 m from 47. Several men share those names, so it does not prove
  which man the owner looked at.
- **Fix:** in a tools/rr_*.py level patch: on `PartnerDeath`, unlock the facing and, if he isn't fighting, send him to look at
  the body (or back to Guard). C4_1_IndianPairedGuard is a different
  script with no `PartnerDeath`; look at its talk loops, but don't assume the same fault.
- **Done when:** new test: kill one of a talking pair with a silenced pistol from out of sight; within 5 s the other leaves
  Listen / WaitingToTalk. Fails on today's level. tools/re/compile_check.py passes for C4_1.
- **Game:** yes. **Size:** small to medium.

### 4. A guard right in front of 47 doesn't fight
- **Player sees:** a guard runs or side-steps around 47 at arm's length and doesn't shoot.
- **Owner:** "when i'm right up next to them they don't even try and fight me"; "he just tries to path around me" (038,
  18:13; FIXES:3190).
- **Still open because:** no commit or test. **Likely not "running for backup":** the 038 log shows Delegation_Soldier_04
  at 18:13:05-33 already in the attack, flipping between `Dist15Meters` and `EvadeLeftRight` every 1-2 s until killed at 4.9 m.
  Guard.sdl switches to `EvadeLeftRight` (side step, then a wait) on `MSG_RequestPointerOptions`, which by its name comes from
  the player's pointer being on him. So aiming at a guard may keep him dodging. Prove that first.
- **Fix:** a cooldown on the dodge, or no dodge under about 6 m; same patch family as rr_close_hunt.py / rr_hunt_ai.py.
- **Done when:** new test in C4_1: 47 (god mode) stands 2-4 m in front of an attacking guard with the pointer on him for 20 s;
  count his shots and state flips before and after. After: he fires within 3 s and keeps firing. Record the stock numbers too.
- **Game:** yes. **Size:** medium.

### 5. Searching guards know exactly where 47 is
- **Player sees:** 47 hides and crouches still; the searchers walk straight to him.
- **Owner:** hunters know the exact position (038, snapshots 005 / 006).
- **Still open because:** tools/rr_hunt_ai.py:483-492: a searcher within SenseCm (8 m; 20 m if 47 runs) reads 47's real
  position, no sight or sound check, +-1.5 m, and restarts his timer. Defaults in build_mod.py:1926-1927. C5_1's SWAT
  had the same fault and is fixed (cc2d20ae, test_c5_swat_search); this is the general version.
- **Fix:** 47 still or sneaking: no sense without line of sight. Walking or running: use the spot he was heard at.
  Copy the pattern of rr_swat.py.
- **Done when:** test_hunt_ai gets a case: 47 crouched and still behind cover 6 m from a searcher for 30 s: no "RRHUNT sense"
  line, no walk straight to him. Running at 6 m still draws them. The first half fails on today's code.
- **Game:** yes. **Size:** medium.

### 6. Distant people and things pop in and out
- **Player sees:** characters change shape at about 20 m; scenery appears at a hard edge.
- **Owner:** "better LOD ... pretty abrupt" (041, 12:12); "smoother transition when distant objects load in" (017). QUEUE Q33.
- **Still open because:** the research is on main (tasks/notes/q33-lod-fade.md, 89998b5d) but nothing is built: no
  `LevelOfDetail` in build_mod.py or the plugins. The probe tools/scratch/probe_visrange_census.py was never run.
- **Note:** the owner put this off once ("not for now"), see question 9. Steps 1-2 only measure, so they are safe tonight.
- **Fix:** (1) run the census on C2_2, (2) run the note's T1 / T3 to count pops, (3) then candidate #1 (always the detailed
  mesh) if no object exists only as a far version, else #2 / #4.
- **Done when:** steps 1-2: census table and stock pop counts are in the note. Step 3: 0 character swaps on the T1 walk and
  frame time within the note's T4 limit.
- **Game:** yes. **Size:** small for steps 1-2, medium for step 3.

### 7. Hunting guards run, stop, run
- **Player sees:** hunters pause for over a second at every leg of a chase.
- **Owner:** run-stop-run (038; FIXES:3186).
- **Still open because:** 5cd2a017 only took stops from 71 to 66. Every move still stands 1.2-1.7 s before it starts.
- **Already failed, don't repeat:** running ahead during the path wait, and all-direct moves in C4_1 (agent-a967dc7d5d353638f.md).
- **Fix:** split the wait by what the guard did just before (test_hunt_move --trace), then drop the leftover search
  animation or pose before the move. rr_hunt_ai.py `RRHuntGo`.
- **Done when:** test_hunt_move's median time from order to 1 m moved is under 0.7 s, and its other checks still pass.
- **Game:** yes. **Size:** medium to large. The least certain job here; stop after the measurement if no cause shows.

### 8. C5_1 operating theatre walls are blurry
- **Player sees:** smeared, repeating wall tiles in the finale's theatre.
- **Owner:** low-res and repeating (038, snapshot 009; FIXES:3205).
- **Still open because:** the four textures are 32 px. tools/c47_tex_lowres_boost.py (12cb0c5b, on main) makes 512 px
  versions, but the step that puts them in the pack, ec341935, is only on branch worktree-agent-afabec4e5699bafa5.
- **Fix:** port ec341935 into c47_tex_policy.py / c47_tex_upscale.py. This sharpens; it does not cure the repeating.
- **Done when:** test_textures_v2 passes, and a before / after pair from the same theatre camera is ready for question 5.
- **Game:** yes, for the shots. **Size:** small.

### 9. Dirt and shrubs at the C1 restaurant entrance are blurry
- **Player sees:** blurry dirt strips and hedges by the pavement.
- **Owner:** "still low-res; better tiling" (016 / 017; FIXES:345, 363).
- **Still open because:** 14 ground textures were redone and two flattened after 017 (62c8a817), yet a 042 snapshot of C1_2
  (Feedback 005) still shows blurry strips there. The owner did not comment on it in 042.
- **Could not tell:** which texture those strips use, or whether it is in the pack at all.
- **Fix:** name the textures at that spot with tools/c47_tex_ctxprobe.py first. If it is Soil_01 (32 px, skipped because the
  upscale invented bricks), use job 8's method.
- **Done when:** the note names each texture, and a same-camera before / after pair exists; test_textures_v2 passes.
- **Game:** yes. **Size:** small to medium. The pack is not in git: back up each file before replacing it.

### 10. The camera looks through the ground
- **Player sees:** zoomed out and looking up, the view goes under the pavement (C1_4 sidewalk).
- **Owner:** "peeks through the floor on some surfaces" (020; FIXES:152).
- **Still open because:** no commit or test in the history; movement-020.md lists it as step 5 and has no result for it.
- **Could not tell:** whether later camera work changed it. Reproduce first; if it doesn't happen, write that and stop.
- **Fix:** c47menu camera.rs (third-person zoom): a downward check at the camera, held a few cm above the ground.
- **Done when:** new test: C1_4 sidewalk, widest zoom, look fully up, turn 360 degrees: the camera is never below the ground
  under it. The numbers are recorded for the old code.
- **Game:** yes. **Size:** medium.

### 11. Recoil only kicks straight up
- **Player sees:** spraying an AK climbs in a straight line, and every gun kicks the same.
- **Owner:** "up and a little sideways (AK spray to control); amount by difficulty" (020; FIXES:219).
- **Still open because:** c6befd1b and 2c0486f7 lift the view only, by one RecoilDeg for all weapons (first_person.rs:492-537,
  camera.rs:122-149). `recoil = no` in features.ini; the playtest preset turns it on.
- **Fix:** a small random sideways kick and a table per weapon group. first_person.rs belongs to another helper tonight:
  do camera.rs and the table first, the first-person half after that branch lands.
- **Done when:** test_recoil also checks: sideways kicks go both ways and stay under a limit, an SMG and a pistol differ, and
  Recoil=0 gives none.
- **Game:** yes. **Size:** small to medium.

### 12. Upscaled signs have odd-looking letters
- **Player sees:** text on signs and posters looks wrong next to the sharp walls.
- **Owner:** "Upscaled in-game text (signs etc.) looks off" (016; FIXES:361).
- **Still open because:** after 016 the policy changed these to plain nearest x4 (2c92cb98, tex-upscale.md), but no owner reply
  and no comparison of signs was found.
- **Could not tell:** whether today's signs still bother the owner. So this is a comparison job, not a fix.
- **Done when:** one page with 8-10 signs: original, today's pack, one alternative, from a real game camera.
- **Game:** yes, for the shots. **Size:** small.

### 13. The silenced Silverballer looks pale in the shop
- **Player sees:** the laptop preview of the Silverballer SD is too bright and flat.
- **Owner:** "the silver baller that does, the texture is messed up" (042, 12:43); "use the owner's Silverballer models in the menu previews" (FIXES:83). The models are in
  (50183ea1, 0817c941); the look is what's left.
- **Still open because:** a3-sbpreview.md: two one-change variants were built and never shot (v_weird.zip, v_sametex.zip in
  J:/GameDev/C47-wt/a3-scratch/sbpreview/variants).
- **Fix:** shoot both with `test_silverballer_sd_model.shop(<zip>)`. If neither helps, it is the texture: question 4.
- **Done when:** three crops (now and both variants) with brightness numbers are in a3-sbpreview.md. The test needs a build with
  `new_silverballers = yes`; with the default build it reports nothing to check.
- **Game:** yes. **Size:** small.

### 14. Invisible walls around the C1_4 garden towers
- **Player sees:** a shot tower guard doesn't fall off the tower.
- **Owner:** "Remove invisible walls around guard tower" (FIXES:2417, an old wish).
- **Still open because:** no commit. FIXES names the suspects: `pathfinder_pos` boxes 0.6-2 m from both guards.
- **Could not tell:** whether those boxes really stop a falling body.
- **Done when:** a test shoots each tower guard outward and he lands below the tower; the patched level compiles, and both guards
  still stand at their posts for 60 s when left alone.
- **Game:** yes. **Size:** small to medium.

### Looked at and not listed
- First-person weapon draw is instant (FIXES:204): open, but first_person.rs is taken tonight. Good for tomorrow.
- Guards running backwards (FIXES:3187): not reproduced; needs an F12 snapshot from the owner.
- C1_4 briefing crash (FIXES:60): not reproduced; needs a crash dump.
- Empty weapon previews in the mission laptop (042, 12:43): came from giveall items that laptop has no model for
  (a3-laptopkey.md), so not a player-facing fault.
- Stairs (test_stairs_walk): known red; the owner said in 041 it is "in a pretty good place".
- Head turning jitter after the first body turn (FIXES:123): many later changes; can't tell without the owner.

## 2. Marked open, but done

All commits are on main. "Owner to confirm" means the work is done and only the owner's look is missing.

| FIXES line | Item | Proof |
|---|---|---|
| 171 | One thrown knife drew about 4 guards | b5b23385, merge 6807c433; test_one_investigator. Owner to confirm |
| 202 | Body follows too late; head with a gun out; sneak diagonal head | 9820aaaa (names all three). Owner to confirm |
| 380 | Knife swing: walk and re-aim | dd133d65, 90f03e8c; test_knife_aim |
| 421 | test_body_blame fails | 049ef370 (test_banana_cheat in the same entry was already fixed) |
| 445 | Bands after 16 to 24 bit | 52e57d19, merge f47592f7 (duplicate of 367) |
| 466 | 47's combat one-liners | 1f2909c0, switched on in 777dfae4 (`hitman_oneliners = yes`); its test was flaky on 12-19 |
| 2550 | Retro mode choice | stale: replaced by the CRT setting, 9d3aa429 |
| 3036 | Alt-Tab: nothing clickable | 2798243a, 2c0486f7 (duplicate of 3116); test_alttab_focus |
| 3043 | Fire mode name and the jam | a436416d (name), 6527cb0e (jam); test_fire_mode_toggle |
| 3095 | 47 keeps dropping an Uzi after a load | 8a6d935b: test_saves_giveall_uzi passes, no drop retry. A check, not a fix |
| 3100 | Health HUD in auto-hide mode | moot: the mode was deleted, 844eade0 |
| 3183, 3184 | Guards step through trees / no NPC collision | 3ea3ec36, 09e8c218, switched on in 0ecaa0e9. Left in 3184: a gun muzzle can poke through a wall; the walls helper is on the rest |
| 3199 | Dual pistols reload both | dd4df160, 547adced, merge d217f1cf (mirrored left-hand clip); test_dual_reload. Owner to confirm |

QUEUE.md entries that are still open there but are done: **Q48** (9b324bb3, merge cb9fbe00; sewers are with the walls helper),
**Q59** (e21467d9), **Q60** (baff3435), **Q61** (20ff850e), **Q62** (a7bbb4dd).

042 remarks already fixed on main: one dual pistol dry (401dc65d, test_dual_uneven), syringe (merge 8d61930e,
test_syringe_c1_4), F2 row on the keys page (e36d2c43). The laptop on I (0801da07) is only half proven: the
test shows the key is redirected, nobody has seen the laptop open.

**Wrong the other way:** FIXES:65 (fullscreen error) is ticked but came back in 042: untick it (job 1).
**Stale comment:** features.ini says the street civilians still pop 5-8 m; 0a2f0613 fixed that on 12-20 (question 6).

## 3. Questions for the owner

1. If the screen won't switch to fullscreen, may the game start in a borderless window instead of showing the error?
2. You asked for two syringes in the shop; it is now one syringe with two doses. Is that fine, or do you want two?
3. 042: where were you when the main menu music played during a mission?
4. Silverballer in the laptop: may we darken its texture for the shop picture only?
5. C5_1 theatre walls: do you want the sharper version? (After job 8's before / after pictures.)
6. C1_4 street civilians: they walk without jumps now. Switch them on, or remove them?
7. Bandana blood: none on the bandana only, or less blood on 47 overall?
8. C1_1: which rooftop do you snipe from, so we lower the right railing? (FIXES:2436)
9. Things popping in at a distance: may a helper fix it now, or do you want to do that one together?
10. Silent Assassin stats font: which of the three italic samples? New Rocker was your first pick, and it isn't built yet.

The full list of 55 is in owner-decisions-1224.md.
