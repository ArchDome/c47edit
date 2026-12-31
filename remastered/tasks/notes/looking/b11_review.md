# b11 review: e516fe40d..ca3e9cad0 (a2-b11-join), fresh eyes, read only

Read: the whole plugin diff (58 files), mod/features.ini, tools/build_mod.py, the pile and the redo-rating note.
I did not read disarm.rs or throw_any.rs. I ran nothing and wrote nothing in the repo.
Line numbers are at ca3e9cad0. Worst first.

## 1. free_play_money on: Free Play's shop has no weapons, and nothing can buy one
- Where: plugins/c47menu/src/armory.rs:399 (fp_hide), free_play.rs:56 (fp_buy is called only by the test export c47menu_free_play_buy).
- Steps: the Owner turns on free_play_money (with hub, armory, economy and profiles). The player starts any Free Play mission and opens the shop.
- What goes wrong: every weapon row is hidden except the fibre wire, because nothing is unlocked yet. The unlock page does not exist (features.ini says "an unlock page is still to come"). No key or page in the game calls fp_buy. The earned Mercers can never be spent, so Free Play stays without bought guns for good.
- Sure from the code.
- Cure: keep the filter off (fp_shop false) until the unlock page ships, or let shop_allows pass everything while no unlock page exists.

## 2. The Free Play shop filter follows the saved mode, not the mission being played
- Where: free_play.rs:34 (fp_shop reads progress.ini [Modes] Mode). armory.rs free_mode() uses AR_ROUTE, the real route.
- Steps: with free_play_money on, play a Free Play mission and quit to the title. Then load a campaign save from the title's own Load Game, or press F9 on a campaign save. Open the next briefing shop.
- What goes wrong: Mode still says Free Play, so the campaign shop hides the weapons the campaign unlocked (ar_add takes the Free Play list in place of armory.ini). The campaign looks like it lost its armory.
- Likely.
- Cure: in fp_shop, also require the real Free Play route (armory free_mode / AR_ROUTE == 1).

## 3. First person at 8x fast forward: 47's head appears inside the view
- Where: plugins/c47turn/src/camera.rs:710, fp_head_pure.rs:13 (VIEW_STALE 0.25 s of GAME time).
- Steps: first person on. Hold the 8x fast forward (Mouse 5 / RRFastForward8) while the game draws 32 fps or less. Or 2x (the game-over speed-up) under about 8 fps.
- What goes wrong: one frame is more than 0.25 s of game time, so Fresh::live says "stale" on every frame. hide() then keeps the head, and his head fills the first-person view while fast forward is held.
- Likely.
- Cure: call the view stale when its counter missed two or more deform frames, not by game seconds (or scale VIEW_STALE by the time scale).

## 4. A film is skipped by the click that brings the window back after an alt-tab
- Where: film_player.rs:767 (fl_msg) and :711 (pad), film_pure.rs stalled (STALL_MS 1500 of wall time).
- Steps: during the death film or an ending film, alt-tab out (focus_hold opens the pause menu, the game clock stops). Come back by clicking the game window.
- What goes wrong: film time has not moved for 1.5 s, so the click counts as "a fresh press while stalled" and the film ends (SKIP). The same happens after any 1.5 s hitch, or when a film starts under a curtain (draw() does not run, so T_NOW never steps), and the player taps a key.
- Likely.
- Cure: ignore the first press after focus comes back (WM_ACTIVATE / WM_MOUSEACTIVATE), and start STEP_AT only from the first drawn film frame.

## 5. The IOI-keys cure only runs after an Ok on the key list
- Where: item_wheel.rs:143 (iw_after_ok); its only caller is native_keys.rs:335 (nk_apply).
- Steps: a player who chose "IOI original" in build 10 (ini has ItemWheelKey=9) updates to build 11, or reinstalls (build_mod writes the default wheel key again). He plays without opening the key list.
- What goes wrong: the wheel stays on Tab and eats Tab, so the fire mode still has no key. Nothing fixes it until he opens the key page and presses Ok.
- Sure from the code.
- Cure: run the same after_ok check once at load (iw_init), with the inventory key read from the cfg.

## 6. weapon_collection on with profiles off: nothing is ever found, and no warning
- Where: wcol.rs:105 and :133 (has_profile), tools/build_mod.py:2904 (Enabled = the switch alone, no missed() line).
- Steps: the Owner turns on weapon_collection only (profiles ships "no"; the challenges page needs the hidden hub).
- What goes wrong: no purchase is recorded and no won end books a weapon. Where the page does show, it says "0 of N" for ever. build_mod gives no "needs ..." line, unlike track_prizes and free_play_money.
- Sure from the code.
- Cure: add missed("weapon_collection", "needs profiles, rating and the challenges page") and write Enabled=0 then.

## 7. The item wheel dropped under a menu leaves the game's item list open
- Where: item_wheel.rs:520 (cover_drops -> drop_all).
- Steps: hold the inventory / wheel key until the list is open (OPENING, WAIT or UP), then press Esc for the pause menu, or a laptop comes up.
- What goes wrong: drop_all unparks the list and sets IDLE, but sends no exit for the list (only LEAVE gets the right button up). After the menu closes, the game's own item list stays open on screen with no key held. The old path (leave()) sent the list's exit.
- Possible.
- Cure: in that branch call leave()'s exit for an open list, then drop.

## 8. Holding the key that opens the score pages walks the difficulty
- Where: score_page_pure.rs:102 (Left / PagePrev / Right / PageNext act before the `_ if repeat` guard at :104); mode_page.rs:363 passes the repeat bit.
- Steps: on the campaign list, hold PgUp (or the pad's LB) a little too long.
- What goes wrong: the page opens, then every auto-repeat of the same key changes the difficulty. The page lands on a random difficulty, and with a long hold keeps cycling.
- Sure from the code.
- Cure: ignore repeats for Left / Right / PagePrev / PageNext on the list screen.

## 9. features.ini tells the player the wrong key for the score pages
- Where: mod/features.ini:676.
- Steps: read the help, press PgDn or the pad's RB on the campaign list.
- What goes wrong: the text says "S or PgUp / PgDn; the pad's RB / LB". After the join PgDn / RB open the play statistics page (or nothing with play_stats_page off). The in-game hint is right ("S/PgUp", "LB").
- Sure from the code.
- Cure: change the text to "S or PgUp; the pad's LB".

## 10. The pile asks a person to see a prize in Free Play's shop, which cannot happen
- Where: free_play_pure.rs:211 (every GIVE item is None); tasks/notes/b11-pile.md:48.
- Steps: run test_track_prizes.py and check the pile's line 17.
- What goes wrong: tp_owns and prize_open are always false, so no prize ever shows in any shop or rack. A tester following the pile will report a failure that is by design.
- Sure from the code.
- Cure: change the pile's line 17 to "the end line names the prize; no shop shows it yet".

## 11. Seconds played in one profile are written into the next profile
- Where: stats.rs:213 (SECS) with stats.rs:172 (flush_secs on the next copy).
- Steps: profiles on, recording on (the default). Play a mission under profile A and leave without a death, win or pause-menu quit (for example an F9 from the title, or a crash-free return through the death screen to the menu). Pick profile B and start a mission.
- What goes wrong: the up to 59 unflushed seconds (and LIVE.pending) are flushed on B's first copy, after files() has switched to B's stats.ini. B gets A's time.
- Likely (small numbers).
- Cure: flush SECS (and reset LIVE) when files() sees the profile path change.

## 12. The pause menu's Statistics row is placed by stale button pointers
- Where: pause_diff.rs:398 with :368 (PD_SAVE_BTN / PD_CHAL_BTN are stored when found, never cleared).
- Steps: open the pause menu once with the Save / Load row (or the Challenges row), then later in a state where that row is not made, with play_stats_page on.
- What goes wrong: y still adds a step for a row that is gone, so "Statistics" sits a step too low, with a gap, possibly over the Exit row or off the hub's buttons.
- Possible.
- Cure: clear PD_SAVE_BTN / PD_CHAL_BTN at the start of each pd_build, or use the rows found this time (sv, chb).

## 13. Statistics kept with profiles off are lost when profiles are turned on
- Where: profiles.rs:148 (pf_stats_dir writes the flat C47Saves\stats.ini) and :509 (migrate moves only m*.*).
- Steps: play with profiles off (the shipped default; recording is on). Later turn profiles on and pick the first profile.
- What goes wrong: the saves move into the profile, stats.ini and campaign_stats.ini stay in the flat folder. The play statistics page starts from zero.
- Sure from the code.
- Cure: move stats.ini (and the flat campaigns folder's campaign_stats.ini) in migrate too.

## 14. A bad Pie number in stats.ini can hang the play statistics page
- Where: play_page_pure.rs:115 (shares).
- Steps: a stats.ini with a huge Pie value (hand edit, or a broken write), open the play statistics page.
- What goes wrong: `p[i] * 100` and the sum wrap in u32, the parts can add up past 100, `100 - sum` wraps to about 4 billion, and the while loop runs that many times: the game freezes.
- Possible (needs a bad file).
- Cure: do the sums in u64, and clamp `left` with saturating_sub.

## 15. The won end's "leaving" state may end before a long outro brings the laptop
- Where: rating_laptop.rs:231 (rl_leave_pure LIVE_MS 30 s).
- Steps: win a level whose end keeps 47 alive and the mission drawing for more than 30 s without a cutscene flag, a laptop or a load (a long scripted exit). A slow machine makes it likelier.
- What goes wrong: rl_drop sets state 0 before the debriefing laptop shows. The laptop then comes with no rating pages, and a second end call is no longer swallowed (death.rs:264 asks rl_due_lc).
- Possible.
- Cure: count only after the end has run its scene change (or after the paper / panel are gone), or raise LIVE_MS well past the longest outro.

## Checked, no finding
- Key overlap on the title: mode page PgDn / PgUp / RB / LB, campaign list PgDn / RB (play page) and S / PgUp / LB (score pages) do not overlap in code.
- New ini keys ([FreePlay] Money / Prizes, [PlayStats] Page, [Profiles] ScorePages / PlayStats, [WeaponCollection], [Menu] ItemWheelFrom) clash with nothing. The old FirstPersonAnchor line is ignored.
- Division and index checks in the new pure files (score_page_pure date / tiers / accuracy, wcol_pure page_layout and cap_lines, free_play_pure buy / open, end_wait_pure, rl_leave_pure, died_home_pure wall clock, fp_eye_pure): bounds are guarded. The only overflow found is in finding 14.
- The desk closes the score pages in dk_close; every way out of the hideout (death, new copy, leaving) calls dk_close.
- One life: stats skip the hotel job (ol_job_now). The death-at-home ending opens one life (finished()) and leaves the campaign not won.
