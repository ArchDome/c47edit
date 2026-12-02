# C47 fixes backlog

Started 2026-11-28 from playtesting with Claude. The older task lists are `Levels.xlsx` and `CONTRACTS.xlsx`
(Planner exports); copy items over to Planner if you want them there too.
Testing tools: see `C47/tools/README.md` (`play C1_3` boots straight into a level in ~20 s).
Everything is now built from the clean GOG install: `python tools/build_mod.py` (see `C47/README.md`).

## Cut / unused content in Codename 47 (found 2026-12-02; research on branch re-cutcontent, tasks/notes/re-cutcontent.md)
No cut LEVEL survives as data (no C6/C7/bonus/multiplayer map, no Kastekniv). What survives, restorable as mod features
(confidence: High = two signs, Med = string scan only; listen / check in game before building):
- [ ] **Voiced conversations no script plays** (easy .sdl restores, same route as guard_small_talk): C4_1 Guard/1-7
      banter (biggest set); C5_2 Clone/1-7 (+ Professor/5-8 partial); C5_1 SwatOfficer ShowID/Walkie/Yell, Doctor/1-2,
      CIAAgent/GiveDoteCut; C3_1 Dentist/2,3,4,6,8 (+ BellboyReceptionist/1, TerroristGuard/4, Bartender/1); C2_1 Ivan/2-5
      (Dogs/1 already in FIXES); C4_2 Jaguar/1 (47 to the panther); C1_4 Waiter/WaiterWaiter, Lei/KilledMadame,
      Bartender/Brothel1, Hitman/1-2; AllLevels Flashbacks/C1_4, Hitman/IntroSpeak/1.
- [ ] **C1_4 poison cutscene plays mute**: ZunPoisonCut/1 (Lee + Zun lines) exist; group C1_4_PoisonZun.zip is in the level.
- [ ] **C1_4 basement password scene**: BasementGuard Password / NoPassword / GuardShift, fully voiced (a guard at the
      basement door asking for a password); medium effort.
- [ ] **47's combat one-liners**: AllLevels/Hitman OnelineFight 1H-18H, OnelineAfterFight 1H-22H, Hitman/Shot, Hitman/wound
      1H-6H (the engine has a Dialog.OneLiner call; nothing references them).
- [ ] **Attract-mode demo player**: HitmanDlc has DemoMode / PlayDemo1-9 / RecordDemo1-9 and a Demo*.rec playlist per level;
      no .rec files ship. Record our own demos (idle at the main menu); test RecordDemo headless first.
- [ ] **Unused music** Music/Romania/Mellow Fighting.sgt (death jingle now uses the owner's wav; maybe a fight/low-health track).
- [ ] **Flashbacks**: 9 loose flashback voice files (Boris, Hong x2, Professor x3, Druglord x2, Frantz) but only 4 flashback
      scenes: one per target was planned (Low-Med).
- [ ] **Leftovers to inspect (Low-Med)**: OLD_CutSequenceList_02-04 in C1_1/C1_2 (older camera cuts?), the
      C2_1_PlaceTrackingDeviceSuitcase cutscene path (check the in-level one isn't a stub), Clothes_AsianBodyguard_Old.
- Other games (reference only, no data left): Blood Money has a ZHM3LevelControlM07 class but no M07 scene; Hitman 2 has
  LevelControl32 next to 32a/32b (3-2 was split); Contracts skips C04/C05.
- Open: listen to the voice sets and confirm in game that none plays.

## Owner notes 2026-12-02 (second batch)
- [ ] Bodies can be dropped again with the right mouse button (revert the removal) (UI).
- [ ] Q (47 drops everything in his hands) should behave like Holster in the inventory (UI/movement).
- [ ] Death screen: make the button prompts clearly visible (tiny white text on a white background now) (UI).
- [ ] Any button during a cutscene: a small prompt "Esc to skip" pops up (UI).
- [ ] First launch of the mod: set the resolution from the user's current desktop resolution (installer/menus).
- [ ] Profiles + leaderboards + time trophies (spec asked from Antigravity: tasks/SPEC_PROFILES_LEADERBOARDS.md).
- [ ] Controller key mapping (rebinding + glyphs) and, as a stretch, a weapon wheel like other games (design with
      the existing item wheel).
- [ ] Co-op as Agent 48 / split screen (BACK BURNER; see tasks/OTHER_TITLES.md K&L notes).
- [ ] Research: leftovers / cut levels in any Glacier 1 game (Claude, local data only).
- [ ] Weekly physical backup to the external drive: reminder set up (Task Scheduler "C47\WeeklyExternalBackup").
- [ ] YouTube video: track estimated water + watts, and people / human hours vs AI hours (price against the 2000
      team, then every 5 years): video/ is local only.
- [ ] Owner ideas inbox: `IDEAS INBOX.txt` in the C47 folder; Claude reads it after every ship.

## Owner requests 2026-12-02 (after playtest 006/007 prep)
- [ ] **First person: switch to third person during the pickup animation, back to first after; same for ladders until the
  top (asked 2026-12-02; like Hitman 2 / Contracts)**. Replaces head-follow on pickup, which goes to the BACK BURNER.
- [ ] **In-game rating system (asked 2026-12-02; priority)**: track stats during a mission (bodies found, witnesses,
  times spotted, shots, kills by type, alarms, disguises), post-mission score + stats screen with a rating, and an SA
  (Silent Assassin) HUD element: a small green circle bottom left that turns red when SA is lost. Design starts from
  the "Mission statistics, ratings and the economy" item below and SPEC_DIFFICULTY_AND_PROGRESSION.md.

## EAX reverb via DSOAL (owner asked 2026-12-01; queued)
The Sound options "Use hardware" / "Use EAX" are greyed out: modern Windows has no hardware DirectSound3D. DSOAL
(kcat/dsoal r699, LGPL, downloaded with the owner's OK to `J:\Tools\dsoal\r699\DSOAL\Win32`: dsound.dll +
dsoal-aldrv.dll + alsoft.ini) emulates DirectSound3D + EAX through OpenAL Soft. Plan:
1. The mod's ASI loader is `dsound.dll` (loaded because Sound.dll imports DSOUND). Sound.dll also imports WINMM, so
   rename the loader to `winmm.dll` (Ultimate ASI Loader supports it); check Steam + GOG, the installer, uninstall.
2. Put DSOAL's dsound.dll + dsoal-aldrv.dll + alsoft.ini next to the game (installer switch `eax_reverb`, default on
   once tested); credits + LGPL texts in the package.
3. Check the options become available, that EAX.dll's reverb presets reach DSOAL (sewers, C5 asylum, Budapest
   bath), and that sound still works with both boxes off. Compare with the 16-channel change.

## Playtest 006 feedback 2026-12-01 night (your notes, grouped by session)
Bugs first (now):
- **ui**: T = take clothes, fast forward moves to Left Alt. Take clothes picked from the context menu is still
  interruptible by movement (the T hotkey works). Ctrl held still multi-selects items: only Tab selects a second
  (dual) item. Shift+Esc still restarts the level: remove it, make restart bindable, default F11. Screenshots
  capture the pause menu.
  -> `menus-gfx` 548855f (fast forward = Left Alt, FastForwardKey=164, T = take clothes only; Shift+Esc = the stock
  key table's QuitLevel, now swallowed; QuickRestartKey=122 F11; both in the Item keys panel), a96f2da (real Ctrl kept
  from the game while DualKey is set: only Tab = MultipleSelection), 8da5f7b (save thumbnails: a periodic shot is kept
  only if the next check still finds no menu - the menu check is cached up to 300 ms). Not reproduced: the menu-picked
  take clothes being interruptible - tests/test_take_menu_lock.py holds 47 still in every variant (menu pick, hold E,
  forward already held, running; c47menu + c47turn). Needs the exact steps (controller? camera mode? dragging?).
  "Screenshots" read as the save thumbnails - if the owner meant another capture, which one?
- **levels-2**: silent dialogue: the bathroom guard (by the restrooms sign) and the bartender in Lee Hong's
  restaurant speak with no sound (voice lines worked after a restart). The bathroom guard must let 47 through in a
  bodyguard disguise (no invitation needed). Constant humming like traffic in C1_4. Binoculars: a beeping sound keeps
  repeating. Cutting the storage-room guard's throat through the door (back burner) in first person teleported 47 to
  the back escape ladder (dumpster side), then 47 got stuck on the ladder down to the roof / skylight.
- **movement-2**: first person: looking far down flips the view upside down onto 47. Slow motion + shooting: some
  guards still float in the air. Knife damage buff not in effect (6-7 stabs to kill). Unsilenced Silverballer: the base
  model still has a static slide; use the owner's models (base without slide + separate slide).
  - [x] First person upside down (session movement, 154c278): when the stock camera's own tilt (it follows the
        vertical mouse with a weapon drawn) passes straight down, its forward's ground projection points back, so the
        levelled view turned round onto 47; near vertical the stock matrix was left as it was. Now the projection is
        flipped back when the stock up row points down, and near vertical the last good heading is kept. Not
        reproduced headless (the stock tilt does not follow the test's mouse); test_first_person(_pitch, _aim) pass.
  - [x] Floating guards (c47turn Ragdoll, tests/test_ragdoll_slowmo.py run D): the per-body table (64 slots) was
        never freed, so after 64 bodies a new body took its hashed slot and two live bodies on one slot reset each
        other's gathered game time every frame - in bullet time / at high fps neither reached a 0.025 s step: they
        hung in the air. Now a full table reuses the slot updated longest ago. Not reproduced with a shot headless
        (the scratch shot missed: scratch/mv_rd_shot.py); run D checks a full table still steps a body.
  - [x] Knives x4 -> x15 (5d1ed77): 6-7 stabs = ~3 damage a stab = torso parts (factor 0.15-0.3), not the chest
        (0.6-1.2) the x4 was sized for; x15 = 45 x 0.15-0.3 = 6.75-13.5 a stab -> 2-3 stabs (a chest stab kills).
        test_damage expects 45 - it needs the rebuilt levels (not rebuilt here: the test install is shared).
  - [?] Silverballer slide: no .glb -> game mesh importer exists in tools/. The in-game Silverballer is your c47edit
        import in the hand-made C1_3 (Items/GunHardBaller/Hardballer + Hardballer_Slide), which the build copies into
        every level. Quickest: in c47edit import `Final Silverballer/Silverballer.glb` onto Hardballer and
        `Silverballer Slide.glb` onto Hardballer_Slide in C1_3; the build then carries both everywhere. Or should we
        write an importer (bigger job)?
Features (after the usage window resets):
- **.glb model importer** (owner, 2026-12-01: "I definitely want to be adding new guns in the future"): a tool that
  turns the owner's .glb models (mesh, UVs, textures, separate moving parts like a slide) into C47 meshes, so new
  guns go in without c47edit. First use: the unsilenced Silverballer = base without slide + separate slide
  (`source-art/HiRes/Hardballer/Final Silverballer/`), so the static slide on the base goes away.
- **Gun choice: Silverballer or the original Hardballer.** A default "original" option keeps the game's own gun as a
  high-res Hardballer instead of the Silverballer, with every text (shop, inventory, briefings) saying Hardballer to
  match. Installer switch; the Silverballer stays available as the other choice.
- Take-clothes animation skippable about halfway with movement.
- F1 toggles first person. I opens the laptop's inventory screen (view and inspect items).
- H switches shoulder. V cycles camera distance (3 levels: current = closest, farthest shows all of 47 with room).
  F2 = alternate camera modes: classic centred view and the game's own "toggle camera mode" (cinematic trigger
  cameras, e.g. the first level and all elevators). Add many more cinematic angles so the whole game can be played
  this way, with tank controls (A/D turn) in that mode, and a trophy for finishing the game in it.
- Fire mode (X): a click sound, and the weapon name shows (semi-auto) / (auto).
- An up-to-date key binds page in Options > Mouse & Keyboard covering every mod key.
- First person: 47's face clips in when sprinting forward and shooting; the camera height stays fixed when picking up
  a weapon instead of following his head.
- Draw distance a little further (grey distant objects pop in and out down the street outside the restaurant).
- Map: still feels off. Learn from later Hitman maps: doesn't pause the game, live target tracking, etc.
- Silverballer SD in the shop: 7febbb0 (not in 006) shows the owner's model; check again in 007.
Owner question answered in chat: Options > Sound "Use hardware" / "Use EAX".

## Playtest 005 feedback 2026-12-01 evening (your notes; playtest 006 due 19:45)
For 006 (sessions commit by 18:30):
- **ui**: number icons too large, overlap; number keys stop working once the inventory is open or after a scroll;
  tap E = default action (hold = menu); context menu scrolls with the wheel only (no W/S); no right-click body drop
  (B only); T = take disguise; action menu shows key hints "Drag (B)", "Take clothes (T)" from the current binds;
  hide the first-person mode text.
  -> done on `menus-gfx` (49a5b90, 0f87eb1, 94717ec, 0e07f69; tests wheel_items, key_squares, messages, hold_context,
  action_keys, take_clothes). Key hints: hints.rs rewrites the level locale's "Take clothes" / "Drag" in place once
  per level ("Take clothes (T)", "Drag (B)" from FastForwardKey / DragKey; ini KeyHints). Limits: English texts
  only; a body already dead in the first ~0.3 s of a level keeps the plain text; other entries (Pick up, Drop)
  have no hint yet.
- **levels-2**: guard warning subtitles stay to the end of the voice line (+1-2 s); option to turn subtitles off;
  binocular zoom sound stops at max/min zoom; laptop map: scroll back once then forward once at the same mouse spot =
  exact start view (now drifts); pan hand selected by default; restore the cut death music when 47 dies; shop
  Silverballer SD: use the owner's silenced Silverballer model (`source-art/HiRes/Hardballer/Silenced Hardballer/`)
  instead of the Beretta SD hires one, plus its sounds there (reload, shoot, hammer).
- **movement-2**: first person: looking far down jumps into 47's chest and the FOV pops in (gun too close); smooth
  it, allow lower and higher pitch, see 47's body when looking down (keep the full gun + arm when firing).
  - [x] Jump into the chest (session movement, `tests/test_first_person_pitch.py`): the first-person eye sits 30 cm
        ahead of the stock eye point (FirstPersonForward) and that offset was rotated with the pitch, so looking down
        sank the eye with it: at -50 deg it was 26 cm lower (114 cm above his feet = chest height, where his arms hold
        the gun) and 7 cm back - the "zoomed-in" gun. Now the offsets use the levelled view and the pitch only turns
        it: down to -75 deg the eye stays at 140-142 cm. The FOV itself was not measured (no change of it found in
        our code; the "pop" fits the eye sinking onto the gun).
  - [x] Pitch range: PitchMax 50 -> 75 deg up and down (c47menu.ini [Menu] PitchMax).
  - [?] 47's body when looking down: headless at -75 deg only the ground shows - his feet / legs are not in view
        from 27 cm ahead of him at 140 cm (and may not be drawn in first person); not changed. Gun + arm when
        firing: untouched (same view at level pitch).
- **graphics**: the fullscreen "Restart the game now?" box only shows after pressing the Windows key; it must come up
  in front by itself (players may not be computer-savvy), on Apply AND on OK.
- **saves / checkpoint (playtest 005, F9 load)**: the curtain showed (black, "Loading the checkpoint"), only the
  restart's audio leaked through (fine for now). Real bugs after the load: (a) the bodies of the guards killed
  before the checkpoint are gone; (b) the guards are alerted and shoot 47. Likely cause (not confirmed): the
  replay re-kills those guards with the scripts' Die native (checkpoint.rs ck_message 1) in the fresh level, so
  live guards see fresh deaths / bodies; then phase 2 moves the bodies, which may drop them out of the world.
  Not fixed for 006 (no safe fix without a repro). Goes into the full save/load plan: restore dead characters as
  already dead (H2SA-style serialized state) instead of killing them again, and restore the alert / alarm state.
- [x] **graphics**: the fullscreen "Restart the game now?" box only shows after pressing the Windows key; it must come up
  in front by itself (players may not be computer-savvy), on Apply AND on OK.
  Fixed 2026-12-01 (branch graphics, c47gfx lib.rs ask_restart): in fullscreen (game window WS_EX_TOPMOST) the game
  steps aside for the box - window non-topmost + minimised, a switched display mode set back to the desktop's, box
  without owner (MB_TOPMOST | SETFOREGROUND | TASKMODAL); after No the mode, window and topmost are restored. Windowed
  keeps the owned box. The box now also comes on Apply (it was asked only after Ok's ini write): apply_hook asks;
  Yes on Apply saves via the config writer first; a Cancel after an Apply-saved driver pick puts DrawDll back.
  test_graphics_restart: Apply case + fullscreen-like case (window made topmost in-process). NOT verified in real
  fullscreen / a real display-mode switch (headless can't): the owner should check it.
- **saves**: after the review fixes: the screen goes blank but 47's death sequence and the move back to the laptop
  still play.
Later (bigger):
- **Full save system** like Hitman 2 onwards: save from the menu at any time, load any earlier save (replaces
  checkpoints). Blueprint: H2SA's ZSaveGame serializer (tasks/OTHER_TITLES.md).
- **Options menu reflects the mod**: rebind the inventory number keys in Mouse & Keyboard; HUD size in Graphics;
  subtitles on/off; HUD auto-hide (nothing on screen by default except the centre dot, which can be turned off too;
  health stays up while in combat); key hints update with rebinds; controller glyphs.
  - [x] HUD auto-hide (ui session, 2026-12-01, plugins/c47menu/src/hud_hide.rs; tests/test_hud_autohide.py PASS):
        c47menu.ini [HUD] HUDMode=1 (0 = stock), CenterDot=1, CombatHoldMs=6000, WeaponHoldMs=3000. Calm = only the
        centre dot; the health box (HitmanLogo / Health / Armor) shows while 47 is hurt or anyone fires; the weapon
        box (ActiveGroup + AmmoDisplay) while the item menu is open and after a change of the item in hand or a shot
        of his. The ACTION panel, compass, item menu and subtitles stay the game's. Hidden = moved 20000 units off
        screen (vfunc 0x214 does not stick: the game shows AmmoDisplay again every frame); the dot = the 3D
        CrossHair object, hidden with vfunc 0x214. Shots counted in the FirstShotAccurate hook (installed for the
        HUD too; FirstShotAccurate=0 then = gap 1e9, stock spread). A fight without shots: the script native
        Ctrl.AttackingTarget (thunk 0xfd93a40, detoured) counts a guard going for 47 - tests/test_hud_fight.py: the
        guard attacks at 4.3 s, the health box shows, his first shot at 5.7 s. It is called once per attack
        decision, so a long chase with no shots and no new attack decision hides the box after CombatHoldMs.
        Not done: spec's CenterDot=2 (weapons only) and HUDMode=2.
  - [x] Options screens show the mod (ui session, 2026-12-01, plugins/c47menu/src/options.rs; tests/test_options_menus.py
        PASS, test_graphics_menu still PASS): Sound & Music "Subtitles" checkbox; Graphics "HUD size" (Auto, 1.00-3.00x,
        c47hud.ini via the new export c47hud_set_scale; laid out from the next level load as with Ctrl+=), "HUD"
        (Auto-hide / Always on), "Centre dot" (On / Off); Mouse & Keyboard "Item keys" panel (quick-key slots 1-7:
        click, press a key; Esc keeps, Backspace = none; a key another slot has is swapped). Live + saved at once
        (c47menu.ini [Menu] OptionsRows=1). Screens found by their sliders; rows drawn in the overlay (OpenGL only),
        clicks tested against the game's pointer. Keyboard / controller (tests/test_options_pad.py): the rows are
        targets of the arrows / D-pad (menu.rs nav_step), RB / LB or Tab jump onto them and back (the stock
        nearest-button rule rarely crosses columns, and Left / Right on a slider knob moves the knob), A / Enter
        = click, Left / Right on a value row = previous / next, B / Esc cancels a key capture. Not done: the
        spec's Post FX / camera / Mod & Controller pages, the TurnLeft/Right on 1/2 conflict note.
  - [x] Drag and Take clothes in the Item keys panel (tests/test_rebind_hints.py PASS; test_take_clothes,
        test_hold_context, test_action_keys still PASS): new c47menu.ini TakeClothesKey=84 (its own key now; at a body
        it takes, elsewhere the key goes on - T still holds fast forward), DragKey. A key one entry has moves to the
        other (swap). hints.rs v2 keeps where it wrote each text: a rebind rewrites "Drag (G)" / "Take clothes (K)" in
        place at once (checked first: still the plain text + our length), any key gets a name (Ctrl, F1, Num 4...).
        Bodies already dead keep the text they copied when they died.
  - [x] The spec's pages (tests/test_options_pages.py PASS; scratch/options_pages_shots.py for the look):
        Graphics "Post FX & camera >": FXAA, ambient occlusion (Off / Low / Medium / High), bloom (Off / Subtle /
        Medium / Strong), colour grade (Off / Half / Full), film grain, camera sway (Off / 25-75% / Full) - c47gfx.ini,
        applied at once (c47gfx_post_set now also turns the pass on if nothing was on at start; new c47gfx_sway_set).
        Mouse & Keyboard panel "More settings >": Mod & controller - first-shot accuracy, suspicion, suspicion meter,
        wait on death screen, number key (highlight / take at once), wheel items, number badges, steady turning,
        sprint any direction, free look (c47turn.ini), controller in missions, look speed, dead zone, rumble. Live
        where the plugins read the value as they go; "*" = from the next start. A page covers the screen: clicks, the
        arrows / D-pad and the wheel only reach its rows; Esc / B / Back close it. Not done: the spec's separate
        Mod & Controller hub button (it sits behind Mouse & Keyboard), per-strength sliders (fixed steps instead),
        controller button rebinding, glyphs. Note: with c47gfx loaded the headless harness's screenshot is taken
        before c47menu's overlay draws (frames are drawn; the pages show without c47gfx).
- **Vary repeating textures** on large flat surfaces (dirt, walls).
- **Destructible environments** pushed further, Kane & Lynch style. Wider goal: take the best of each IOI game.
- Theme: player customizability above all.

## Patdowns (session patdowns, branch `patdowns`, 2026-12-01)
- [x] C1_4 brothel door patdown (switch `brothel_patdown`; `tools/rr_patdown.py` + `tools/rr_frisk_anim.py`;
      `tests/test_patdown.py` PASS, `--stock` FAIL). Owner's design: with the invitation the pimp asks to search 47;
      walk away = no search, door stays locked; stay = he takes every gun and melee weapon, the fibre wire is never
      found; a guard disguise is waved through without an invitation.
      Findings:
      - The game's only patdown: C1_3 `C1_3_FrontDoorGuard` (Cheung Chau club front door), states
        GuardTheFront.GoStripHim -> StripSearch: `msg_DisableControls`, walks to 1.5 m, `PlayAnimWait("Frisk_Search")`,
        `SendCommand(rMyGuy, "MSG_REMOVEWEAPONSFROMINVENTORY")`, `PlayAnimWait("Frisk_Search_Ok")`,
        `msg_EnableControls`; triggered by CheckInsideEnter "HitmanClosingIn" when 47 wears RedDragonMember /
        BlueLotusMember; its line C1_3/Dialog/FrontDoorGuard/1/1G "So there you are! Let me just take your weapons!".
        Frisk_Search_Gun is a third (unused) clip.
      - Unused generic patdown VOICE sets (never played by any script): AllLevels/GuardsChinese/Frisk/1..3/1G,
        FriskNoAlarm/1/1G ("Okay - move on."); AllLevels/GuardsEuropeans/Frisk/1G..3G/1G (note the folder names),
        FriskNoAlarm/1/1G. Lines: "Sorry sir, this will only take a second." / "Please hold. I'll have to search you." /
        "Okay, you know the drill. I'll be quick about it." Audio is in the global Sounds/Speech/English.idx/.bin, so
        Dialog.ShowText plays them in any level.
      - Animations: body clips live in the level's Pack.ANM / PackRepeat.ANM (the .mor files are face morphs only).
        Frisk_Search (151 fr) / Frisk_Search_Ok (76 fr) / Frisk_Search_Gun are in C1_3's and C1_4's Skeleton 07 set
        (the guards' skeleton) and in no other skeleton there (other levels not listed; their Skeleton_07.mor has
        the Frisk face morphs, so probably the same). C1_4 PimpDaddy is Skeleton 03 (set 6; his own
        Skeleton 03\PimpDaddy.anm set is empty): PlayAnim("Frisk_Search") returned 0 for him. rr_frisk_anim copies
        both clips onto Skeleton 03 in the same Pack.ANM (same 25-bone biped; rotations as they are, bone lengths
        from his Stand_Relaxed, hips/root scaled 76.6/87.6); C1_4 now ships a full Pack.ANM (expanded against the
        global Repeat.ANM - added to the installer's backup list). Plays: 6.1 s + 3.1 s. anm_crouch_port still works
        on the result (its one FAIL, RR_Run_Back45_Right fidelity 0.67, is the same on main's build).
      - Brothel door: PimpDaddy (C1_4_Pimp.sdl, extends Guard), post PimpGuardPoint (3269, 0, 1770), door DDoor01_00
        (3300, 155, 1670) = iRefDoor = BrothelDoor, box CheckInsideBoxes/BrothelEntrance (3300, 100, 1800). Constructor
        ProtectDoor; WarnHitman: Item.GetRef(iRefHitman, "BrothelInvitation") -> DialogFriendly (ChangeOpenMsg
        OpenDoor2 + UnprotectDoor, for good) else DialogHostile (Hostile1-3). The invitation item: the bartender
        (C1_4_Bartender.sdl StartingPoint) creates "BrothelInvitation". Two more brothel doors from the restaurant
        side: AsianBodyguardLobby1 / AsianBodyguardCorridor1 (C1_4_HallRoomFlyerGuard.sdl, same invitation check,
        share scene int SomeSawBrothelInvitation) - not changed.
      - Inventory from scripts (probed, tools/scratch/patdown_probe.py): MSG_REMOVEWEAPONSFROMINVENTORY takes the fibre
        wire too, and once also the invitation, binoculars, sniper case and poison; a wire given back with
        Item.SetOwner was not in the inventory again (Item.GetRef 0 while Item.GetOwner said 47).
        Item.DestroyItem on a carried item aborts the script ("Irregular runtime error" -> "Invalid script opcode").
        Item.TransferItem(from, to, item) works (needs plain int variables: GeomObj.Ref() in a variable, as
        C1_4_HerbShopOwner). So the pimp takes each of the 16 C1_4 weapon items except CloseCombatPianoWire, plus
        SuitcaseSniper, into his own pocket (test checks the list against the level).
        Item.CreateItem + Item.SetOwner(iRefHitman, r) gives 47 an item (test hooks).
      - GSC: `"text" # bool` = "Signature mismatch for NIF call System.print()"; an expression as a NATIVE argument
        can also fail (`Com.SetSceneFloat("x", a + b)`: signature mismatch - pass a variable).
      - Test harness: the action key opens C1_4's brothel door only from ~35 cm (70 cm does nothing).
      Open: once open the door stays open (stock behaviour); the guard voice is not the pimp's.

### Patdown proposals (for the owner - not built)
  1. C1_4 restaurant-side brothel doors: AsianBodyguardLobby1 / AsianBodyguardCorridor1 (C1_4_HallRoomFlyerGuard)
     check the same invitation - same search there (Skeleton 07 bodyguards: the stock clips work as they are).
  2. C2_1 strip joint door: DutchGangMemberGuard01 keeps DoorStripJoint locked unless 47 wears gang clothes. Gang
     clothes = waved through, but a patdown first (European voice set; skeleton to check). Needs the levels session's
     OK (it is editing C2 guard AI).
  3. C1_2 Wang Fou: the Red Dragon guards at the restaurant door (C1_2_RedDragonMember WarnHitman; its ProtectDoor is
     commented out) - a patdown for a Red Dragon disguise at the front door.
  4. C3_1 hotel: TerroristGuard01 lets the bellboy / room service into the terrorists' room (DialogInit by suit,
     StepAsideRight) - frisk the "bellboy" before stepping aside; a found gun = alarm (FriskNoAlarm/IntoAlarm lines).
  5. C1_3 front door: the stock patdown itself could get the choice (walk away) and keep the wire, like the brothel.
  6. C4_3 mansion doors (MansionGuard, ProtectDoor + Repel lines): a soldier-disguise patdown at the mansion entrance
     (South American guards have no Frisk lines - Europeans' or text only).
  7. Generic (bigger): any C47 guard with a NoEntrance box could frisk a disguised 47 at random (WoA-style), using
     Frisk/1-3 + FriskNoAlarm and IntoAlarm ("He's packing!") when a gun is found.

## Playtest 004 feedback 2026-11-30 evening (your list, grouped by session)
Praise: Agent Smith's escape ("incredible ... first try"), the pause as he steps out of the restaurant; map zoom-in.

UI / window / menus (session ui, worktree menus-gfx; branch menus-gfx 2026-11-30 night)
- [x] FOCUS GRAB. Fixed (c47gfx focus.rs, `tests/test_focus_grab.py`, --stock = gates off FAIL). What RenderOpenGL
      did: while its clip flag (+299) is on, EVERY mouse move re-centres the real cursor (SetCursorPos in 0xfb99b10) -
      also while another program is in front and the cursor only crosses the game window; activation 0xfb99de0 =
      SetFocus + ClipCursor(client); button down 0xfb9b4f0 = SetCapture; window setup = SetForegroundWindow; nothing
      released the clip on deactivation. Now the renderer's (OpenGL / D3D / 3DFX) import slots for those 5 calls go
      through gates that call Windows only while a window of the game's process is the foreground window
      (SetForegroundWindow also before the game was ever in front = first start; ClipCursor(NULL) always). A watcher
      thread (10 ms) releases the clip and posts releases for held keys / mouse buttons when you switch away. Input:
      System.dll's only pump (GetMessageA import 0xffd31f4) gets a wrapper that turns key presses, mouse moves, button
      presses and wheel turns into WM_NULL while the game is behind (releases pass). Test on the hidden desktop (its own
      windows): in front 12 cursor re-centres pass and 47 turns -15 deg; switched away 0 calls pass (the renderer's
      SetFocus / ClipCursor blocked), 47 still, clip released once; --stock all pass, 47 turns +15. Harness: env
      C47GFX_ASSUME_FOCUS=1 for every test game (a game on the hidden desktop is never in front). NOT verified on your
      real desktop (tests never touch it): please alt-tab / click your browser while playing.
- [x] Run in background. Done (c47gfx, ini scripts\c47gfx.ini [Window] RunInBackground=1, BackgroundFps=30;
      `tests/test_run_background.py`, --stock FAIL = no frame in 10 s). The wait in the frame function (10 bytes at
      System.dll 0xffae130) -> `push ms; call [Sleep]; jmp 0xffae159`: frames run unfocused, Sleep(1000/fps) each.
      COST measured (C1_2, unfocused): 21.5 frames/s at 7 % of one CPU core (the 15.6 ms timer rounds Sleep(33) up);
      without the cap (the harness's jump) 643 frames/s at 133 %. Keys / mouse don't reach it (focus fix above).
      Harness: RR_NO_FOCUS_PATCH=1 leaves the frame function to the plugin. The headless game counted itself focused
      (count 1: it is the active window of its own desktop) - the test deactivates it first (count 0).
      Not checked: real fullscreen (OpenGL changes the display mode; Windows may minimise it on alt-tab).
- [x] Map zoom-out follows the mouse (c47menu laptop.rs map_anchor(out); `tests/test_map_zoom_anchor.py` part 3).
      The zoom holds the point under the cursor still: zooming in moves the view TOWARDS the cursor, zooming out AWAY.
      Zooming out now holds the point mirrored through the viewport centre still. Measured (wide): zoom in L vs R
      shift +110 px, zoom out +36 px (same sign = towards the mouse; the old anchor gives the opposite sign).
- [x] "Restart now?" on top (c47gfx ask_restart; `tests/test_graphics_restart.py` "box on top"). The box had no owner
      (MessageBoxA(0, ...)); in fullscreen the game window is WS_EX_TOPMOST (RenderOpenGL window setup: ex style 0x208)
      and stayed in front. Now owned by the game window (found by process + "ZSystemClass"; it is NOT on the thread
      that runs the ini writer), which Windows keeps above its owner. Measured: owner = game window, box above it in
      the z-order (before: owner 0). Not checked in real exclusive fullscreen.
- [x] Silverballer renamed (build_mod patch_locale, `tests/test_silverballer_names.py`): the loud one is
      "Silverballer" in the shop and the game; the silenced one, which was called "Silverballer", is now
      "Silverballer SD" (the stock pistols' style, "Hardballer SD"). QUESTION: OK, or another name for the silenced one?
- [x] Laptop money label "CREDIT" -> "MERCERS" (added to the list later the same evening; `tools/rr_laptop_mercers.py`,
      feature mercers_label, `tests/test_laptop_mercers.py`, --stock FAIL). Not a text: no locale key holds it (the
      locale's "Credits" entries are the main menu's credits button), and the laptop looks up no such key (shown-text
      capture on all five briefing pages, scratch/credit_text.py). The word is painted into the laptop frame picture
      LaptopFrame_03 (640x480, 256 colours, StateMain clip; its own copy in all 11 stock laptops + your 3 hand-made
      ones) at x 111..176, y 431..439 over "TIME". The build redraws only that box: the laptop's own Bank Gothic
      (BNKGOTHL.TTF from AllLevels/LapTopMain.zip, emboldened, 9 px caps, squeezed to x 111..181 so it ends before the
      LCD counter at ~187), CREDIT's ink colour, the LCD's gradient + dither rebuilt behind it; nearest colours of the
      picture's own palette, every other pixel and tile unchanged (changed tiles get a new crc32 tile word, as the HUD
      icon patch does). Installer: also backs up AllLevels/LapTopMain.zip (the build reads the font from it).
- [x] Silverballer model in the buy menu (2026-12-01; `tools/rr_laptop_silverballer.py`, feature silverballer_shop_model,
      `tests/test_laptop_silverballer.py`, --stock FAIL; screenshot test-results/laptop_silverballer/new.png). The (i)
      preview loads `Weapons/Hardballer_Hires` from each laptop's Items_hires.zip: one mesh, the stock hi-res Hardballer
      (1013 verts, length along x, muzzle -x, grip down -z). Your in-game Silverballer (c47edit import in C1_3:
      Items/GunHardBaller/Hardballer 555 verts + Hardballer_Slide 280) lies along z (muzzle +z, grip at z ~ 9), up +x.
      The build clones Hardballer_Hires as a sibling (Hardballer_Hires_Slide) and transplants frame + slide into the pair
      with c47_transplant's new target_of / vert_xform options: X = -z, Y = y, Z = x (determinant +1, faces keep their
      winding), scaled into the stock model's box (0.74 for the stock laptops) and centred; 9 textures come along. Laptops
      without their own Pack.PAL are expanded first (c47_unrepeat). Measured on C2_1 (stock laptop): the preview group
      holds Hardballer_Hires + Hardballer_Hires_Slide, the preview differs from stock by 12.9 grey levels on average, and
      by eye it is the Silverballer (engraved long slide, red sights, decorated grips), whole and the same way round.
      Your hand-made laptops (C1_1, C1_2, C4_1) already had the Silverballer frame as their hi-res model (identical
      bounds); they get the slide now too.
- [x] Weapon inventory hotkeys + squares (2026-12-01; your answer: 1 melee / fibre wire, 2 pistols, 3 SMGs, 4 shotguns,
      5 assault rifles, 6 sniper rifles, 0 misc; Half-Life 2 style). c47menu items.rs: 8 quick slots (1-6, 0, a spare
      Quick8 = off) with name patterns from HitmanDlc's item table (shotguns GunSawnOff* / RifleFranchi* /
      RiflePersuader*, snipers RifleR93* / RifleWalther* / RifleBlowgun* / SuitcaseSniper*, assault Rifle* minus those;
      "?" = every row no other slot takes, minus the holster / cancel rows). A key now only HIGHLIGHTS (the menu opens with
      the bar on the next item of that kind, again = the next one); the click takes it (ini QuickTake=1 = the old
      instant take). `tests/test_quick_items.py` rewritten: 1 -> fibre wire, 1 -> a knife, 2 -> Beretta SD, 2 ->
      Hardballer, 3 -> Uzi, 0 -> a non-weapon; each time the menu is open with hands unchanged, then the click takes it.
      Squares: c47menu inv_squares.rs (ini KeySquares=1): the worker caches every shown row's layout rect + digit
      (~40 ms), the overlay's SwapBuffers hook draws a framed square with the digit left of each row (OpenGL).
      `tests/test_key_squares.py`: 25 squares on C1_4's giveall menu, every digit = the row's class, frame + inside
      pixels in the screenshot; checked by eye at 640x480 and 1280x720 wide. Keys 1 / 2 no longer turn 47 (Mouse 4/5
      does; it now posts the turn key with virtual key 0 so the quick-key handler can't take it).
- [x] Mouse 5 = turn right, Mouse 4 = turn left (c47menu mouse_turn.rs, ini MouseTurn=1; `tests/test_mouse_turn.py`).
      Holding a side button posts the game's own TurnLeft / TurnRight key (down / up), read from Hitman.cfg: the LAST
      mapping of the action counts (this install lists 75/77 first and 2/3 later; posting 77 turns nothing, 3 does).
      Measured: 30 frames held = -145 / +145 deg, same as the key; stops on release. To free 1 / 2: delete the
      TurnLeft / TurnRight lines with SCode 2 / 3 in Hitman.cfg (the plugin then uses the keypad ones).
- [x] Mouse-wheel delay (c47menu items.rs). (1) Context menu: the WheelItems branch of the window hook took EVERY
      notch in a mission, so the open context menu never got one. A stub on CUI (vtable 0xfeb1fb4) slot +0x1c records
      the UI object; while its CrossHairSelection (+0xc) has byte +4 = open, the wheel goes to the game
      (`tests/test_ctx_wheel.py`: open -> the game's wheel accumulator +0xa9d moves 120, closed -> WheelItems).
      (2) Item wheel: its waits were fixed ms (first step >= 130 ms after the notch, then 50 ms a step); each now ends
      after 1-2 frames (CUI updates counted by the stub) or the old ms, whichever is first (~25 ms to the first step,
      ~12 ms a step at 165 fps). test_wheel_items / test_quick_items still PASS. The engine itself makes ONE step per
      input poll however many notches came in (0xffa1dc0: index = acc / 120 -> MW_UP/DOWN once) - not changed.
- [x] Hold E = context menu, W/S scroll it (2026-12-01; c47menu ctx_hold.rs, ini HoldContext=1, HoldContextMs=200;
      `tests/test_hold_context.py`, --stock FAIL). The stock menu opens with ActivateContext = the RIGHT mouse button
      (action table 0xfee2e2c) and still does. With a menu available under the crosshair ([CrossHairSelection +0x15] > 0,
      +0x69 == 0): E is held back; released within 200 ms = passed on (the HUD's default action, as before); held =
      the game's own right click is posted (open). While open (either way) W / S become wheel notches (the game's own
      scroll path) and never reach 47; releasing E posts the left click (= Select, chooses). Posted buttons must stay down
      for frames: down + up posted together opened nothing (measured); they are now released 2 frames later (CUI update
      count). Measured (C1_2, 47 at a fresh body, view tilted onto it): E held 0.6 s -> open; S / W -> "Cancel" / "Take
      clothes", 47 moved 0.0 cm; release on "Take clothes" -> 47 wears 'RedDragonMember' (was 'Hero'); the right button
      still opens it. Note: there only "Take clothes" and "Cancel" can be highlighted ("Pick up UZI" never is - the
      stock wheel toggles between the same two), so W and S look alike on that menu.
- [x] Console text bigger at high resolutions (c47gfx focus.rs console_font, ini ConsoleScale=0;
      `tests/test_console_font.py`, --stock FAIL). The console is RenderOpenGL's own 5x6-pixel MiniFont in real
      pixels; device [[0xfba7274]+0x74] keeps the scale at +0xf3 and glyph size +0x123 / +0x127 (setter 0xfb97740 =
      console variable r_font_size). Set once per device to max(1, height / 480): measured 1920x1080 -> x2 (10x12
      glyphs, test-results/console_font/1080.png), 640x480 -> x1; 1440p -> x3. Only raised (no buffer resize).
- [x] Screen shake option (c47gfx sway.rs, ini ScreenSway=1/0 + SwayStrength, feature camera_sway;
      `tests/test_screen_sway.py`, --stock FAIL). Your answer (2026-12-01): yes, the sway is the shake - reduce it and
      add an off switch. Now: half the size by default and no sway at all when off. The two sway sums of each camera
      (6 sites `faddp; [fadd st0,st0;] fstp [ebp-x]`, no jump lands inside them) jump to stubs that multiply by
      SwayStrength / 100 before the store (default 50; ScreenSway=0 or camera_sway = no -> 0, the view stands still,
      no frozen offset). Measured (C1_2, 47 standing, the view position at [camera +8] +8 fitted to the sway terms):
      gain 1.414 at 100 %, 0.707 at the default (= 0.500 of it), 0.000 off; speed 0.300 / 0.306 rad/s at 30 / 120 fps.
      Menu toggle: not in the game's Options screens - their checkboxes are built one by one in each screen's own setup
      code (Graphics: 0xfd2a060) with no spare one, so a new box means building a new widget there. The installer
      window shows camera_sway as a checkbox (it lists every features.ini switch).
      Before (2026-11-30): There is
      no explosion / hit shake in the engine (static search: no shake strings, no random camera offsets). What moves
      the view is a handheld sway on the follow camera (+-2 cm), the dialogue and activation cameras (+-4): four phases
      that grew a FIXED step per frame - 4x faster at 120 fps than at 30. Its 12 `fadd` operands now point at steps x
      (frame time x 30): measured phase a 0.300 rad/s at 30 fps and 0.323 at 120 (stock 0.300 / 1.188); ScreenSway=0
      = 0.
- [x] F9 = quick load (checkpoint), F10 = restart (twice) (c47menu defaults + build_mod c47menu.ini:
      CheckpointLoadKey=120, QuickRestartKey=121). F10 comes as WM_SYSKEYDOWN; its key-up is swallowed (else Windows
      puts the window into menu mode and the game loop stalls). `tests/test_quick_restart.py` (posts F10 as a system
      key) and `tests/test_checkpoint.py` (F9) PASS. Shift+Tab fast restart: not looked into yet.

Camera (session camera)
- [x] First person still completely broken, as described before (mouse left/right, walking direction).
      FOUND + FIXED 2026-11-30 (branch camera; c47menu first_person.rs FP_FOLLOW + fp_level, `tests/test_free_look.py`
      item 1, `--fp0` = the old distance, FAIL). Reproduced in your setup (`tools/scratch/cam_real_mouse.py`: copy of
      the test install with your playtest-004 inis, plugins, Hitman.cfg, Hitman.sav, dsound ASI loader, h1w at
      1920x1080 / Resolution 800x600, DPI aware, real-time frames at 166 fps; SetCursorPos / ClipCursor recorded instead
      of stubbed, a 1000 Hz "mouse" moves that emulated cursor by raw counts, clamped to the clip rect, one
      WM_MOUSEMOVE pending at a time like Windows): classic +-19.8 deg = 47; first person 47 -39.7, VIEW 0.0, frozen at
      yaw +90, pitch 0 - walking went 47's way, not the view's. Cause: the follow camera eases its distance +0x51 to
      the target [esi+0x55] by x 0.909 PER CAMERA FRAME (0xfce7172, 0x0feb17f8) and only stops when it falls below
      the target - with first person's 0.0 it shrank forever until the look direction degenerated. Counted in frames:
      ~2 s after V at 165 fps, ~45 s in at the tests' 30 fps lockstep; every earlier test / probe looked within
      2-12 s. With a 0.5 cm target the view followed 47 exactly. Now the first-person target is FP_FOLLOW = 4 cm (added
      back to FirstPersonForward: same eye point). A non-zero distance brought back the stock camera's own tilt from its
      height / elevation (vertical mouse with a weapon drawn): +330 counts = -45 deg instead of our -26, bullets
      +33 / -31 instead of +20 / -18 - so in first person the hook levels the stock view (forward / right projected
      to the ground, up = world up) before our pitch. Your setup now: view = 47 = -39.7 / +39.5, pitch -26.6 per 332
      counts (= PitchSpeed 8), test_mouse_look 0.064 deg/px both ways, test_first_person_aim +1.2 / +19.8 / -18.2.
      Probe artefact to know: the emulated cursor starts at (0,0), so the first move is a jump (as with a real cursor
      left anywhere on screen). The 1000 Hz probe ends in a C1_2 script event ~28 s in that turns 47's input off and
      stops the camera update (hero+0x8a6 = 1, state bit 0x200) - stock behaviour, also in lockstep.
- [x] Mouse always moves the camera: never wait for 47's body/animation. Free 360 camera during animations, like the
      later games. DONE 2026-11-30 (branch camera; c47turn camera.rs FREE LOOK, c47turn.ini [Camera] FreeLook=1,
      `tests/test_free_look.py` item 3, `--old` = FreeLook 0, FAIL). Why the camera waited: the mouse reaches the
      classic / first-person view only through 47's yaw (the follow camera's heading comes from his matrix), and
      that turn is lost whenever he can't take it - his input handler is off during actions (player vfunc 0x6a8 /
      0x6ac: counter hero+0x8a6, byte hero+0x8a1; the handler still consumes the mouse delta), the picker (player
      vfunc 0x8d8 = 0xfdeae00, the only place hero+0x2e59 becomes a yaw) is skipped while vfunc 0x900 (0xfde98a0,
      state bit 0x20000) holds and ignores turns while Falling (0x2000), root-motion animations (vfunc 0x4dc) replace
      it. Now (classic mode and first person; UNLOCKED mode unchanged) the camera keeps its own heading CH, turned by
      the raw mouse every camera frame (same scale as 47's own turn), the hook rotates the camera's copy of his matrix
      to it, and in his input hook his mouse turn is dropped and replaced by "turn to CH" (the whole gap from his live
      heading +0x8c4, at most 30 deg an input frame). Turn keys still turn him and the camera with him; a heading jump
      > 45 deg a frame (teleport, checkpoint) moves CH along; a new hero (level) starts behind him. Measured: input
      off, +600 px -> camera -19.2 deg, 47 0.0 (stock: camera 0.0); input on -> 47 -19.2 within 1.5 s. Real time in
      your setup the same (-19.8 / then 47 lines up). Fibre wire: the strangle's own free camera (GC_YAW) steps aside;
      the camera now STAYS where you looked and 47 turns to it once the drag pick-up lets him (-76.8 = camera's -76.8,
      ~100 frames after the strangle); `test_garrote_camera` checks that instead of the swing-back.
      Open for you: does he ever turn unasked (after cutscenes, ladders, doors)? FreeLook=0 = old behaviour.
- [x] Bullet time (Scroll Lock): up/down look is fine but left/right is much slower. FIXED 2026-11-30 (same change,
      `tests/test_free_look.py` item 2). The key is the stock "SlowMotion" action (HitmanDlc mission loop, checked next
      to ShowMap / ShowStatus; name string 0x0fee5398): it toggles the time scale sysinterface +0x398d between 1.0 and 0.1. 47's turn runs in game
      time, our first-person pitch reads the mouse directly. Measured (lockstep, first person, deg per px across /
      up-down): FreeLook 0: normal 0.064 / 0.064, bullet time 0.050 / 0.064 (not measured stock at 165 fps);
      now 0.064 / 0.064 in both (real time in your setup: 0.0133 per count across = normal speed). The camera heading is real time now, so the classic view too.

Movement / actions (session movement)
- [x] All 3 sprint-backwards animations (back, back-left, back-right) play too slowly. FIXED 2026-11-30 (branch
      movement, c47turn run_clips, `tests/test_sprint_omni.py` thresholds raised). The picker (0xfdeae00) scales 47's
      move vector to the playing slot's double +0x1c (0xfe76e80) = the clip's root motion per frame (stock Run_Backward
      146.2 cm / 25 frames = 5.85 -> his 175 cm/s). run_clips wrote the RR clip's handle, frames and root motion but
      left +0x1c at the stock clip's value, so RR_Run_Backward (214.8 cm / 16 frames, 336 cm/s natural) moved at the
      back-pedal's speed with its legs at about half rate. Now +0x1c = |root| / frames of the RR clip
      (`scratch/mv_runback.py`, `mv_slotvary.py`). Measured C1_4: back 215 -> 360 cm/s, back-left 216 -> 355,
      back-right 227 -> 351; the straight strafes come DOWN 611 -> 400 (their clip's own rate; before they were faster
      than the forward run, 573). Forward diagonals and walking unchanged. c47turn.ini [Move] RunRateFix=0 = before
      (test switch, not in the shipped ini). The test turns 47 round for the back / left runs (the street wall behind
      his start was reached inside the window at the new speeds).
- [x] Garrote must play through: mid-strangle you could pick up the victim's pistol and skip the rest. FIXED
      2026-11-30 (branch movement, c47turn Garrote PlayThrough, c47turn.ini [Garrote] PlayThrough=1,
      `tests/test_garrote_full.py`). The wire plays 47's clip "Carrot" (slot +0x2e21, clip frames 110..255 = 145 at
      25 fps, 5.8 s; `scratch/mv_clip_info.py`), but the strangle registers its end callback (0xfdf2250 -> 0xfde7d70
      clears bit 0x8000000) at clip frame 100 (`push 100.0` at 0xfde8198): the last 1.8 s played with 47 free, and any
      action (pickup, take clothes) replaced them. The earlier tests patched garrote_drag in, which starts the drag
      right there and hid it; players have it off. Now the push reads the clip's last frame - 2 (143; Carrot_Dummy
      0xfde7d33 80 -> 113, Poison 0xfde817b 40 -> 62), so the bit and NoActionBreak's refusals cover the whole clip.
      Test (no drag, as players): action at frame 130 -> stock Carrot cut at 132 frames (Change_Clothes), fixed 174
      (bit 172 frames, the action dropped). Walking never cut the tail (stock too). With the drag patch the drag still
      starts (test_garrote_camera / _action PASS; strangle 171 frames there now).
      Note: the action list can't be scrolled in the mod at all - c47menu's WheelItems takes every wheel notch (the
      "wheel broken in the context menu" item for session ui). How the game reads the wheel: RenderOpenGL adds each
      WM_MOUSEWHEEL delta to sysinterface +0xa9d, system.dll 0xffa1dc0 turns its change into MW_UP / MW_DOWN; adding
      +-120 there from a test did NOT move the action-list selection in a quick try (`scratch/mv_wire_pick.py`).
- [x] Putting on a disguise still finishes instantly if you move during the animation. FIXED 2026-11-30 (branch
      movement, c47turn reloc5, `tests/test_rebased_hooks.py`). Cause: HitmanDlc often loads at another base (seen
      0x13f90000, 0x0f8b0000, 0x140d0000 - whatever else sits at 0x0fcc0000: ASI plugins, h1w, the crash catcher), and
      c47turn's byte checks for the disguise start sites (`push "Change_Clothes"`, 0xfdd9908 / 0xfdd9f0f) and the
      strangle pickup refusal (`push 0xfead02b` at 0xfd9b030) compared ABSOLUTE addresses at their preferred-base
      values: after a rebase the check failed, c47turn_disguise_state = -1 / garrote action = -1, and the hooks stayed
      off (no disguise hold, no pickup refusal - also behind the garrote report above). Probably also the old note
      "c47turn counters stay 0 with the crash catcher attached": the load address varies from run to run.
      Now the expected bytes are relocated. Harness: C47_REBASE_DLC=1 reserves 64 KB at 0x0fcc0000 before the game
      runs, so HitmanDlc is always rebased. Test: all four plugins, normal vs rebased run - c47turn's hooks in both,
      c47menu_state (1310719) and c47gfx_state (767) identical (so their checks are rebase-safe), and
      test_disguise_noskip passes rebased (0 cm at 1 s / 8 s, 327 cm at 13 s). The playtest-004 c47turn.asi reports
      disguise -1 / pickup -1 when rebased. The inputs the owner may have used were all tried with the playtest plugin
      set at the preferred base (`scratch/mv_disguise_inputs.py`: walking into the action, strafe, sprint, mouse,
      Ctrl crouch, holster, quick item 3): 47 stays put for the whole 9.5 s clip in each, so the rebase is the cause.
- [x] B = drag a nearby body (new shortcut). DONE 2026-11-30 (branch movement, c47menu keys.rs DragKey=66 + c47turn
      Drag section, `tests/test_action_keys.py`). c47menu's window hook counts B presses (export c47menu_keys[0]) and
      eats the key; c47turn (game thread, 47's input hook) acts on each new press: dragging (state 0x600000) -> hero
      vfunc 0x934(0) lets go; else the nearest dead body within 160 cm -> vfunc 0x934(body) (0xfddec70: state 0x200000,
      MSG_DRAGSTART - where the action list's drag ends up too: message [hero+0x971] -> 0x934). Bodies = the track-link
      objects (vtable 0x0feca998) in ZSysMem's object table, dead = [obj+0x76e] == 1 (exactly the IsDeadBody native
      0xfdfe840), position [[obj+0x44]+8]. Test (C1_2, NPC killed, 47 25 cm away): B -> dragging, walking back 142
      cm/s (drag speed; 233 free), B -> let go; 5 m away B takes nothing. Not while strangling / falling.
      Known limit: a ragdoll's root ([geom+8]) doesn't follow the body while it is dragged, so after a long drag B
      may not find the body again until 47 is near where the drag started (the engine's own action list still works).
      [?] for you: in the stock Hitman.cfg B was ALSO the laptop key - B is now drag only, the laptop stays on F1
      (c47menu.ini DragKey=0 gives B back). The controller's laptop button is unchanged.
- [x] Dual wield: the modifier moves from Ctrl to Tab (away from crouch). DONE 2026-11-30 (branch movement, c47menu
      keys.rs DualKey=9, `tests/test_action_keys.py`). C47's dual wield = the item menu's "MultipleSelection" action
      (hold it, pick two pistols; CUI inventory 0xfcf568d), default key VK_CONTROL (HitmanDlc default action table,
      entry 0xfee2f11: {name, type, key string, 0x0fedf9b0, 0}, 20 bytes each). Repointing that entry's key string at
      the table's "VK_TAB" (tried in c47turn) changed nothing: the input manager parses the table into heap copies
      while HitmanDlc loads, before any plugin thread runs. Now c47menu passes Tab to the game as Ctrl (VK 0x11, scan
      0x1d; c47menu's crouch hook never sees it). Test: the input manager's own MultipleSelection query (vfunc 0x24 of
      ZSysInterface +0x37b1) answers 1 with Tab held (stock 0). Ctrl still works as before (not removed).
- [x] Scopes: a long fast wheel scroll gives jittery zoom sounds/camera. Accept more wheel input per notch. FIXED
      2026-11-30 (branch movement, c47menu camera.rs scope_wheel - camera session's module, one block added;
      `tests/test_scope_wheel_burst.py`). Every WM_MOUSEWHEEL counted as a notch and the binoculars TOGGLE their zoom on
      each one (start / stop, each with its sound), so a flick of N notches started and stopped N times; fine-step
      wheels (delta < 120 per message) toggled on every message. Now deltas add up to whole notches (120), and notches
      in the same direction less than 250 ms (game time) apart are ONE input. Test: 8 notches in 8 frames -> zoom keeps
      going in (before: stopped again at once, 0.384 -> 0.384); 4 x delta -30 = one notch -> stops (before: 4 toggles,
      zoomed back out); sniper: 6 fast notches -> one level. test_scope_zoom still PASS. Export c47menu_cam[11] =
      whole notches seen.
- [x] Bullet time also on F; expand it (see wishlist: meter that charges with kills). F DONE 2026-11-30 (branch
      movement, c47menu keys.rs BulletTimeKey=70, `tests/test_action_keys.py`): F is passed on as Scroll Lock (VK_SCROLL,
      scan 0x46) = the engine's own "SlowMotion" action (default key table: SlowMotion = VK_SCROLL; handler 0xfd06e3e
      toggles ZSysInterface +0x398d between 1.0 and 0.1). Test: F -> 0.10, F again -> 1.00. F's own default action is
      the cheat-only "BackToLife". The meter (wishlist) is not started.
- [x] Bodies shot in slow-mo freeze in mid-air: gravity must always apply. Investigate physics active 24/7 (report the
      performance cost) or a longer physics-active timer. FIXED 2026-12-01 (branch movement, c47turn Ragdoll section,
      c47turn.ini [Physics] RagdollTime=1 RagdollSmooth=1, `tests/test_ragdoll_slowmo.py`).
      Headless ragdoll found: the scripts' native BecomeRagDoll(px, py, pz, dx, dy, dz, force) (HitmanDlc 0xfe009f0,
      thiscall on the NPC, one pointer to the 7 floats; force x 0.1 clamped to 1..7) enables his "ZIKLNKOBJ_RagDoll"
      and sends "RagDollHit" - the test pushes an NPC up with it. (The Die native only plays a death animation.)
      The body simulation (0xfe59660, Verlet particle body; 16 particles at [[obj+0x14]+0xf], 0x39 bytes, pos +0xc)
      was frame-bound twice:
      1. the sleep test counted FRAMES (energy a13 = a13*0.9 + E, threshold a12 *= 1.002, sleep after 20 still frames
         or when the 1000-step count [+0x44] runs out; tail block 0xfe59f19..0xfe59f75): at 165 fps x 0.1, 1000 frames
         = 0.6 s of game time. Measured stock: the pushed body froze 400 cm up in bullet time, 49 cm up at 300 fps.
      2. the step (0xfe63ff0) is tuned for 0.025 s: velocity = (pos - old) * (1 - 0.01 at 0xfef7b9c) PER STEP and
         constraint corrections become velocity / step time. Smaller steps are another simulation (push peak 342 cm at
         30 fps; with 0.0125 / 0.0167 / 0.02 s steps 890 / 548 / 434 cm, `scratch/mv_rd_minstep.py`); with the stock
         damping at 1650 steps per game second bodies only floated down.
      Now each body gathers game time and is stepped in whole 0.025 s steps (rest carried over; hook at 0xfe59e7e where
      the frame's dt is stored), the sleep test counts game time (n = the frame's simulated time in 30-fps frames:
      a13*0.9^n + 10E(1-0.9^n), still += round(256n) vs 20*256, a12*1.002^n; the five 1000s are 256000), and between
      steps the body is DRAWN blended between its last two step states (rd_tail writes the blend into the particles at
      the end of the update; a wrapper on the update's only call, 0xfe54ae0, puts the true positions back before it).
      Test, pushed body: 30 fps peak 342 cm, 165 fps x0.1 361, 300 fps 359; all lie on the ground (-5 cm) and sleep
      there; bullet time drawn moving on 98 % of frames (it steps every ~41 frames). Stock: 400 / 49 cm up, frozen.
      Note: at 30 fps stock simulated only 0.025 s of each 0.033 s frame (75 % speed); bodies now fall at full game
      speed at every frame rate (a third faster than stock at 30 fps, the same as stock at 165 fps).
      Cost: at most one 0.025 s step per 0.025 s of game time per awake body - never more than stock at 40+ fps, fewer
      steps at high fps / in bullet time (the blend is 16 particles x 3 floats per frame). Bodies still go to sleep when
      at rest, so not "24/7" (the count value -1 would do that; not needed now).
- [x] Bullet decals and all damage last much longer (bodies and 47). DONE 2026-12-01 (branch movement, c47turn Decals,
      c47turn.ini [Physics] DecalSeconds=300, `tests/test_decals_long.py`) - NOT seen on screen yet (see below).
      A bullet hit's handler (HitmanDlc 0xfdd76d0, a projectile vfunc) collects the decal-taking objects (class mask
      bit 0x200000) in a 2 m box round the impact (scene vfunc 0x3c4) - or the hit character - and for each either
      creates a "BulletHole" registered with EngineData's decal manager ([sysinterface+0x59] vfunc 4 = 0xff645d0 ->
      0xff75530) or calls the object's vfunc 0x454. The manager's update (0xff75990..) fades an entry from 5 s after it
      was made (double 0xff90480 = 5.0 at 0xff75bcf / 0xff75bde, x [0xff904a0] = 0.2) and deletes it at 10 s
      (0xff90490 at 0xff75ac4); more than 50 on one surface (cmp eax,0x32 at 0xff7558e) start the oldest fading
      (0xff755da). Those five operands now point at the plugin's doubles: fade from 300 s over 10 s; the limit is 127.
      Test: live operands 300 / 300 / 300 / 310 / 0.1, limit 127 (stock 5 / 10 / 0.2 / 50), shots run fine.
      Not verified: a hole fading. In every headless set-up tried (street, restaurant wall, the door guard; silenced
      pistol and SMG) the handler ran but its box query returned NO decal-taking object, so no hole was ever made
      (`scratch/mv_decal_path.py`, counters on both branches and on the class test). Bodies: characters' geometry has
      class mask 0x100001 (no 0x200000), and no other damage timer was found - question to the owner in the checklist.
- [?] Tie clips into the shirt on death. LOOKED AT 2026-12-01 (branch movement), not fixed - need to know whose tie.
      47's tie is its own cloth simulation, separate from the body: HitmanDlc 0xfe65330 ("MoveHeroTie" profiler tag;
      a Verlet step with its own damping 0xfef7be4 and gravity 0xfef7bec, dt capped at 0xfeb1878, then collisions via
      0xfe63eb0 against points from 0xfe50020 / 0xfe50180), driven from 0xfe50670 (mode +0x5d: 4 / 5 / default); when
      a step fails it re-runs 20 small steps (up to 500 times). NPC ties (guards in suits) are part of their skinned
      meshes and follow the ragdoll's bones. I could not watch 47 die headless: the game's own fatal-hit route (health
      0, vfunc 0x920(1), as QuickRestart) shows the white death screen at once, also at time scale 0.1
      (`scratch/mv_tie_death.py`). QUESTION in the checklist: whose tie (47 or a guard in a suit), which level, and
      when (while falling, lying still, being dragged)? A screenshot would settle where to look.
- [x] High-fps bugs (physics?): check. FIXED 2026-12-01 (branch movement): bodies (ragdolls, dragged bodies) slept by
      FRAME counts and stepped with frame-sized steps - see "Bodies shot in slow-mo" above (same fix, same test, its 300 fps
      run). Already fixed earlier: glass / debris (DebrisGravity), the C1_4 skylight; camera / turn speeds are per mouse
      count, not per frame. Anything else you saw at high fps (what, where)?

Levels / AI / saves (session levels)
- [ ] **Discrete saves (spec: tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md section 8; branch saves, c47menu saves.rs)**.
      Research 2026-12-01: the engine has NO mid-mission save of its own (see "In-mission save / load" below: raw
      memory snapshots are a dead end - NT heap fail-fast). The only working restore is our checkpoint route
      (checkpoint.rs): save = a structured record (47 pos/matrix/health/armour/outfit, items + reserve ammo, dead NPCs
      by group name + body pos/matrix), load = the game's own restart (47 dies -> death screen -> briefing laptop ->
      OK, under the black curtain) and a replay on the game thread. A direct scene switch ends the process, so a
      discrete save CAN'T avoid the restart either - it reuses the mechanism: a save = that record copied into a
      numbered slot file (+ what checkpoints don't keep yet), a load = the slot copied into CK, then ck_load.
      Split in checkpoint.rs: ck_capture(nv, &mut Ck) (the record only - no checkpoint file, no counters), so a save
      never overwrites the respawn checkpoint. A loaded save becomes the in-memory checkpoint (a later respawn goes
      back to it; c47_checkpoint.bin is not touched).
      Extra state in a save v1: every LIVING character's position + matrix (placed with vfunc 0x5a0 after the
      checkpoint replay; they then walk their routine from there - their script state is not restored).
      Not in v1 (research left): scene ints/floats (store found, see below - no path from a global yet), doors,
      alarms / escorts in progress, script states, clip ammo, mission money (only changes at mission end: the
      restart keeps it). Only this mission's saves (of the current difficulty) are listed: a load from another
      level would need a level switch - same wall as above.
      v1 BUILT 2026-12-01 (saves.rs, feature saves, `tests/test_saves.py`): F6 screen over the mission with time
      frozen (engine time scale ZSysInterface +0x398d = 0.0001, like FastForward's) and the game's key polling muted
      (system.dll's GetAsyncKeyState import wrapped: it polls keys too, eating window messages is not enough; drawn in
      the SwapBuffers hook, input through actions), slots <game>\C47Saves\m<fingerprint>_NN.sav + 160x90 .bmp
      (glReadPixels of the back buffer, one sampled row at a time, every 2 s while no menu is up), limits Easy
      unlimited + autosave / Normal 5 / Professional none. Measured: game time 32.400 -> 32.400 over 1 s with the
      screen up; 47 4 cm from the save, health 90, the NPC dead at the save dead again, the one killed after it
      alive, 22 living characters placed, 9 of 9 that had walked > 3 m back at their saved spot (1-18 cm standing,
      90-160 cm for walkers that move on at once). Living characters: matrix + pos from their own vfunc 0x190
      (&mtx, &pos), ret 8 - what SetAbsolutePosition 0xfdff020 reads from its reference and hands to 0x5a0; the
      track-link +0x8c4 matrix bodies use is garbage on the living (NaN positions; scratch/npc_matrix_probe.py).
      Dead ends: opening the game's pause menu under the screen (an Esc via the window procedure) - no menu pointer
      came up in the mission and the next Esc made the game quit ("Execute Pop Scene", "At Exit").
    - Review fixes (Antigravity, tasks/REVIEWS.md): the screen now freezes any running time scale (bullet time 0.1
      was left running behind it) and gives the same value back on close; the Autosave row offers Load / Delete
      only; load phases 2 (restart) and 4 (placing) time out after 60 s / 5 s (SV_ERR 7 / 8) instead of blocking F6.
- [ ] **Full save system (owner after playtest 005, 2026-12-01; branch saves): save from the menu at any time, load
      any earlier save, like Hitman 2 onwards - replaces checkpoint-by-replay (F5/F9) and the v1 discrete saves.**
      PLAN (written before building; status at the end of this entry).
      Why not "no restart at all": a raw memory snapshot is a dead end (2026-11-29 spike, see In-mission save / load:
      the NT heap fail-fast kills the process), and C47 cannot bring a dead character back or re-create a level object
      in place. So a load is still "fresh copy of the level + structured restore", the way H2SA's ZLoadGame
      re-applies per-object records to a freshly built scene. What changes is (1) how the fresh copy is made and
      (2) that every object is restored to its saved state instead of being re-killed in front of everyone.
      L. Load route (spike first, then pick):
         L1. no death / laptop: the scene changes go through EngineData's deferred scene queue (the
             "Execute Push Scene" / Pop Scene loop near EngineData 0ff6xxxx, records with a pending flag at +4 and
             a pop/push flag at +5, run once per frame at a safe point). Calling [sysi+0x59]->vfunc 0x88 mid-frame
             ended the process (restart_probe.py) because it bypassed that queue. Find what the laptop's restart OK
             queues (StatePreScene for the same level) and queue the same from the game thread: one loading screen,
             no death sequence, no laptop.
         L2. fallback: today's route (rs_kill -> death screen -> laptop -> OK) under the curtain, with the game's
             sound muted while the curtain is up (playtest 005: only the audio leaked through).
         Either way the restore runs while time is frozen (time scale +0x398d = 0.0001, as the F6 screen does) on
         the first frames 47 exists, and only then lets the world run.
      S. What a save holds (H2SA's ZSaveGame classes mapped to C47; * = already in v1 / checkpoints):
         1. 47: position + matrix*, health* / armour*, disguise*, inventory + reserve ammo*, clip ammo, item in
            hand, sneak / crouch state, the body he drags (drag.rs) or the item he carries.
         2. Characters (track-link objects, VT_TLO, matched by group name*): alive / dead; position + matrix*
            (vfunc 0x190 / 0x5a0); health; weapon drawn; alertness = vis range (Msg_SetVisRange: 30 m relaxed /
            50 m alert, the TLO's range field), current target (script iRefTarget), the script's current state name
            and its member variables (GSC VM: research, H2SA's REFTAB / LINKREFTAB = the reference tables to copy);
            disguise stripped (clothes taken).
         3. Bodies: dead + position*; restored as ALREADY dead, not killed again (see K below); clothes taken;
            "found" (a guard examined it: Guard.sdl ExamineBody) so a found body is not re-reported.
         4. Doors (H2SA ZGEOM_Action "Open door" / keyhole): open / closed / locked, per door object.
         5. World items (ZGEOM_Inventory, dropped / picked-up objects): which level items are gone (picked up),
            which were dropped and where (weapons dropped by the dead included).
         6. Alarms and mission state: scene ints / floats (Com.Set/GetSceneInt/Float; the store is found, the path
            from a global is not), mission-control script states (objectives, targets dead), level alarm.
         7. Time: mission clock (System.GetTime restarts at 0 on a fresh level: scripts compare times against it,
            so saved times are rebased), mission stats.
         File: the v1 slot files (C47Saves\m<level>_NN.sav + .bmp, header with name / time / mission /
         difficulty), a new version number and a list of typed records (one per object, by group name) so later
         steps add record types without breaking older saves (older versions load what they have).
      K. The F9 bugs (playtest 005: killed guards' bodies gone, guards alerted and shooting) - MEASURED 2026-12-01,
         cause still open. First guess was the replay's re-kills (Die native, checkpoint.rs ck_message 1) making
         death screams: Guard.sdl's Msg_Sound handler sends guards within 20 m of a DIE sound (type 7) to the crime
         scene ("DeathScream" warning), 2 SHOT sounds within 8 s give "AlertedByShooting". Disproven: a counting
         stub on the heard-sound walk (HitmanDlc 0xfdfd8e0, the event-type switch at 0xfdfd93f; sound=True, C1_2,
         two door guards killed with the Die native next to 9-10 characters) saw 613 sound events and not one DIE
         event - the Die native kills silently. Without sound (tools/scratch/load_alert_probe.py, F5 -> F9 in C1_2)
         both re-killed bodies are dead and back at their spot (0 cm) 2.8 s after the mission starts again and stay
         there. So in the headless runs neither bug shows: the owner's case differs (mission, a real shot / garrote
         kill + ragdoll, 47's place / disguise / drawn weapon, R&R trespass zones in C1_4 -> RRTrespassHostile?).
         Headless limits found: sound + the mission restart = the game fail-fasts (0xc0000409) on the restart, and
         with sound the ASI loader loads the INSTALLED plugins (copy the build into build/.../scripts first).
      Build order (each step behind the `saves` switch, each with a headless test in tools/tests/test_saves*.py,
      --stock FAILs):
         1. kills and bodies: dead stay dead without alerting anyone, bodies where they lay. The Die-native case
            already works (test_checkpoint / test_saves, probe above); next: repro the owner's case (needs the
            mission and how the guards were killed), then a test with a real shot kill + ragdoll.
         2. guard alert state (vis range, weapon drawn, target) for the living. DONE 2026-12-01 (23d37ca,
            tests/test_saves_alert.py): a character's script handle (TLO+0xa43) IS its gsc VM: +0xb9 current state
            name, +0x5d/+0x65 state table (id = code offset, name), gsc 0xfc1c55e = switchState(vm, id) (ret 4).
            Saves keep each living character's state name; a load switches alerted guards back through their own VM:
            AttackTarget* / HuntTarget / SlowApproachAiming / PersueRunningSuspect -> Alert.Attacked (re-acquires 47
            itself), other Alert.* -> Alert.StandDown, GuardAlert stays; routine states are left to the fresh level.
            Member variables (iRefTarget, shot / body positions) are an unnamed data block after compiling - not
            restored. Measured: 2 guards alert again, 21 calm ones stay calm after the load.
         3. doors. DONE 2026-12-01 (4318be5, tests/test_saves_doors.py): Doors.cpp objects hang off their geometry
            (not in the object table) - found by their vtables 0xfeb0320 / 0370 / 0450 in the private heap; +0x7d
            status (0/1 open, 2/3 closed), +0x1d locked, +0x91 geometry (name, local pos = the door's key). Load =
            vfunc 0x30 / 0x34 (ForceOpen71 / ForceClose71 with the geometry) + the lock byte. C1_2: 3 doors, C1_4 ~40.
         4. world items (picked up / dropped). DONE with a limit 2026-12-01 (tests/test_saves_items.py): world items
            = 'Item' wrappers (0xfec78fc) parented to a level group; MSG_PICKUPITEM / MSG_DROPITEM to 47 with the
            engine's named-param block {rItem} (ctor 0xfe80250, int 0xfe80610, dtor 0xfe803f0) move items at once.
            Load: a picked-up level item is picked up again and taken out of 47's inventory (no duplicate); a dropped
            one is made again (template -> 47 -> drop). LIMIT: it lands at 47's feet where the load puts him, not at
            its saved spot - a dropped item's position belongs to its physics: writing +8 (falling or at rest), the
            item's setter vfunc 0x160 and teleporting 47 to the spot for the drop (a drop takes ~3 s; 47's 0x5a0 is
            refused while he is busy, e.g. right after a pickup) did not place it. Next idea: find the item's rigid
            body (ZGEOM_QRigidBody in H2SA's list) and set its position there.
         5. scene ints / mission state, then script states (research-heavy, last).
            Scene values DONE 2026-12-01 (tests/test_saves_scene.py): the scripts' Com.Set/GetSceneInt / Float live in
            EngineData's scene store ([sysi+0x59] vfunc 0x30; 0x2c = the global store): a list at +4 (vfunc 0x3c(&it)
            begin, 0x44(&it) next, it[0] == 0 = end) of [name len, type, size, name, value]; types ed 0xff97b48 int,
            0xff97b5c float, 0xff97b84 / 0xff97c74 object refs, 0xff97b70 double; setters vfunc 0x68(name, int, 2),
            0x64(name, float, 3), 0x74 bool. Some "ints" are engine pointers (lPoolRefTab), so a save keeps only what
            changed since this copy of the level started (baseline 2 s after a new 47 is in play, or - on a load - just
            before the saved values are set). Measured: 2 values saved of a 4-value baseline, both back after the load.
            Not yet: bools (no bool entry seen in C1_2 / C1_4 to learn its type), the global store.
            Script states, what is left: a guard's member variables (iRefTarget, ShotInfo / DieInfo positions,
            tLastSuspectPos, iStatus, timers) are the VM's data block - names are gone after compiling, but the
            compiler runs in the game (tools/re/gsc.py drives it) and could list each class's member offsets from the
            .sdl source; then a save could keep {state, members} per character and a load restore them exactly instead
            of the mapped Alert.Attacked / StandDown. Refs among them (iRefTarget) need mapping by group name.
            Time: scripts compare System.GetTime() values held in members / scene floats (RR_SpeechUntil,
            RR_ThreatSeenAt); a fresh level restarts the clock, so saved times would need rebasing by (time at save -
            time at load) - not done.
         Found while testing step 5 (main 8d7d840, 007 ui): with [HUD] HUDMode=1 (hud_hide.rs) every load (F6 save
         and F9 checkpoint) ends the game during the restart; HUDMode=0 -> test_checkpoint passes. Reported to the
         coordinator; the saves tests were run with HUDMode=0 (tools/test-results/bisect_*: copied plugin + ini).
         Then L1 (load without death / laptop) as soon as its spike works; F5/F9 checkpoints become an autosave
         slot of the same system.
      Risks: mission scripts may react to restored kills (a target "killed" again counts again, objectives
      re-fire) - restore before the scripts run, or set their scene ints; script state can only be partly restored
      (routines restart from the saved place, an escort or a conversation in progress is lost); object pointers
      change every load (everything is matched by group name, duplicates by order); a save from another level
      would need a level switch (only this mission's saves are listed); engine updates or other mods' Guard.sdl
      patches can change what a record means (file version + per-type length); engine calls on the wrong thread
      or mid-frame crash (all restores on the game thread, from the window hook, between frames).
- [?] CRASH loading a checkpoint. NOT REPRODUCED; question for you in the checklist. Your playtest folder's
      c47_checkpoint.bin (C1_4, fingerprint 0x8ceb25a8, 47 + 8 items, no dead NPCs; copied, never touched there) loads
      fine headless on this branch's build: real route menu -> C1_4 -> F8 from the file, crash catcher attached
      (`scratch/ck_crash_c1_4.py file <bin>`): 47 placed, all 8 items back, no exception. Also fine: F5 + F8 in the same
      game (test_checkpoint, C1_2). The harness can't run your setup with sound + h1w (sound with the crash catcher
      dies at the menu, h1w via remote LoadLibrary fails) - those two and what 47 was doing at F8 are the open
      differences. No crash log exists for players (the crash catcher is the test harness's debugger).
      DONE: the death screen is gone from the load (`tests/test_checkpoint.py`, curtain checks added): from F8 until
      the replay is done c47menu clears every frame to black with "Loading the checkpoint" (checkpoint.rs ck_curtain,
      drawn in the overlay's SwapBuffers hook; phases 1-3, at most 75 s). The load itself still goes the game's way
      (47 dies -> death screen -> briefing laptop -> OK), because a direct scene switch ends the process. Measured:
      mean brightness 6 s after F8 and on the briefing laptop 8.7 / 8.7, the mission afterwards 61.1; 47 4 cm from
      the saved spot, items and bodies as saved. Engine notes for a later direct load (`scratch/death_seq_stop.py`):
      the LevelControl update 0xfd06840 pushes the briefing laptop once its byte +0x1d2 is set (TerminateLevel
      0xfd07030); "DeathSequence" is an action of the input manager [sysi+0x37b1] (vfunc 0x24 = pressed, 0x44 / 0x48);
      calling 0x48("DeathSequence") early changes nothing. 0xfd05ae0 also holds the engine's own "Continue (n/m)"
      respawn (HITMAN_RESPAWN, continues at LevelControl[0xf5]) - unused by the shipped levels, a possible in-place load.
      Also fixed: CK_PHASE stayed 4 if the replay found the checkpoint invalid.
- [x] Trespass subtitle "leave immediately" never went away. FIXED twice (`tests/test_subtitle_clear.py`; --stock
      FAILs). Cause: in-world lines are ShowText ... sleep ... RemoveText in one state; a state switch in between (the
      guard attacked / alerted / turned hostile mid-line - e.g. the door guard's final "Leave immediately!" in
      RRDoorWatch passes events on to the normal handler) skips the RemoveText. Dialog.RemoveText = MSG_WRITESUBTITLE(0)
      to the HUD's IngameDisplay (handler 0xfd13d00 -> vfunc 0x64 0xfd147b0 -> the "SubTitles" window, vtable 0feba088,
      vfunc 0x214(1) hides it; shown = +0x3c & 0x100000; +0x80 / +0x7c = text buffer / length; `scratch/osd_subtitle_probe.py`).
      (1) c47menu subtitles.rs, every level: the same text up for 15 s is hidden (no voice line runs that long; each
      new line writes new text). (2) C1_4 scripts: the speaker marks his line (scene int RR_SubOwner = his ref;
      rr_trespass RREscortApproach, rr_door_guard RRDoorSay, rr_free_speech RRSpeech) and C1_4_AlarmGuard's new
      RRStopSaying() takes it off from the hooks the base states call on the way out (OnDead, OnStrangulate,
      OnAttackTarget, OnHuntTarget, OnBeginGuard; the door guard's own OnBeginGuard too) and from his next
      ValidateAttack once the line has run its time. Measured: a HUD line nobody removes - up at 10 s, gone at 17 s
      (stock: still up at 20 s); the door guard's NoEntrance line still shows and ends. Note: the scripts' Die native
      does not cut a line short (stock clears it at 1.9 s too), so part 2 is a regression check; compile_check C1_4 OK.
- [x] A guard heard a commotion, found the bodies, saw 47 next to them unarmed, and walked away. He should blame 47.
      The danger alert cools down over time. FIXED, new switch `body_blame` (every mission, tools/rr_body_blame.py
      on the shared Guard.sdl after small talk / lure; `tests/test_body_blame.py`, --stock FAILs; compile_check all
      13 levels OK). Stock: ApproachDeadBody -> ExamineBody shows "found a dead ..." and blames 47 only for a stripped
      body (and even then no attack), then looks round twice and goes back. Now at the end of ExamineBody and after each
      look-round turn: 47 visible and within 5 m of the body or 4 m of the guard -> "suspect behaviour", 47 becomes the
      target (his outfit broadcast, like the stock help request) and the guard attacks. Cooldown: a guard who SEES 47
      as his target stamps scene float RR_ThreatSeenAt (NewTarget / IsTarget); IsTarget 120 s after the last stamp
      forgets him (that guard no longer shoots him on sight in that outfit; "RRCOOL" in the log). Measured (C1_2 street
      guard): body at his feet, 47 2 m away -> RRBLAME at 7.2 s, 47 shot 150 -> 147; 47 away unseen 14 s (test copy
      cooldown 10 s) -> back 6 m in front of the guard: RRCOOL, no shots for 15 s. Notes: once his outfit is broadcast
      every guard hunts him - at 92 m the far side's guards found him after ~20 s, so the cooldown only runs while
      nobody sees him (as intended); "invisible 1" doesn't stop guards already attacking, and "god 1" doesn't stop
      their shots in a DefaultScene boot. Killing a mission character or several guards ends C1_2.
- [x] Agent Smith escape: he keeps running the whole way to where he vanishes, then slows to a quick stop (no early
      stop, no awkward stops at/after the barricade; keep the pause outside the restaurant). Guards who see him shoot
      on sight, the last one mutters "not again!"; Smith is invincible. DONE (`tests/test_smith_escape.py`):
      (1) rr_smith_escape: each leg waited until he was within 1.2 m - the path ends there, so he braked to a stand at
      every waypoint; now the next leg starts while he is 3 m out (1.5 m at the roadblock, so he doesn't cut towards
      the sawhorses); the front steps (your pause) and the last point round the corner keep the 1.2 m arrival.
      Measured with the old routing: stops of 1.25 s at the basement stairwell and 1.5 s at the T junction, 49.5 s in
      all; now none, 42.75 s; roadblock clearance 99 cm. (2) invincible while free: iHitPoints = 100000 (man.sdl's
      HitByWeapon dies at 0) and head shots (Msg_InstantDeath) ignored. (3) the guards' vision only reports 47 and
      bodies - no ObjectVisible / ValidateAttack ever comes for him (measured) - so while he runs he sends
      "RRSmithNear" to every live character within 20 m (TrackLinkObj.MsgToAllActors(name, dist): HitmanDlc 0xfe029e0
      posts the event to each one's script; the distance is in cm). C1_4's guard family (C1_4_AlarmGuard: door,
      restaurant, red dragon, patrol, safe guards) with him in line of sight (TrackLinkObj.IsObjectInLineOfSight, a ray
      test 0xfe01ae0) goes into RRShootSmith: aims, fires bursts while he is in sight and within 25 m (8 s at most); the
      last guard to shoot waits for him to be gone and then speaks. Measured: 12 guards shot at him, he got away, one
      line after he vanished. (4) The game has no "not again" line: the closest guard bark, "Damn you!"
      (AllLevels/GuardsChinese/Action/12G), is used. GSC lessons: in event code (handleEvent) a state switch must sit in
      a `Handler { }` block and plain assignments aren't allowed ("Cannot recognize valid eventcode statement"); a NIF
      call's result can't be passed straight into another NIF call ("Signature mismatch").
- [x] Remove invisible walls that stop bodies (keep the play area limited): catwalk above the fountain (C1_4), rivers,
      the sides of the Rotterdam port. Use your hand-made maps as reference. Later: splash. Owner 2026-12-01: remove
      them for 47 too; "river" = water in general (C4_1, Lee Hong's garden); water should do what the game does;
      47 mustn't get stuck or fall out of the world. DONE 2026-12-01 (switch water_walls, `tools/rr_water_walls.py`;
      c47menu Drown=1, `plugins/c47menu/src/drown.rs`; `tests/test_water_walls.py`). The walls are ZSTDOBJ boxes with
      NoWalk 1 + Invisible 1 (`scratch/water_walls_scan.py <level>` lists them next to the water surfaces); moved 10 km
      down like the hand-made C1_1: C1_4 22 (fountain catwalk + basin, garden stream, seafront NoWalk_01-21 except 13
      at the escape boat and 19/20 at the upper-floor balcony), C2_1 59 quay boxes, C2_2 78 harbour / pier boxes (the
      ship's deck edges stay), the C4 river tiles' ColiBox_01 / NoDraw_DeathBox_01 in C4_1, C4_2 and C4_3 (the same
      river; the level-edge C4-1__ColiBoxes stay). C3_1's roof-pool NoHero_01 stays (the glass roof over the pool:
      47 falls 14 m into it and can't move there).
      Found (`scratch/water_probe.py`, `walkoff_probe.py`, `stream_probe.py`): Background 1 is the solid part (what
      stops 47 at a wall and holds him on a floor; NoWalk 1 changes nothing for him), so the same box stops bodies and
      47 - no way to keep one. But the engine never lets 47 walk off a ledge anyway: at the quays and on the catwalk he
      stops at the edge with or without walls, so there only bodies go over. Where the ground slopes into the water
      he walks in. The game has no water: a water plane is either a floor (C2_2's harbour, Background 1 - bodies float
      there, left as it is) or nothing - C1_4's sea, C2_1's harbour and the C4 river have no floor, he fell through the
      world for good (constant 16 m/s, health untouched). Lee Hong's garden stream does have a bed, 2.5-3.3 m under the
      water with banks too steep to walk back up: 47 walked the whole 36 m channel and never got out - so its bed
      lost its floor too (Background 0; c47spk shares property blocks between objects - the bed's with 4296 others -
      so it gets its own copy first, `own_dbl`). The VIP fountain is a shallow pool at floor level (47 walks in and out).
      Drown: c47menu ends any fall out of the world - 20 m of descent averaging > 9 m/s in game time (free fall is
      16 m/s; elevators, stairs and slopes are far slower; the deepest drop inside a level is C3_1's 14 m pool roof;
      a checkpoint load's jump is ignored) -> 47 dies the way QuickRestart ends him (death screen). Test: in C1_4's
      garden stream, C1_4's sea and the C4_1 river 47 walks from the bank into the water and drowns (stock: the walls
      stop him, alive); data check of all 6 levels. Not tested: a shot body actually flying over a quay (a body put
      there by script doesn't simulate) - in the playtest checklist.
- [x] Audio cut out when the VIP room by the fountain got busy: find the sound-channel limit. FOUND + FIXED (new switch
      `sound_channels`, `tests/test_sound_channels.py`, --stock FAILs): the limit is Hitman.cfg
      <Sound NumBuffers="8"/> (GOG default, and yours). EngineData's config reader 0xff61f30 clamps it to 3..16 and
      the sound system gets it through [sysi+0x38f5] vfunc 0x3c(UseHW, UseStreaming, NumBuffers); Options > Sound's
      SliderNrBuffers offers 3..min(16, the driver's count, vfunc 0x1ac). The installer now raises it to 16, the
      game's maximum (old number noted in Hitman.cfg.NumBuffers_before_RemasteredRestored; uninstall puts it back),
      build_mod does the same to the test install. Measured: C1_4 with Sound.dll - the engine's settings block in
      memory holds 16 (stock 8). Beyond 16 would need the EngineData clamp (cmp 0x11 / 0x10) and the slider patched
      and Sound.dll checked for fixed-size arrays - not done.

Later additions (owner, 2026-11-30 evening)
- [x] Mission failed: remove the countdown timer that auto-restarts the mission (wait for the player). (2026-12-01;
      c47menu death.rs, ini WaitAfterDeath=1; `tests/test_death_wait.py`, --stock = WaitAfterDeath=0 FAIL.) The
      "countdown" is the death cut-sequence (~19 s on the body, `scratch/death_watch.py`), at whose end LevelControl's
      TerminateLevel (HitmanDlc 0xfd07030, slot +0x230 of vtable 0xfeb2010; 10 slots in all) pops the mission and pushes
      the briefing laptop. Every slot now points at a hook that holds a FAILED end ([+0x1d0] == 0, [+0x144] < 4; not
      the plugin's own restart / checkpoint load) with "Mission failed - press Enter (or click) to continue" on screen;
      the Accept action (Enter / Space / E / click; pad A / RT) runs it on the game thread. Measured (real route, C1_2):
      still held 30 s after the death, message drawn, Enter -> laptop pushed within 0.5 s; WaitAfterDeath=0 -> laptop by
      itself at 20 s. test_quick_restart and test_checkpoint still pass (they go the death route).
- [x] Difficulty screen shows the rules + a Permadeath toggle (spec section 8; 2026-12-01; c47menu newgame.rs, ini
      NewGameRules=1 / DifficultyFromProfile=1; `tests/test_newgame.py`, --stock FAIL). The game's new-game screen
      (Start game -> New: StateNewGame, name box + "SliderDifficulty" vtable 0xfebbab0; position = [+0x113] / [+0x10f] +
      [+0x103] rounded, slider vfunc 0x4f4) gets a panel over its right half with the picked difficulty's rules - only
      what the mod really does: saves (unlimited + autosaves / 5 / none), guards' notice rate (x0.6 / x1 / x1.4), meter
      shown / shown / hidden, respawns (10 / 3 "soon" / none) - and a Permadeath box (one life for the whole campaign,
      any difficulty; effect later): Tab, LB / RB (actions PagePrev / PageNext) or a click, kept in c47campaign.ini
      [NewGame] Permadeath. The game's locale already calls Hard "Professional". Also: a mission now takes its difficulty
      from the profile's current savegame (read the game's way, profile ctor 0xfd246b0 / vfunc 0x58 / 0x40, record
      +0x14) when it differs from the last one synced -> saves.rs limits and suspicion.rs rate + meter (they had only
      their ini value). Measured: panel drawn, follows the slider (Normal, then Easy / Professional via the slider's
      setter); Tab -> on, file =1, Tab -> off, file =0; C1_2 on the harness profile (difficulty 2): synced, saves use 2.
      test_suspicion forces its difficulties with DifficultyFromProfile=0.
- [?] Respawns per mission by difficulty (spec section 8: Easy 10, Normal 3, Professional 0). PLUMBING DONE, OFF BY
      DEFAULT (c47menu respawn.rs, ini Respawns=0 / RespawnsEasy / RespawnsNormal / RespawnsPro; `tests/test_respawns.py`,
      `--full` FAILS = the bug below). The engine has the respawn already, unused: LevelControl (vtable 0xfeb2f38) keeps
      total / left at +0x3d0 / +0x3d4 (level property lNumberRestarts; -1 on a direct load, 0 on the menu route); with
      left != 0 its death handling offers "Press space to continue this mission (n/m)" and the LevelControl action
      "Continue" (its own action table 0xfee5120: VK_SPACE) decrements left and respawns 47 (full health, at the level
      start). The plugin writes the counts on the LevelControl's first event, from the profile's current savegame
      difficulty (read the game's way: profile ctor 0xfd246b0, vfunc 0x58 load, vfunc 0x40 current record, +0x14), draws
      "Press Space to continue - N respawns left" (the engine's own line is not shown on the menu route) and maps Accept
      (Enter / E / click; pad A / RT) to Space. Measured (menu route, C1_2, harness profile = difficulty 2, test counts
      3/2/1): 1 left at the first death, Enter -> 47 back at health 100, 0 left.
      BUG (why it is off): on the menu route the engine handles NO death after a respawn - "Hitman died" is logged but
      no death cut-sequence starts (LevelControl +0x408 / +0x318 stay 0; hero reference and message ids unchanged;
      `scratch/respawn_diff.py --route`); on a direct test load it respawns again fine. 47 would lie dead for good, and
      ending the mission ourselves (TerminateLevel on its real `this`, the mission object with vtable 0xfeb22cc,
      `scratch/term_this.py`) from outside the death sequence ends the process. Next: find what the menu route's
      respawn reloads ("Loaded ... textures", "Alloc Sequence ok" right after it) and what the death message then
      misses. Checkpoints feeding the respawn point: not started.
- Difficulty, saves/respawns, permadeath, challenges, trophies, free play, mercers, campaign history, cheats,
  Badass Assassin rating, Lee Hong poison path, Kim Bo Kastekniv bonus mission: all in
  `tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md` (with the suspicion meter).

Wishlist / design (big, later; not started)
- Difficulty modes: Easy = constant autosaves + today's forgiving trespass AI (guards walk up slowly);
  Professional replaces Hard. Trespass zones (what we built) vs hostile zones (shoot at full suspicion).
- Suspicion meter (Absolution and later): a pointed semicircle that fills white -> yellow and points at the nearest
  person spotting you; visible on Easy, hidden on Professional; a whistle that rises in pitch as you're spotted.
  IN PROGRESS (session levels, 2026-12-01; spec sections 1-7). Engine findings (HitmanDlc, Ghidra export + capstone):
  - Who "sees" 47 is decided in three layers. (1) A visibility checker (EventsBase, ctor 0fe0e190) does the range /
    line-of-sight tests round-robin and sends ObjectVisibleInternal / ObjectNotVisibleInternal to each actor's
    track-link object, which keeps a list of records for the objects it can see (tlo[0x280], iterated with vfuncs
    0x3c / 0x48). The script's TrackLinkObj.SetVisRange(range, speed) (native 0fe02850) only forwards range x100 and
    speed x100 to it (Msg_SetVisRange via vfunc 0x270): Guard.sdl uses 30 m / 2.0 relaxed, 50 m / 50 alert.
    (2) Each frame the track-link object's update 0fdfcf00 walks the records: visible = inside the view cone (cosine
    thresholds as floats at tlo+0x281*4 horizontal, +0x282*4 vertical) or closer than 200 cm (0feb0c48) unless
    47 has hero flag 0x40000 (the `invisible 1` cheat - suspicion tests must not use it). It refreshes the
    record's flags: +7 = dragging (hero state 0x200000), +8 = hero flag 0x8000000 or vfunc 0x77c, +9 = armed
    (FUN_0fe01330 is the IsObjectArmed native), and two ints at
    tlo+0xa12 (hero vfuncs 0x788 / 0x78c, the items in his hands); a change of any of them re-sends the event.
    Record: +0 object ref, +4 in-range/LOS (from layer 1), +5 visible-sent flag, +0xe last-seen game time.
    (3) The script gets ObjectVisible (sent at 0fdfd58d: `mov byte [edi+5],1` then sysi+0x38fd vfunc 0x64 with
    "ObjectVisible", the record as event data; edi = record, [ebp-8] = the watcher) when visible turns on or a flag
    changes, and ObjectNotVisible 1.0 s (0feb0e98) after it turns off. being.sdl sets bHitmanVisible; Guard.sdl's
    ObjectVisible runs ValidateAttack: 47 armed (not in a priority outfit), changing clothes / dragging a body, or
    recognised (IsTarget: same suit as when he was made the target) -> AttackTarget at once. There is no
    accumulation anywhere: the stock "meter" is 0 -> spotted in one frame.
  - Plan (spec 5.2 "don't change the engine's own alert state until s is full"): c47menu hooks the ObjectVisible
    send at 0fdfd58d. For 47's record, while the watcher's s < 1 and he has grounds (rate > 0) the send is held
    ([edi+5] stays 0, so the loop retries next frame = one rise sample per frame 47 is in that guard's sight);
    when s reaches 1 the stock event goes through and the stock reactions run. No grounds (rate 0, e.g. walking
    in public) -> the event passes at once, as today (bHitmanVisible, LookAt and the benign scripts unchanged).
    Factors from the record and the hero (armed +8, dragging +7, running / sneak / crouch from the hero state and
    crouch.rs), distance and the angle off the guard's facing from positions, disguise from the guard's suit vs
    47's (GetSuit), zone from a per-level table (trespass areas from rr_trespass, hostile areas new).
  - More found while building: scene ints are readable from a plugin - gsc's Com is an object in gsc.dll (vtable
    0fc323dc; GetSceneInt vfunc 0x14 = 0fbf1343, SetSceneInt 0x30 = 0fbf14c1) that forwards to the engine's scene
    store ([sysi+0x59] vfunc 0x30), read with store vfunc 0x9c(name, &int) - so the zone is the scene int
    HitmanNotAllowedHere (C1_4's NoGo boxes) or a new RR_HostileZone. A guard's world view direction = its local
    forward tlo[1] through tlo vfunc 0x1a0. A guard's records are not visited every frame (samples 0.05-0.35 s apart).
    47 starting INSIDE a guard's view is seen during the level load, before c47menu's hook is in (tests put him there
    after 3 s; in a real game the hook is in from the main menu).
  - DONE so far (switch `suspicion`, default no; c47menu.ini Suspicion=1, Difficulty 0/1/2, SuspicionMeter;
    `plugins/c47menu/src/suspicion.rs` + `meter.rs`; `tests/test_suspicion.py`): the hold, per-watcher s with the
    spec's factors and decay, trespass zone from the scene int, the meter (half disc + point aimed at the top watcher,
    white -> yellow, 1 s flash when full, reason glyph), hidden on Professional. Test (C1_4 trespass spot, 1.5 m from
    the guard): first rise 0.3-0.5 s, warning 4.1 s Normal / 6.8 s Easy / 4.0 s Professional after the meter fills
    (stock 0.5-0.8 s); needle = the top watcher's bearing within 1 degree at 4 facings.
  - NOT DONE yet: hostile zones (no area marked; the guards' reaction to a full meter there needs a Guard.sdl
    ValidateAttack change, every level), the Easy / Professional reaction differences (spec 4), the whistle, sneak
    (only c47menu's crouch counts), the "standing next to a found body" reason, tests for crouched-at-20-m and the
    disguise case (spec 6 items 2-3).
- Lean: shooting through walls is overpowered. You must peek and expose yourself to shoot: the gun can't poke
  through the wall, with some slack. Less restrictive than Hitman 2/Contracts' lean; use their code as reference.
- Body bags (Blood Money): when the alert cools down, a guard bags the body and drags it somewhere hidden.
- Persistent damage; maybe 47's injuries cost money.
- Canned dialogues play out in real time (47 can move while they continue); check mouth/hand animations still play.
- Graphics: keep "original" as an option; what can be upgraded (reflection maps, real-time shadows, rain,
  roughness/specular maps, ambient occlusion, tasteful texture upscales). Several mod variants: bug fixes only /
  mechanics / full.
- Ambient soundscapes improved.
- Bullet-time meter (Scroll Lock / F): a HUD bar that drains and recharges with kills.
- Notoriety (Blood Money): messy missions build a reputation, so civilians recognise you even in the suit; bribes
  after the mission make people forget, for a price.
- Playstyle rating that builds towards Professional or Psychotic (GTA-style); end-of-game stats (level time,
  restarts, ...) and a final grade, MGS-style. (Joins the stats/ratings/economy design further down.)
- Graphics post-processing layer (owner, 2026-11-30, inspired by Kane & Lynch 2's look): c47gfx already hooks
  RenderOpenGL's SwapBuffers (the harness's frame capture) - draw full-screen shader passes there before the swap:
  colour grading/LUT, bloom, film grain, vignette, FXAA/SMAA, then depth-based ones (SSAO, depth of field, fog,
  motion blur) once the depth buffer is copied to a texture. Each effect optional, "Original" = all off.
  Reference: the Kane & Lynch 2 decompile (`J:\Tools\ghidra_projects\decomp\kl2.exe.c`) for its post chain.
  Quick check for the owner meanwhile: ReShade (OpenGL mode) on C47 shows which effects are worth building in.
  - [x] Step 1 (branch `graphics`, 2026-11-30): guide `tasks/GRAPHICS_RESHADE.md`, roadmap `tasks/SPEC_GRAPHICS.md`
        (what RenderOpenGL does + ranked upgrades + how BM/K&L/MN/FF did each), prototype c47gfx `post.rs`:
        colour grading LUT (built-in grade or `LutFile=` BMP strip) + film grain, c47gfx.ini [Post], all default 0.
        Hook: the present function 0xfb748f0's `call [glFinish]` at 0xfb74902 -> operand 0xfb74904 (aligned: one
        atomic store from the watcher) points at our cell; the pass copies the back buffer (glCopyTexSubImage2D),
        draws one GLSL 1.10 quad (GL 2.0 via wglGetProcAddress in the legacy context), restores state with
        glPush(Client)Attrib, then calls glFinish. The IAT is untouched, so the harness's SwapBuffers capture runs
        after the pass and screenshots show it. With every effect off nothing is patched.
        Found: the window context is current at the swap (vtable 0xfb9f340: +0x90 BeginScene 0xfb73210 makes it
        current, +0x94 EndScene 0xfb73290 releases it after SwapBuffers) - ReShade's present path should run.
        No glLight calls anywhere (lighting is baked / CPU vertex colours); textures capped at 256 px (0xfb83700,
        bigger -> 2x2 dummy); pixel format any depth, no stencil / multisample (0xfb71ff0).
        Built-in grade first used S-curve 0.5: brightness x0.84 on C1_2, 47's suit crushed -> 0.3.
        Test: test_post_fx (defaults unpatched; grade + grain toggled on one frozen frame; --stock FAIL).
        Open: HUD is graded too (run the pass before the 2D layer); bloom/FXAA next; option on the Graphics screen.
  - [x] Step 2 (branch `graphics`, 2026-12-01): the pass runs BEFORE the HUD (HUD + menus never graded), plus
        Bloom, Antialias (FXAA) and AmbientOcclusion (SSAO from the depth buffer), each a [Post] switch, default 0.
        Before the HUD: the device vtable's BeginView (slot 0x30, 0xfb98a40) is hooked. Views nest (device +0xa7);
        a frame is the 3D view (camera +0xbd = 0) with nested views inside, then the HUD view (camera +0xbd != 0:
        glDepthFunc(GL_ALWAYS), no clear), then text. The pass runs at the first top-level no-depth view after a 3D
        view; frames with no 3D view (menus) get none; present stays the fallback. Found with trace.rs (env
        C47GFX_TRACE=1: logs every device call of a frame).
        Pipeline (one FBO, GL 3.0): AO at half size (normal from depth neighbours, 12 spiral samples, depth-aware
        blur) -> bloom (1/4 size bright pass, 2x separable gaussian) -> composite (AO multiply, bloom screen blend,
        LUT grade, grain) -> FXAA (+ grain). AO reads GL_PROJECTION_MATRIX + GL_VIEWPORT at the hook (glFrustum:
        near 5, far 6000-12000 => units ~cm; letterboxed scenes handled). Defaults: BloomStrength 60,
        BloomThreshold 50 (C47's textures rarely pass 0.6), AOStrength 70, AORadius 100 (= 64 units).
        Tests: test_post_fx (+ HUD ink unchanged when graded before the HUD vs at present), test_post_bloom,
        test_post_fxaa, test_post_ssao (all --stock FAIL). Before/after shots: tools/test-results/post_fx/.
        Open: option on the Graphics screen; AO shows faint vertical banding on some flat walls (depth-only normals);
        SMAA / sharpen / DOF next.
- Multiplayer (owner, 2026-11-30), in order of realism:
  1. Ghost runs + leaderboards: record a run as per-frame inputs (the harness's lockstep already replays runs
     exactly) and play it back as a see-through 47 alongside you; challenge/rating/time leaderboards.
  2. One player is 47, the other takes over a guard (hide-and-seek): the engine keeps one hero, the second player
     drives an NPC.
  3. Real co-op (two 47s): lockstep networking (exchange inputs only, both PCs simulate), plus a second hero in
     camera/HUD/AI/saves. Months; risk of desyncs (physics) and engine walls.
  Reference code from other Glacier 1 games, if the owner owns them (decompile like Blood Money, local only, no
  DRM removal):
  - Freedom Fighters (2003): 2-player split-screen, the closest era to C47; shows how Glacier 1 runs two players
    and two cameras.
  - Kane & Lynch: Dead Men (2007) / Kane & Lynch 2 (2010): online multiplayer (Fragile Alliance) and co-op, so
    Glacier 1's network layer, replication and lobby.
  First check each game's copy protection; if the exe is DRM-protected, we don't unpack it.
- Better guard AI in general: use the later games (Hitman 2, Contracts, Blood Money, and World of Assassination's
  scripting) as reference. Question: how much would decompiling the other Glacier titles help (AI, graphics)?

## Playtest 003 feedback 2026-11-30 afternoon (your list, grouped)
Praise: crouch "looks seamless"; Agent Smith skip + longer run works; map mouse zoom works.

Camera / view (plugins c47menu camera.rs + c47turn camera.rs; branch camera, 2026-11-30)
- [x] First person still broken: mouse can't look left/right (only up/down), walking direction is off. CAUSE FOUND
      in playtest 004 (the follow distance easing to 0 per frame - see the playtest 004 Camera notes). Was: NOT REPRODUCED
      AGAIN; two changes that cover the likely causes, question back to you in the checklist.
      Measured (`scratch/cam_fp_probe.py`, `cam_rt_probe.py`): with the shipped plugin set through the real ASI loader
      (h1w, c47hud/gfx/turn/menu, your Hitman.cfg = the test install's), small moves (4 px/frame) lockstep: view and
      47 turn alike (-7.2 / +9.6 deg per 240 px), walking 0.1 deg off the view, strafe -89.8; real time at 165 fps,
      3 px moves every 4 ms: 0.027-0.040 deg/px in both the classic view and first person; 40 px moves: 298 deg for
      9320 px (my first reading "+61.8, wrong way" was just the 360 wrap). How 47's mouse turn works: input handler
      0xfdf102f needs hero+0x900 (ToggleMouseControl) AND hero+0x8a1 (input on; a counter at hero+0x8a6, vfunc 0x6a8 /
      0x6ac - the whole handler stops at 0xfdf0d36 without it, keys too); turn = (last x - sysi+0xa95) x sysi+0x37dd
      x 0.02 into hero+0x2e59 (1.0 = 5 deg, the turn keys write exactly 1.0) + bits 0x20/0x40; the picker 0xfdeae00
      applies it, except while the Falling bit 0x2000 is set (0xfdeae34). The follow camera rotates its own offset
      by the mouse (0xfce6300) but keeps only its height: its heading always comes from 47's matrix.
      What changed: (1) FirstPersonTurnSpeed (default 8 deg / 100 counts, = PitchSpeed): in first person each mouse
      move the renderer adds to +0xa95 is scaled, so left/right turns exactly as fast as up/down (it was 2.5x slower:
      0.032 vs 0.08 deg per count - easy to read as "only up/down works"); `tests/test_mouse_look.py` (0.064 deg/px
      both ways headless, 2x the game's own). (2) KeepMouseControl=1: hero+0x900 is kept on in EVERY view (it was
      first person only) - your F1 is bound to ToggleMouseControl as well as ShowLaptop, and the level start restores
      the switched-off state from the save. The camera hook (0xfce7ea1) now runs in the classic view too (identity
      there). Walking direction: 0.1-0.5 deg off the view in every run; with h1w the picture centre is at x 0.53
      (`scratch/fp_foe.py`, earlier) - an h1w projection matter if that is what you see.
- [x] Camera modes CLASSIC / UNLOCKED + DISTANCE settings. DONE (`tests/test_camera_modes.py`). c47menu: U
      (CameraModeKey) toggles the mode, N (CameraDistanceKey) cycles CameraDistances 150,250,400 (written into the
      follow distance immediates FP_SITES 0xfce7152/0xfce715b, the 100 slot scaled alike; the camera's own wall check
      still applies - 408 cm measured in the C1_2 start street, 47 head to toe). The mode is published in the export
      `c47menu_cam` ([0] mode, [1] view, [2..3] distance); c47turn reads it (GetProcAddress-style export lookup).
      c47turn camera.rs, on the fibre-wire camera hook 0xfce7259 (47's matrix copy rotated about world Y): it keeps
      the camera's world heading CH; mouse X turns CH (same scale/sign as 47's own turn), ORB = 47's heading - CH
      each frame, so the camera stays put when 47 turns. In 47's input hook (0xfdf118b, after sprint_fix) mouse
      turns are dropped (turn bits with hero+0x2e59 != 1.0) and while a movement bit (state & 0x1f) is set 47 is
      turned towards CH through the turn bits (half the gap a frame, at most 3 units = 15 deg). First person (view 2)
      or classic: ORB eases back to 0 (x0.85). Measured: unlocked +1200 px -> camera -37.8 deg round 47, 47 +0.0;
      W 2 s -> 368 cm, +0.3 deg off the camera's view; classic again: mouse turns 47 -19.2, camera +0.5.
      c47turn.ini [Camera] Unlocked=1. No controller binding yet (RS click is still the view key).
- [?] After recovering from a fall the mouse can't turn 47. NOT REPRODUCED (`scratch/cam_fall_probe.py`): 47 lifted
      2.5 / 5 / 12 m with his own placement call (vfunc 0x5a0(matrix, pos) - writing +0x8e8 doesn't stick), Falling
      bit 0x2000 seen, landing (0xfdea5c5: vertical speed < -45 -> landing anim slot +0x2e31, < -49 -> +0x2e2d via
      vfunc 0x534; > 500 cm drop -> DisableFallDie check / death), also with the mouse moving and W held during the
      fall: afterwards mouse 240 px -> -7.2 deg every time, hero+0x8a1 = 1, 0x8a6 = 0, 0x900 = 1. Only known way to
      get "keys work, mouse turns nothing": hero+0x900 off (F1) - now kept on in every view (KeepMouseControl).
      Asked you for the situation in the checklist.
- [x] Sniper rifle + binoculars: WASD while zoomed, wheel zoom. DONE (`tests/test_scope_zoom.py`). Both are ScopeCamera
      (ScopeCamera.cpp). Activation 0xfcee5cd turns 47's input off (player vfunc 0x6a8 at 0xfcee615; on again 0x6ac
      at 0xfcee932) - ScopeMove NOPs both (balanced): 47 walks / strafes while looking; the scope re-reads his head
      every frame (vfunc 0x520 at 0xfcef061), so the view moves with him (binocular DIST readout 13.0 -> 11.6 walking
      at a wall). Zoom code: binoculars 0xfcedbb0 (continuous, [[cam+8]+0x16e] scaled each step) zoom in on
      WalkForward / ZoomUp / LeftMouse, out on WalkBackward / ZoomDown / RightMouse; sniper 0xfcee31b steps a level
      ([cam+0xd4], table [cam+0xd8+i*4]; latch [cam+0xbd]) on WalkForward / ZoomUp, back on WalkBackward / ZoomDown.
      ScopeWheel: the WalkForward / WalkBackward names pushed there (0xfcedbfb, 0xfceddab, 0xfcee337, 0xfcee373) ->
      ZoomUp / ZoomDown, and the six ZoomUp/ZoomDown checks (0xfcedc1d, 0xfcedccb, 0xfceddce, 0xfcede7e, 0xfcee35c,
      0xfcee394: call [reg+0x24]; test al,al) go through scope_key, which ORs in the wheel: binoculars a notch starts
      zooming that way until the next notch; sniper one level per notch. Scope activity is judged in GAME time
      (sysi+0x37c5; wall time broke lockstep tests, and game time restarts per level -> only 0..300 ms ago counts).
      Measured: binoculars W 1 s -> 155 cm, zoom 0.521 unchanged; notch up -> 0.208, notch -> holds, notch down ->
      0.452; R93 scope (X then fire) level 0 -> 1 -> 0, W 1 s -> 155 cm. The roll after a shot is the stock recoil
      kick (same with ScopeMove=0). Mouse X also turns 47 while scoped now (his input is on) - he faces roughly
      where you look. Getting the rifle headless: MSG_ADDITEMTOINVENTORY with the level's Items_Group template
      (test helper `give()`), quick key 6, X, click.
Movement / animation (c47turn / c47menu crouch.rs)
- [x] Crouching or sneaking stationary: moving the mouse makes 47 pop up (turn-in-place plays the standing turn) -
      he must stay down. (Crouch: turn slots are swapped - check the mouse-turn path; sneak: needs sneak turn clips.)
      FIXED 2026-11-30 (branch movement, c47turn SteadyHead + [Turn] StayDown, `tests/test_crouch_turn.py`).
      Cause: c47turn SteadyHead copied the Std_Pose slot (+0xae1) over the turn slots (+0x20a9 / +0x214d) whenever
      they differed - it overwrote crouch.rs's RR_Crouch_Turn90_* at once (old build: the turn slots showed Std_Pose
      while Ctrl was held). test_crouch never caught it: it loads c47menu only. Mouse turns set NO turn bit in
      hero+0x3034 (keyboard does); 47's yaw changes directly and the picker (0xfdeae00, slot pointer +0x945) shows a
      turn slot only on some frames (~1 in 3 sampled every frame). Now SteadyHead leaves a foreign handle in the turn
      slots alone and, while the sneak bit 0x40000 is set (sneak or crouch), writes RR_Sneak_Turn90_* (new in
      tools/anm_crouch_port.py, from Contracts; fallback 47's Sneak_Ambient). Stock: Turn_90_* (standing) plays; now
      RR_Crouch_Turn90_* / RR_Sneak_Turn90_* on every sampled turn frame.
- [x] Crouch while reloading (stay behind cover). FIXED 2026-11-30 (same test, "reload" case). Crouch engaged fine
      during a reload either way round (scratch/mv_reload_probe.py A / B) but 47 stood up for it: the reload plays on
      the upper body with the Std_Pose slot (+0xae1) underneath (screenshot at frame 12: head up as when standing,
      back down after). [Turn] StayDown=1: while the sneak bit is set, c47turn copies the whole sneak / crouch idle
      slot (+0x1001 - RR_Crouch_Ambient while Ctrl is held) over the Std_Pose slot and restores the saved real one
      afterwards. Writing only the HANDLE into +0xae1 changed nothing on screen: a slot caches its clip's frames, root
      motion and derived doubles (+0x24.. , scratch/mv_slot_dump.py), the full 0xa4-byte copy works (as for the turn
      slots). Now +0x945 plays RR_Crouch_Ambient for all 60 frames after the reload key (stock: Std_Pose).
- [x] Sprint omnidirectional: backwards, strafe and diagonals (Hitman 2+ have it - reference their code).
      DONE 2026-11-30 (branch movement, c47turn Sprint `run_clips`, `tests/test_sprint_omni.py`; needs the player's
      Contracts like crouch). Not code from the later games but their DATA: Contracts' 47 has Run_Backward,
      Run_Backward_45Deg_Left/Right and true sideways Run_Strafe_Left/Right; tools/anm_crouch_port.py now ports them
      as RR_Run_*. C47's own: Run_Backward = the 141 cm/s back-pedal (26 frames, root 146 cm), its Run_Strafe_* run 45
      deg FORWARD (root 242/-242). Picker 0xfdeae00 run branch: bit 4 -> slot +0x1a41 + "back" row (+ side row for
      8 / 0x10 set earlier) = back diagonals come for free; else +0x18f9 / +0x199d / +0x1855. Each input frame c47turn
      puts RR_Run_Backward / RR_Run_Back45_* in +0x1a41 for run+back(+side), RR_Run_Strafe_* in +0x18f9 / +0x199d for
      the straight strafe (RUN_SIDE), and the saved stock slots back otherwise (forward diagonals keep C47's clip).
      A slot CACHES clip data next to the handle (scratch/mv_slot_dump.py: +0x24 last-first frame, +0x28..+0x30 the
      record's root motion, doubles at +0x34 / +0x3c); handle-only swaps played the RR clip at the stock speed and
      direction (back+run 176 cm/s). Now frames + root motion are written too (doubles scaled by the root ratio; the
      engine fills slots in hero vfunc 0x498 = 0xfdb8550, the play call). Measured C1_4: back+run 215 cm/s at -179,
      back+left 216 at +143, back+right 227 at -130, left / right 611 at +-90.7, forward+left 535 at +45 (unchanged),
      walk back 190. Open: the speed rule isn't understood - backward runs are only ~20 % faster than the
      back-pedal, the strafes faster than the forward run (~500). Owner to judge; tune per clip if needed.
      Without Contracts nothing changes (the clips aren't found, the stock handles stay).
- [x] Disable auto-drag after a melee kill from behind (the garrote_drag flow). DONE 2026-11-30 (branch movement):
      `garrote_drag = no` in mod/features.ini (the feature stays, off; `tests/test_no_auto_drag.py` checks the switch
      and that no built being.sdl sends "DragdeadBody"). The tests that use the drag as a set-up (test_garrote_real /
      _camera / _action, test_sprint_modifier, test_disguise_drag) patch it into their private level copy themselves
      (test_garrote_real.add_check). tools/nexus_shots.py still waits for RRDRAG - its garrote shot needs the switch on.
Disguise / bodies
- [x] While dragging a body, taking its clothes is instant - make the clothes animation play out; and any movement
      still skips the clothes animation (both halves must play). DONE 2026-11-30 (branch movement, c47turn Disguise
      section, c47turn.ini [Move] DisguiseFull=1, `tests/test_disguise_drag.py`, `tests/test_disguise_noskip.py`).
      Measured (`scratch/mv_drag_clothes.py`, real fibre-wire kill -> drag): with a body in hand the action key starts
      Change_Clothes as usual (suit swap at clip frame 60, ~65-70 game frames later) but 47 keeps the drag state
      (hero+0x3034 bit 0x200000) through it - the drag pose covers the clothes animation, so the suit just changes.
      Now the start stubs (0xfdd9908 / 0xfdd9f0f; 47 in ebx / esi) call `cl_start`: if 47 drags (0x600000) he lets go
      first with hero vfunc 0x934(0) (0xfddec70, ret 4 = the engine's drag toggle: clears the bits, MSG_DRAGEND to the
      body; vfunc 0x938 is the second drag kind). Stock: still dragging, walks off 126 cm with the body; now drag off at
      frame 10, swap at frame 73, 0 cm walked in 8 s.
      Both halves: Change_Clothes is 238 frames at 25 fps (9.52 s, all levels; record found by name in 47's clip array).
      The engine reports it "playing" (vfunc 0x548 = [[hero+0x1f6]+0x28] +0x88 flag) for EVER after the clip ends - only
      a move stops it - so holding the movement bits while "playing" froze 47 for good (first try). `cl_block` holds
      them until the suit swap (DisguiseNoSkip) and, with DisguiseFull, until the clip length has passed in game time
      (sysinterface +0x37c5); after that a move cancels as stock. Forward held from the action key: 0 cm at 1 s and
      8 s, 334 cm at 13 s (C1_2).
Items / quick select
- [x] NEW BUG: while scrolling through weapons 47 sometimes selects one without the confirm click (quick-select /
      wheel code). Fixed 2026-11-30 (branch menus-gfx, c47menu items.rs, `tests/test_wheel_items.py`): that was the
      WheelItems design - it clicked the highlighted row by itself 0.7 s after the last notch, so a pause while
      scrolling took the item. Now the wheel only opens the menu and steps rows; the player's left click (the
      game's own) takes the item (pad: LB/RB, then Fire). The old behaviour is opt-in: c47menu.ini `WheelTakeMs`
      (ms, 0 = off = default). Test: 2 s after the notches the menu is still open and 47's hands unchanged, then a
      click takes the Silverballer / Loud Silverballer.
Laptop / menus / HUD (c47menu laptop, c47gfx, c47hud)
- [x] Map zoom with widescreen: zoom heads into a corner instead of the mouse / map centre. Fixed 2026-11-30
      (branch menus-gfx, c47menu laptop.rs map_anchor, `tests/test_map_zoom_anchor.py`, wide by default, `--43`).
      The zoom 0xfd37d40 keeps the map point under (double [StateLocation+0xaf], double [+0xb7]) still:
      x = (ax - ((W-640)/2 + 140)) / 458 - 0.5, y = -((ay - (H - ((H-480)/2 + 135))) / 277) - 0.5 (W, H =
      ZSysInterface +0x19/+0x1d; viewport 458x277 at (140,135) of the centred page, constants 0x0feb6d38..50; ay
      counts from the bottom). Only the engine's own drag-zoom (mode 2 in 0xfd38180) fills that point from the cursor;
      on our wheel path it held leftover memory (1.4e-312 / 3.9e233 on C1_2 in both 4:3 and wide,
      `scratch/probe_map_anchor.py`), so the view was pushed until the pan clamp stopped it = a corner. The map hook
      stub now saves the StateLocation (data block +40) and every wheel notch first writes the mouse pointer's
      position (layout units, clamped to the viewport; no pointer = the viewport centre). Export c47menu_map_anchor.
- [x] Loud Silverballer texture broken in the buy-menu preview. Fixed 2026-11-30 (branch menus-gfx,
      `rr_laptop_hires.py` donor order; `tests/test_laptop_previews.py` checks every preview shows a model but can't
      tell a scrambled texture from a right one - checked by eye with the scratch probes). Only the laptops that got their models from
      the build (C1_4, C2_2, C3_1): the grip showed the slide's striped texture. Those took the Hardballer from C1_1's
      laptop (first donor by name). Mesh, UVs, face lists, texture bytes, position and matrix of the copy were all
      byte-identical to C1_1's and C2_1's own models (both render fine in their own laptops), yet the copy rendered
      wrong; the same model copied from C2_1 (together with the other pistols) rendered exactly like stock
      (`scratch/hires_donor_variant.py` + `scratch/probe_hardballer_preview.py`: preview contrast 14.0068 = stock
      C1_1's). Root cause in the engine NOT found - the copy differs only in where it lands (texture ids, buffer
      offsets, order of the transplants). Now donors are tried most-useful first (the laptop holding the most missing
      models), so models come from as few donors as possible; C1_4, C2_2 and C3_1 all render the Loud Silverballer
      like stock (contrast 14.0068). Ruled out on the way: the shared 16x16 grip texture "DesertEagle_05" held twice
      (deduplicating it did not fix the preview, and C2_2 holds two Beretta textures twice and renders fine); reusing
      an identical target texture under its id instead of copying (tried as c47_transplant reuse_identical) made
      C2_2's laptop kill the game at start - dropped. If another (i) preview looks wrong, try that model from
      another donor first.
- [ ] BACK BURNER: zoom + pan the gun preview in the buy screen. Not started (StateWeapon 0xfd408a0, its message
      handler 0xfd40480 dispatches by message type to a 0x46-byte helper object, vtable 0x0feb7fa0 - the model's
      rotation / camera live there; to read next).
- [ ] Higher-resolution HUD elements, especially the laptop briefing and its text. RESEARCHED 2026-11-30 (branch
      menus-gfx), not implemented yet:
      - The laptop / briefing text is NOT a bitmap font: AllLevels/LapTopMain.zip holds TrueType files
        (Bitmaps/Fonts/BNKGOTHL.TTF = Bank Gothic Light, timesi.ttf), rasterised by a statically linked FreeType in
        HitmanDlc. Class ZTTFont ("File FontFile, long FontSize, ..."; source Z:\Hitman\Laptop\Source\ZTTFont.cpp):
        0xfd4cd90 loads the file and calls FT_Set_Char_Size(size << 6, 72, 72) (0xfe8e110, size = this+0x26c) - so
        glyphs are rendered at exactly the 640x480 layout's pixel size and then magnified (c47hud / widescreen scale
        the whole 640x480 laptop up): that is why the text looks soft / blocky at 1080p+.
        0xfd4d2xx (after "error: no outline") renders one glyph into a texture page (rect allocator at
        this+0x277, new page 0xfd4d130), glyph metrics from the FreeType slot (+0x18 width, +0x1c/+0x24 bearings,
        26.6 fixed point >> 6) drive both the page rect and the layout.
      - Plan (needs more RE, not safe to rush): raise the dpi passed to FT_Set_Char_Size to 72 * k (k = the laptop's
        screen scale, e.g. 2 at 1080p) and divide the glyph's on-screen quad size and advance by k where the 0x60-byte
        glyph record (malloc 0x60 at the top of that function) is filled, so layout stays identical while the texture
        has k x the pixels. To find: the record's fields and the draw path that turns them into quads; check the
        page size limit (bigger glyphs = more pages).
      - Other laptop / HUD art (buttons, frames, the map) are ordinary level textures (Pack.PAL/.DXT, mostly 64-256 px):
        hi-res replacements are possible per texture with the existing texture tools (same id, bigger image) but are
        art work, not code.
- [x] Graphics: when an applied setting needs a restart, ask "Restart now?". Done 2026-11-30 (branch menus-gfx,
      c47gfx, `tests/test_graphics_restart.py`). Apply (StateConfigDisplay vfunc 0xd4, 0xfd29c30) gets the driver
      DLL name at settings +0x1d (the screen's +0x13c; it passes it on to the render config vfunc +4, and EngineData's
      ini writer saves it as DrawDll). A restart is needed when that DLL is not the loaded renderer, or (widescreen fix)
      when the picked size differs from the running one (h1w reads h47.ini at start). After the writer has saved
      Hitman.ini, c47gfx shows a Windows Yes/No box on the game thread ("The new display driver is used after a
      restart. Restart the game now?"). Yes: hitman.exe refuses a second copy (CreateMutexA "Hitboy" at the top of
      WinMain, hitman.exe 0x401000 area, BEFORE System.dll and so before any plugin loads), so the plugin starts
      32-bit rundll32 with its own export `c47gfx_relaunch "<pid> <command line>"`, which waits for this process to
      exit (max 30 s) and starts the same command line in the same folder; then the game ends itself
      (TerminateProcess - the ini is already written; Windows restores the display mode). Env
      C47GFX_RELAUNCH_DRY=1 records the answer instead (tests).
      FOUND ON THE WAY: the stock screen never saved a new driver - EngineData's writer writes "DrawDll" from the
      RUNNING renderer (ZSysInterface +0x38f9 -> +4), so Hitman.ini kept RenderOpenGL.dll after picking Direct3D and
      a restart came back on the old one. c47gfx now rewrites that line (first uncommented "DrawDll ..." line of the
      Hitman.ini the game started with; other lines untouched) before asking.
      Not covered by the test: the widescreen-fix size case (same code path, other reason) and a real relaunch of
      the game (the helper itself is tested with a stand-in process and command).
      Test harness: the box is modal on the game thread, so a lockstep frame holding it never ends - the test
      lets frames run freely from the Ok click on, one game per answer (re-entering lockstep after a free-running
      stretch hung step()). Driver radio boxes: this+0x117 Direct3D (id 2000),
      +0x113 OpenGL (2001), +0x11b 3DFX/Glide (2002); labels are literal strings, not locale keys.
- [x] 1440p: everything too big and the window bleeds onto the second monitor (likely Windows display scaling: the
      game isn't DPI-aware). Fixed 2026-11-30 (branch menus-gfx, c47gfx, `tests/test_dpi_aware.py`): hitman.exe has
      no DPI manifest, so with OpenGL (and Glide) Windows treats it as DPI-unaware and stretches its window by the
      scale factor (125-150 % at 1440p). The Direct3D path never had it: DDrawCompat sets per-monitor awareness
      itself (its log: "Initial DPI awareness: unaware ... changed to permonitor"). c47gfx now calls
      SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2) (fallbacks V1, SetProcessDPIAware) while it loads; the
      real ASI loader (dsound.dll, pulled in by Sound.dll) loads it before System.dll creates the game window.
      Measured from outside (GetDpiAwarenessContextForProcess + GetWindowDpiAwarenessContext of the game window):
      per-monitor aware with the plugin, unaware without. Export c47gfx_dpi() = what was set. Please check on the
      1440p screen (the window size itself isn't measured here).
      HARNESS: this machine's desktop is at 125 % (120 dpi). With the game DPI aware, headless menu clicks all missed
      (test_graphics_menu "screen opened" FAIL; PASS with the previous c47gfx; making the Python side aware did not
      help) - the posted-mouse-move cursor walk is calibrated on an unaware game. So tools/re/headless.py sets env
      C47GFX_NO_DPI=1 (games inherit it; c47gfx then skips the call) and only test_dpi_aware removes it. Real input is
      not affected as far as known: the Direct3D path has always run per-monitor aware through DDrawCompat.
- [x] Renderers: explain OpenGL / Direct3D / 3dfx (Glide) and their unique features; mark the best "(recommended)"
      in the Graphics menu. Done 2026-11-30 (branch menus-gfx): the OpenGL radio box reads "OpenGL (recommended)"
      (c47gfx repoints the label push at HitmanDlc 0xfd2a2db; checked in `tests/test_graphics_restart.py`).
      What each one offers (from each renderer's caps function = the render config vtable slot +0x14, which greys
      the Graphics screen's boxes; strings in the DLLs; the install's DDrawCompat / nGlide files):
      - OpenGL (RenderOpenGL.dll; caps 0xfb72410): anisotropic filtering if the driver has
        GL_EXT_texture_filter_anisotropic, texture compression if GL_ARB_texture_compression; no antialiasing.
        Everything the mod adds to rendering is OpenGL-only: every display mode incl. widescreen in the Resolution
        slider and the "Trilinear filtering" box (c47gfx), 16x anisotropy (c47menu MaxAnisotropy), on-screen messages
        (c47menu Messages), DPI awareness without DDrawCompat, and the whole test suite runs on it. The widescreen fix
        works with it (the owner's setup). No frame cap; vsync = the graphics driver's default.
      - Direct3D (RenderD3D.dll = Direct3D 7, run through DDrawCompat v0.6.0's ddraw.dll; GOG's default DrawDll):
        caps 0xfb82860 log "Supports antialias / anisotropy / dxt / trilinear filtering" from the D3D device caps, so
        the stock "Full-scene antialiasing" box really works here (and only here). DDrawCompat adds: a 60 fps limit
        (GOG's DDrawCompat.ini FpsLimiter=flipstart), borderless fullscreen, per-monitor DPI awareness, and its own
        in-game settings overlay (Shift+F11: forced antialiasing, texture filtering, resolution scale = supersampling,
        vsync, display filter). Resolution list: the renderer's fixed 4:3 table only (640x480 .. 1600x1200).
        None of the mod's OpenGL hooks apply (no messages, no extra modes, no forced 16x anisotropy).
      - 3DFX/Glide (Render3DFX.dll + nGlide's glide/glide2x/glide3x.dll): its caps function writes nothing, so
        anisotropy / antialias / compression boxes are all greyed. nGlide draws through Direct3D 9 or Vulkan,
        always in 32-bit colour internally, can upscale and keep 4:3 ("Preserve original" in nglide_config.exe);
        antialiasing / anisotropy only by forcing them in the GPU driver panel. Unique: the original Voodoo-era
        look (Glide's gamma / texture handling). Fixed 4:3 mode table; not covered by the test harness.
      - Recommendation: OpenGL. Direct3D is the fallback if a GPU driver has OpenGL trouble (and the way to real
        FSAA); Glide is for nostalgia.
Levels / AI / physics
- [x] C1_4 Agent Smith: continue his escape - out of the restaurant, down the street, around a roadblock (out of
      bounds), on until he turns the corner out of sight. DONE 2026-11-30 (branch levels; `smith_escape`,
      `tools/rr_smith_escape.py` ROUTE, `tests/test_smith_escape.py`): after the basement stairwell he runs out of the
      front door (C1-4_Entrance, steps (-750, 0, 300)), west along the street, through the widest gap of the roadblock
      (striped sawhorses RoadSign+Lamp03..08, x -4575..-4792, out of bounds for 47; waypoints at z -400 either side,
      >= 88 cm from every sawhorse), along the south side to the T junction at the street's west end (RoadT_02,
      x -6850) and round the corner into the side street ((-7050, 0, -1300)) - then teleported to the level's own exit
      point PosExitCia (-7100, 0, -1800, just round that corner) and hidden; ~94 m. Findings: the baked path grid has
      the road (z ~-150) and the south side (z <= -350, where the side street starts) west of the roadblock as two
      areas joined only beside the roadblock - a target across them makes the pathfinder run back east 27 m
      (`scratch/smith_route_probe.py x y z ...` prints where RunToAbsolute legs take him; `scratch/look_at.py x y z tag`
      = 4 screenshots from a spot). GSC: a negative literal or any expression as an argument to a SCRIPT function is a
      parse error (native calls take them) - pass variables.
- [x] C1_4 restaurant: a guard by Lee Hong's table walks INSIDE a pillar. DONE 2026-11-30 (branch levels; switch
      `dinner_paths`, `tools/rr_dinner_paths.py`, `tests/test_dinner_paths.py`). It is Tzun walking to dinner: from his
      garden spawn through the balcony door (-1750, 5500) the path to his chair hugged WoodPole_04 (-1325, 5625;
      the six Restaurant1 poles are 50 x 50 cm) and cut its corner - 39 cm from its centre = ~14 cm inside for a
      25 cm body (`scratch/pillar_probe.py [secs] [--dinner]` samples every character vs every pole; without dinner the
      closest is a waiter at 32 cm from WoodPole_17 - not changed, report if a waiter is what you saw). The path grid
      is baked in the editor (Pathfinder.PathInfo, 25 cm cells, a 1 MB undocumented blob; the PathObstacleRest boxes,
      +-50 cm, only mattered at bake time) and straightening cuts corners, so the fix is in his script: three waypoints
      (inside the door, 1.45 m south of the pole, past it) before the chair: now >= 116 cm from every pole, same seat,
      ~1 s later. tests/test_dinner.py's turn-taking rule went 2.5 -> 2.0 s (speakers wait for RR_SpeechUntil, a
      2.1 s reply can be followed after 2.1 s - Tzun's first warning now lands there).
      Not checked: other NPCs elsewhere grazing poles (only Restaurant1 / Bar1 poles probed).
- [x] C1_4: glass shot out of the skylight above Lee Hong's table freezes in mid-air. DONE 2026-11-30 (branch levels;
      switch `debris_gravity` = c47menu.ini [Menu] DebrisGravity, `plugins/c47menu/src/debris.rs`,
      `tests/test_glass_gravity.py`). Broken pieces are quasi-rigid bodies (routine vtable 0x0fece324, 0xf6 bytes:
      +8 geom, +0xa0 step count, +0xa4 / +0xa8 energy filter / threshold, +0xe0 awake byte; geom+8 = position). Per
      body per frame 0xfe69a60 steps min(dt, 0.05) s (0xfe69c30) and puts it to sleep (frozen where it is) when the
      step count reaches 0 or a4 = a4*0.9 + E drops below a8 (x1.004 per frame) - all counted in FRAMES. The skylight's
      pieces get 200 steps (0xfe67900 / 0xfe679b3; others 1000 / 400): 6.7 s at 30 fps, 1.2 s at 165 fps -> every piece
      froze at the same moment, several in the air (measured: hardware write watch on +0xe0 -> 0xfe69c9d,
      `scratch/glass_sleep_probe.py`). Fix: counts x32 and the frame's decision in a stub: n = dt * 30, count -=
      round(32 n), a4 = a4 * 0.9^n + E n, a8 *= 1.004^n - exactly stock at 30 fps. Test (guard in Restaurant1 shoots the
      skylight with 47 in the room - with nobody in the room the hit never registers; 18 pieces tracked from memory):
      stock 165 fps 2-5 pieces asleep 250-600 cm up at 1.3 s; fixed 165 fps all 18 on the floor / table, asleep at
      rest after 2.5-3.8 s; 30 fps stock = fixed. Cost: a falling piece is simulated as long as it is at 30 fps
      (seconds, ~20 pieces) - no measurable frame-time change looked for. Applies to every shattering object (bottles,
      vases, mirrors) in every level.

## Playtest feedback 2026-11-29 evening (your list, in your order)
- [x] Laptop buy menu: on some screens the weapon preview (the (i) button on the right) shows nothing.
      Fixed 2026-11-30 (feature laptop_hires_previews, `tools/rr_laptop_hires.py`, `tests/test_laptop_previews.py`).
      The (i) screen (StateWeapon, HitmanDlc 0xfd408a0) looks the model up by the engine's item table (0x0feb63b0,
      24-byte rows: flags, item name, hi-res name - e.g. GunBeretta92 -> "Weapons\Beretta92_Hires"; weapons, then
      equipment "Items\...") under the laptop's clip group AllLevels/LapTopMain.zip/AllLevels/Items_hires.zip
      (0xfd302f0 builds the path). The stock C1_4, C2_2, C3_1 and C4_3 laptops have no "Weapons" group there at all
      (only Items), so every weapon preview was empty; the other laptops render (glReadPixels probe,
      `scratch/probe_weapon_preview.py`). The build copies each missing model subtree from a stock laptop that has it
      (`c47spk.insert_object` + `c47_transplant`, textures included; fresh laptops get full Pack.PAL/.DXT first via
      c47_unrepeat). Lightmapped faces (e.g. the Oyabun knife) are copied as plain textured faces
      (`transplant(drop_lightmaps=True)`) - they render fine under the preview's own lights. Not fixable this way:
      GunDerringer (C1_4) and RifleMinigun (C2_2) - no stock laptop has their hi-res models. C4_3's shop lists
      nothing (it gets the models anyway; the test only checks it still boots to its Equipment page). C1_1 (M16A2), C2_1 (Uzi) and C5_1 (Pentagon knife,
      fibre wire) also hold a weapon or two without a model; they get them too (in C2_1 / C5_1 those aren't on the shop
      page - every row there already rendered). Only weapons:
      the laptops also list non-shop items (envelopes ...) without models, left alone.
- [x] Laptop: Backspace / Esc should really press the on-screen back / power buttons (with their click sounds).
      Done 2026-11-30 (c47menu laptop.rs, `tests/test_laptop_buttons.py`; `test_laptop_keys.py` still passes).
      The stock back key (Esc, 0xfd229c0) calls the state's [vtable+0xc0] directly - no sound. Now Backspace puts the
      menu cursor on StateBackgroundBase/ButtonBack and clicks it (WM_LBUTTONDOWN/UP at the window centre, 30 ms apart,
      from the worker like QuickRestart's OK), Esc does the same with StateMain/ButtonPower (fallback: the old
      StateExit call when no power button is shown; Backspace falls back to the game's Esc when no back button is).
      `laptop_back(hwnd)` / `laptop_power(hwnd)` are what input.rs's Back / Menu actions call on the laptop (keyboard
      and controller alike);
      export `c47menu_lap()` counts finished clicks (back | power << 16) for tests.
- [x] Map screen: zoom with the mouse wheel.
      Done 2026-11-30 (c47menu laptop.rs, `tests/test_map_zoom.py`). The map page (Enter x3 on a briefing laptop)
      is StateLocation (vtable 0x0feb7798, not in the object table - the test finds it by a heap scan). +0x8c = Update
      0xfd37320, every frame while the page is up: PageUp / PageDown (KeyDown 0xfd38410 sets bits 0x10 / 0x20 of
      [this+0x9e]; arrows pan) zoom at -/+2000 a second through 0xfd37d40(double* pan, double zoom_delta): distance
      [this+0xa3] *= 1 + delta * 0.00025, clamped to 1200..[this+0xab] (10000 on C1_2, the page opens fully zoomed out).
      c47menu hooks the vtable slot; each wheel notch = delta 600 (x0.85 / x1.15), applied on the next map frame.
      C1_2: 9999 -> 6141 after 3 notches in. `map_zoom_step(steps)` is callable from any input source; the
      controller's PageNext / PagePrev already send PageDown / PageUp = the map's own zoom keys.
- [x] First person: can't look left / right. Not reproduced as such (2026-11-29, branch fp-sprint); the likely cause
      (mouse control switched off, below) is now fixed - please confirm. If it still fails: does the mouse do
      nothing, turn too slowly, or drift back, and does it turn 47 in the normal view?
      Measured (`scratch/fp_probe*.py`, c47menu now exports the view matrix the camera gets, `c47menu_fpview`):
      mouse X turns 47 directly in every view (input handler HitmanDlc ~0xfdf102f: turn = (last mouse x - sysi
      +0xa95) x sysi+0x37dd x const into hero+0x2e59, bits 0x20/0x40 in the state word) at 0.032 deg per px with
      Mouse Speed 4 (linear, no cap: 300 px/frame = 9.6 deg/frame), and the FP view follows exactly (-64.0 vs -64.0
      deg for 2000 px) standing, walking, running, strafing, sneaking, backing up; also after 90 s in first person
      (the follow distance easing to 0), in real time at 165 fps (view leads 47 by up to 5 deg while turning, equal
      at rest) and with the widescreen fix through the real ASI loader (1280x720 window). One way to get exactly
      "can't look": your Hitman.cfg binds ToggleMouseControl to F1 - it flips hero+0x900, and with it off the mouse
      turns nothing in ANY view (no camera orbit either). The level start restores it from the campaign value
      "lMouseCon" (0xfd069b2 -> player vfunc 0x940, the only caller of the setter 0xfddb160; no script reaches it),
      so one stray F1 keeps the mouse dead through later missions. Your answer (mouse left/right does nothing at
      all in first person) fits: the mouse reaches the game only through the renderer (RenderOpenGL 0xfb99ac0:
      cursor minus window centre added to sysi+0xa95 / +0xa99 for both axes alike, then SetCursorPos back to the
      centre; nothing view-specific), c47menu's window hook passes WM_MOUSEMOVE on untouched in first person, and
      our first-person pitch reads +0xa99 directly whatever mouse control is set to - so with mouse control off,
      up/down still looks in first person while left/right does nothing. FIX (likely cause): c47menu keeps hero+0x900 on
      every frame in first person (`fp_mouse_on`; leaving first person leaves it on). `tests/test_first_person.py`
      switches it off before the mouse step: on again 3 frames later, view and 47 turn -64.0 deg for 2000 px,
      walking +1.1 deg off the view.
      Second candidate: a game window the engine counts as "inactive" ignores the mouse while keys still work (the
      FP test turned 0.0 deg under run_all load until it posted WM_ACTIVATEAPP + WM_ACTIVATE first) - e.g. after
      Alt+Tab, if the game misses the activation. That would hit the normal view too.
- [x] First person: walking isn't straight relative to where the camera looks. Same cause as above, FIXED in playtest
      004 (frozen view, 47 walked his own way). Was: NOT REPRODUCED: walking straight
      in first person the view stays 0.5 deg off the walk direction every frame (`scratch/fp_probe9.py`, also with
      h1w), the picture expands from the screen centre (focus of expansion x 0.50 / y 0.50, with h1w at 1280x720
      x 0.53, `scratch/fp_foe.py`), and strafing goes 90 deg sideways. Same question as above.
- [x] Anisotropic filtering (textures blurry at low angles). FIXED: the menu's checkbox = ini Anisotropy, clamped
      to 0..2 by system.dll and passed to GL as the max anisotropy (2x), and the renderer's setter only runs when the
      setting is applied. c47menu now hooks RenderOpenGL's glTexParameteri import: whenever a texture's min filter is
      set (every texture, at creation) and the setting is on, it also gets MaxAnisotropy (16x) (`tests/test_anisotropy.py`,
      `test-results/anisotropy_compare.png`). Keep "Anisotropic filtering" ticked in Options > Graphics.
- [x] Sprint as a modifier (modern Hitman): hold the run key + any direction = sprint that way, instead of run
      overriding walk forward. DONE 2026-11-29 (c47turn Sprint section, c47turn.ini [Move] SprintModifier=1,
      `tests/test_sprint_modifier.py`). How the game moves 47: the input handler (HitmanDlc ~0xfdf0c80, key actions
      by name) clears the state word hero+0x3034 and ORs Run 0x10002 (walk forward 1 instead while byte +0x77a is
      set), WalkForward 1, RunBackward 6, WalkBackward 5, WalkLeft 8, WalkRight 0x10, TurnLeft/Right 0x20/0x40;
      0x200000 = dragging, 0x100 = standing. The picker 0xfdeae00 chooses the animation slot (+0x945) and the
      direction: bit 1 (walk) is tested BEFORE bit 2 (run); run + left/right plays Run*Str*Left/Right (slots
      +0x18f9 / +0x199d; the cached run set also has Run +0x1855 and Run*Backward* +0x1a41 - the walk-backward slot
      +0x1d75 is the same animation) but still subtracts the forward row -> a 45 deg diagonal. Stock numbers
      (C1_4, fresh game per combo): run alone = run forward 500-573 cm/s, W+run = walk 144-152, A/D+run = 525 at
      +-45 deg, W+A+run = walk diagonal 140. Fix: hook at 0xfdf118b (after the handler's last write): run + W/S ->
      walk bit cleared (Run / Run*Backward), run + A/D only -> flag for a second hook at 0xfdeb148 that skips the
      "dir -= forward row" -> straight sideways; run alone -> cleared (stands). Now: W+run 500 cm/s at +0.6 deg,
      A+run 525 at +90.7, D+run 506 at -90.3, W+A+run 500 at +43, run alone 0, S+run 173 at -178 (the game has no
      faster backward run: Run*Backward* is the back-pedal walk-backward uses too). The run-strafes are real
      sideways run animations (`test-results/sprint/sprint_strip.png`, `scratch/sprint_shots.py`); per frame the
      motion is purely sideways (`scratch/sprint_vel.py`).
      Open question for you: should S + run be faster than walking back (it would slide the back-pedal animation)?
- [x] C1_4 garden guard (path to the fountain): says "leave immediately" but does nothing when you walk in; 47 stays
      in the talking animation after the conversation. FIXED 2026-11-29 (branch c1-4-scripts, `tests/test_door_guard.py`):
      - The guard is a C1_4_DoorGuard (garden: AsianBodyguard_YoungGardenNearMeetingRoom, door DDoor12_03 to the
        meeting room / VIP wing, and AsianBodyguard_YoungGardenNearBackroomDooor - same script, both fixed). Stock:
        entering his warning box = gesture + NoEntrance line, then nothing; the only teeth were the OpenDoor2 event,
        which no C1_4 door sends (plain ZGROUP_DoubleDoor + MsgForwardToActors). Reproduced headless
        (`scratch/garden_guard_probe.py`): warned, opened the door, walked into the meeting room, nothing.
        Now (switch `door_guard_teeth`, `tools/rr_door_guard.py`, needs guard_escort's HUD lines): after the warning he
        watches; 47 at the door / past him towards it, or still in the doorway after 6 s = final warning ("Leave
        immediately!" + HUD), still there 5 s later = "guards are hostile" + attack; out of the box and away for 2 s =
        back to guarding; back in the box within 2 minutes of a final warning = attack at once.
      - Talk loop: Dialog.ShowText with two actors starts loops on BOTH (gsc.dll 0xfbf2f89 -> actor vfuncs 0x6f0 =
        Listening0x, 0x6f4 = UB_Talking0x, HitmanDlc 0xfda5140 / 0xfda5180 play entry [+0x278 / +0x288 + i*4] of the
        character's animation table; which actor gets which follows a turn flag shared with ToggleCamera); only
        Dialog.Leave after Dialog.Enter resets them (vfunc 0x6b0(0)). Our in-world speech set 47 as actor B and never
        entered/left -> 47 kept UB_Talking. Now every R&R in-world line (rr_free_speech, rr_trespass, rr_small_talk,
        door watch) sets only the speaking NPC (actor B = 0: ShowText then animates nobody; subtitle + voice as before;
        the log gets a harmless "Unable to locate actor B"). Fixes it in every level with in-world warnings.
        Detector (no anim-name field found): the buffer at [hero+0x8c] (per-vertex colours of 47's mesh) changes
        ~37 % per 0.3 s while he talks, ~6 % idle; found by diffing 47's object at the same lockstep frame in two runs.
- [x] Damage buffs not taking effect: sniper rifle should one-shot with chest hits; knife should kill from the front
      in 2-3 stabs. FIXED: engine bug - weapon damage (HitmanDlc 0xfdaf9b0, weapon vfunc 0x4e0(distance)) returns the
      ammo's NearDamage WITHOUT DamageMul below NearRange (R93 NearRange = 200 m in game units here, knives always
      near), so the mod's x2 / x7 never counted. c47menu DamageMulAllRanges multiplies the near branch too. Numbers
      (found): guards have MaxHitpoints 20 (script member), hit = damage x body-part factor (char vfunc 0x6c8, fields
      +0x1fa..+0x20e: limbs/torso 0.15-0.3, chest (part 5, armour applies) x4 = 0.6-1.2, head x10); ammo NearDamage:
      sniper 12, knife 3, pistol 3, SMG 4. Now R93 + WA2000 x3 (36 -> one chest shot), knives x4 (12 -> 2-3 stabs).
      Enemy weapons keep DamageMul 1. `tests/test_damage.py` (stock 12/3, mod 36/12).
- [x] Fibre wire: free camera (look any way) while strangling. DONE 2026-11-30 (c47turn Garrote section, c47turn.ini
      [Garrote] FreeCamera=1, `tests/test_garrote_camera.py`). The strangle (HitmanDlc 0xfde7db0) sets bit 0x8000000 in
      47's state word hero+0x3034 (~120 frames after the fire button is released in the test_garrote_real set-up;
      cleared by the animation callback 0xfdf2250 -> 0xfde7d70). Stock, mouse X does nothing during it (two lockstep
      runs with / without 2400 px are identical); the camera just follows the animated body (it swings ~100 deg with
      the animation). The follow camera (MouseConCam update 0xfce6f20) builds its whole orbit from 47's matrix (vfunc
      0x190 at 0xfce7253 -> [ebp-0x14c]; target object in [ebp-0x20]): a hook just after it (0xfce7259) rotates that
      matrix about world Y by a yaw that mouse X drives while the bit is set (same scale as 47's own mouse turn: delta
      x mouse speed sysi+0x37dd x 0.02 x 5 deg = 0.032 deg/px here), easing back to 0 afterwards (x0.85 per camera
      frame). 47 and the victim don't turn. Measured: 2400 px -> camera +76.8 deg vs the run without mouse, 47 0.0 deg;
      the strangle keeps its 119 frames and ends in the drag; 1.5 s later the camera is back behind 47 (0.0 deg).
      The test reads the final view with a test-only stub after the camera set call (0xfce7eb7), so it works stock.
- [x] Bug: a body can be dragged while sprinting sideways. FIXED 2026-11-29 (same c47turn hook, also with
      SprintModifier=0): while dragging (state bit 0x200000) the run bits are cleared, so 47 moves at drag speed and
      keeps the body. Stock (`scratch/drag_probe.py`, real fibre-wire kill as in test_garrote_real): A+run while
      dragging = 560 cm/s, the body sliding along at 253-267 cm/s and then dropped; run alone drops the body. Now A+run
      = 113 cm in 30 frames like A alone (body 88 cm), still dragging (`tests/test_sprint_modifier.py`).
- [x] Bug: the disguise animation can be skipped by moving - force the first half (the pat-down second half may
      stay skippable). FIXED 2026-11-30 (c47turn DisguiseNoSkip, `tests/test_disguise_noskip.py`: stock 214 cm walked
      in the first second, fixed 0 cm, suit swapped, then walks). Taking clothes (HitmanDlc 0xfdd97e0 / 0xfdd9ec0) plays
      "Change_Clothes" and registers a frame-60 callback (0xfdb2800(60.0, thunk 0xfdf2260 / 0xfdf2200) -> 47's vfunc
      0x954 / 0x95c = the suit swap); the input handler (0xfdf1320) stopped the animation on any movement bit
      (state & 0x380007f). Now the start sites clear a flag, the thunks set it, and until then the cancel check drops
      the movement bits instead. Lead (found 2026-11-29 on the sprint work): 47's input handler, right after setting the
      movement bits, tests hero+0x3034 & 0x380007f at 0xfdf1320 and if any is set and "Change_Clothes" is playing
      (vfunc 0x548) stops it (vfunc 0x4fc / 0x844 / 0x4f8) - the place to hold the first half.
- [x] Bug: during a fibre-wire strangle, grabbing the enemy's weapon breaks out of the animation. FIXED 2026-11-30
      (c47turn Garrote section, c47turn.ini [Garrote] NoActionBreak=1, `tests/test_garrote_action.py`). Any action
      animation on 47 replaces the strangle animation and fires its end callback early (write watch on hero+0x3034:
      0xfde7d70 <- anim callback flush 0xfdb26b0 <- play-animation 0xfdb5536); the victim's script still dies, but 47
      is free at once (stock: 26 frames instead of 119). Two ways in, both from the action key: (1) "Take clothes" (the
      action list's default next to the victim) = 47's message handler 0xfddeec0, message [hero+0x96d] at 0xfddf3fb ->
      vfunc 0x950 / 0x958 (0xfdd97e0 / 0xfdd9ec0, "Change_Clothes"); (2) "Pickup <gun>" (the victim drops his AK ~10
      frames in) = a different message passed to the base handler 0xfda51c0, which queues it with 47's vfunc 0x5b0
      (0xfd9b030(0x2000, item), queue run by vfunc 0x5b8 -> pickup animation; traced in a plain pickup: the 0x96d branch
      is not reached). Now, while the strangle bit is set, (1) is dropped (handler returns at 0xfddf6d5) and (2) is
      refused at 0xfd9b030's entry for 47 (other characters untouched). Test: real strangle + action at frame 25 ->
      119 frames, drag as usual (stock 26); gun case: the action list is scrolled by the mouse wheel (SelectNext1 /
      SelectPrev1 = MW_DOWN / MW_UP), which headless input can't send, so the test drops the Beretta at 47's feet in
      C1_4, sets his strangle bit from the test and presses action: stock he picks it up, fixed refused; with the bit
      cleared the pickup works again. Note for test writers: a remote call (capture_text, plugin_call, vfunc calls)
      during the strangle disturbed the lockstep run (once ended the strangle by itself) - read memory instead.
- [x] C1_4: make the agent-rescue cutscene skippable. FIXED 2026-11-29 (switch `skip_smith_cutscene`,
      `tools/rr_skip_cutscene.py`, `tests/test_skip_smith_cutscene.py`): the engine already skips cut sequences on Esc -
      HitmanDlc CutSequence.cpp: a FullScreen sequence enables the action "DropCutSequence" (default key VK_ESCAPE,
      table entry 0xfef3e40, action map "CutSequenceActionMap") and the per-frame update 0xfe13820 ends it when that
      action is pressed unless the list's MustFinish flag is set (init 0xfe10fd0: FullScreen -> +0x5d, MustFinish ->
      +0x5e). C1_4_FreeCIA.zip/CutSequenceList had MustFinish = 1 (most of the game's sequences have 0); now 0.
      Esc ends it within 0.1 s at any point (tested 0.5 / 4 / 12 / 17.5 s of ~19 s, with the shipped plugins
      loaded); the agent gets CutSequence_End as usual -> "received safe location", Leaving. Only difference: 47 keeps
      his pose of that moment (0.1-1.2 m from where a full viewing leaves him), the last frame isn't played.
      Lei Ling's two sequences: done 2026-11-30 (skip_lei_cutscenes, see the backlog entry below).
- [x] C1_4: Agent Smith still disappears a few steps outside the door (needs exit points farther out). FIXED
      2026-11-29 (`rr_smith_escape.py`, `tests/test_smith_escape.py`): after PosPreExitCia1/2 he runs on with
      RunToAbsolute(3700, 0, 2550) - the level's pathfinder takes him up the cell-block stairs, along the basement
      corridor past the "Stairs2" guard post and up the far stairwell (C1-4_BasementStairs02) to its door; measured
      19.6 m from the cell, 12 s, three corners out of sight, then he vanishes (was 4.6 m / 1.5 s). No new level
      objects needed (`scratch/smith_probe.py X Y Z` shows where any target takes him).
- [x] **Controller stage 2 - gameplay** DONE 2026-11-30 (c47menu `pad_game.rs`, [Controller] Gameplay/LookSpeed/RunAt,
  `tests/test_controller_game.py`: left stick walked 366 cm, right stick turned 84 deg in 1 s, D-pad up -> pistol, RT
  fired). Keys are posted as messages with the scan codes of the player's own Hitman.cfg; the right stick adds to the
  engine's mouse accumulators (ZSysInterface +0xa95 / +0xa99). Lesson: the worker must not call pointer() every tick -
  its 300 ms "no pointer" cache made the game thread drop a pad press during a screen change (input.rs
  menu_up_worker has its own uncached check).
- [ ] **Input actions + controller support (planned, asked 2026-11-29)**: menus / laptop must react to ACTIONS
      (Up, Down, Left, Right, Accept, Back, PageNext, PagePrev, Menu), never to hard-coded keys; keyboard, mouse wheel
      and controller are sources mapped onto them (one remappable table in c47menu.ini). Controller = XInput (part of
      Windows: xinput1_4.dll / xinput9_1_0.dll, resolved at runtime, polled by the plugin worker): D-pad / left stick
      -> Up/Down/Left/Right with key-style repeat, A = Accept, B = Back, Start = Menu, bumpers = page/tab. Stage 1:
      refactor MenuKeys (nav_step / nav_click / slide) + LaptopKeys onto actions, add the XInput menu source.
      Stage 2 (gameplay): left stick -> movement (run as a modifier, matching the sprint change), right stick ->
      camera/aim via the mouse path first person uses, triggers -> aim/fire, D-pad -> quick items. Every new menu or
      laptop feature (e.g. the laptop button presses) should go through the action layer.
      [x] STAGE 1 DONE (2026-11-30, branch controller-menus, `tests/test_controller_menus.py`, `--stock` fails):
      `plugins/c47menu/src/input.rs` = `enum Action` + `do_action(hwnd, a, repeat)` (press / auto-repeat) and
      `end_action(hwnd, a)` (release; a press needs its release: Enter's button-up, the slider drag's end), both
      return "used" (the source eats its key). Everything runs on the GAME thread. Keyboard source = `key_message`,
      one call in window.rs replacing the old arrow / Enter / laptop Esc / Backspace blocks: arrows + Enter -> actions
      while MenuKeys is on, on the laptop Esc -> Menu and Backspace -> Back. Behaviour unchanged (test_menu_keys incl.
      --wide, test_laptop_keys, test_menu_click pass). Actions: directions = nav_step / slide / nav_settle, Accept =
      nav_click (button down / up), Back = the game's Esc (vk 0x1B scan 1 to the original window proc; = back a
      laptop page), Menu = laptop power (DATA[1] = 1), elsewhere the game's Esc; PageNext/PagePrev = the game's
      PageDown / PageUp (nothing in the menus uses them yet).
      XInput source: `XInputGetState` from xinput1_4.dll, else xinput9_1_0.dll (LoadLibraryA + the plugin's export
      walker), controller 0 polled by the worker every 10 ms (`pad_tick`; a disconnected pad retried once a second -
      XInputGetState on an empty slot is slow). Buttons -> actions via [Controller] (Up=DpadUp ... Accept=A, Back=B,
      Menu=Start, PageNext=RB, PagePrev=LB, Stick=1 + DeadZone=8000, RepeatDelay=400, RepeatRate=120, Enabled=1;
      needs MenuKeys). One direction at a time; the left stick's dominant axis past the dead zone. A press is only
      sent while a menu pointer is shown (`pointer()`) or the laptop is up - gameplay never sees the pad. The worker
      posts WM_APP+0xc47 (wParam = action | 0x100 repeat | 0x200 release) to the game window; the hook hands it to
      `pad_message` (re-checks the menu, then do_action). Finding: an Accept with no fresh direction choice must go
      to the game as Enter (as the keyboard's Enter passes through): in the level list the 1st Enter clicks the row,
      the 2nd is the GAME's Enter = start the level; a plain mouse click there does not start it (first try failed).
      Test hook: `c47menu_fake_pad(buttons, lx, ly)` (0xffffffff = off) feeds pad_read; `c47menu_paddbg()` = bit 0
      source on, bit 1 XInput found, bit 2 real pad answered, bits 8+ actions sent. Test: D-pad Right x3 -> pointer on
      Options (497,409), A opens OptionsScreen, B pops it; stick down x3 -> C1_2 row (y 225), A A -> C1_2 laptop;
      a held D-pad sends press + repeats (6 actions in 0.75 s wall).
      LAPTOP HOOK-IN: done (branch laptop-finish) - laptop.rs `laptop_action` / `laptop_end_action` are called first in
      do_action / end_action (Back / Menu click ButtonBack / ButtonPower). Original note: laptop features should not read keys. Add
      `pub(crate) unsafe fn laptop_action(h: usize, a: Action, repeat: bool) -> bool` to laptop.rs and call it first
      in `input::do_action` (and a `laptop_end_action` from `end_action` if a press needs its release), returning true
      for what it handles; Back (back a page) and Menu (power) already work there through input.rs, and laptop
      buttons are ordinary ZBUTTONs, so the directions + Accept already reach them. `laptop_up()` says when to act.
- [x] Graphics menu: what is real? FIXED (2026-11-30, new plugin scripts\c47gfx.asi, switch `graphics_menu`,
      `tests/test_graphics_menu.py`, `--stock` fails). The screen (HitmanDlc StateConfigDisplay, vtable 0xfeb5b88) keeps
      its settings at this+0x11f: w, h, depth, fullscreen (+0x12b), shadows 0..2 (+0x12f), texture 0..3 (+0x133), bytes
      +0x137 anisotropy, +0x138 antialias, +0x139 DisableDXT, +0x13a DisablePAL, +0x13b vertex lighting; vfuncs 0xe0
      fill from ZSysInterface (0xfd29eb0), 0xdc show (0xfd2ac30), 0x90 slider (0xfd2b420), 0xd4 apply (0xfd29c30), 0xd8
      Load default (0xfd2b830). ini -> ZSysInterface (system.dll parser 0xffaf1c4..): Antialias +0xa, DisableDXT +0xb,
      DisablePAL +0xc, DisableLight +0x10 (= 0 -> vertex lighting), TrilinearFiltering +0x11, Window -> +0x12 = 0,
      Resolution +0x19/+0x1d, ColorDepth +0x29, Anisotropy +0x45 (0..2, 1 -> 2), ShadowDetail +0x49 (0..2),
      TextureResolution +0x51 (0..3 mip levels dropped). Renderer reads (scratch/gfx/si_reads.py): RenderOpenGL uses
      +0xb/+0xc (DXT/PAL packs), +0x10 (light maps), +0x11 (GL_LINEAR_MIPMAP_LINEAR vs _NEAREST, 0xfb83214), +0x51;
      ShadowDetail is HitmanDlc 0xfd89613 (0 none, 1 = only 47, 2 = everyone); Antialias (+0xa) is read by nobody with
      OpenGL and its caps (vfunc 0x14 = 0xfb72410) never set bit 2, so that box was always greyed.
      What was untrue: compression / vertex-lighting boxes ticked = LOWER quality; the dead antialias box; "Load
      default" = 800x600 16-bit, no anisotropy, shadows "Hitman", texture High. Now: boxes shown inverted with new
      labels "Uncompressed textures" / "Full-colour textures" / "Detailed light maps" (display push 1<->8 at
      0xfd2ae5a.., click handlers 0xfd2b2c5 / 0xfd2b2f0 inc->neg, vertex-light click rewritten at 0xfd2b319 with xor
      al,1), OpenGL: the antialias box = "Trilinear filtering" (fill/apply +0xa -> +0x11 at 0xfd29ed7 / 0xfd29ca6, caps
      |= 2, EngineData writer key "AntiAlias" -> "TrilinearFiltering" at 0xff61bde, value +0x11 at 0xff61a94); Load
      default = desktop size, 32-bit, everything on, all shadows, full textures. Labels are NEW locale keys (RRScreen,
      RRTexturesFull, RRPaletteFull, RRLightMaps, RRTrilinear in Laptop/Options/Display, build_mod GFX_LOCALE): without
      the plugin the original labels and meanings stay. "Resolution" caption -> "Screen" (room for "(restart)").
- [x] Graphics menu: every available resolution, widescreen included. FIXED (`tests/test_graphics_resolution.py`).
      The list was RenderOpenGL's FIXED table 0xfba6d28 (640x480, 800x600, 1024x768, 1280x1024, 1600x1200, all 32-bit;
      returned by the render config vfunc 0x10 = 0xfb9be70 `mov eax, table`), and the screen matched the slider by WIDTH
      only. c47gfx: the vfunc returns its own table (EnumDisplaySettings, every size >= 640x480 + the running one; 24 on
      this machine), slider matched by width and height. The screen read +0x19/+0x1d: c47hud scales those to 853x480
      for the HUD (-> no entry -> "640 x 480") and h1w overrides them; now it shows the real size (h1w loaded: h47.ini
      Width/Height; else the renderer's +0x21/+0x25). Picking: without h1w the game switches live (from the main menu)
      and a non-4:3 size is labelled "(stretched)" (the engine has no wide FOV - scratch/gfx/exp_aspect.py: 1280x720
      without h1w = 4:3 picture widened); with h1w the pick goes to h47.ini (+ Hitman.ini) and is labelled "(restart)"
      - h1w applies its size only at start (direct +0x21 / +0x38ed writes do nothing; scratch/gfx/exp_modeset.py).
      Stock bug fixed on the way: EngineData's writer (0xff619a0, slot 0xff901d4) saved "Resolution" from +0x19/+0x1d
      right after Apply, before the renderer switched - a picked size was NEVER saved (and with c47hud it would save
      853x480). c47gfx wraps the writer: it saves the real / chosen size and the applied colour depth.
      Harness notes: in a 1280x720 h1w run the menu cursor/screenshot coordinates are the stock ones + (320, 120);
      injecting h1w before another plugin can deadlock the harness's next LoadLibrary (h1w starts a thread): load it
      last, or use the real ASI loader (sound=True).
      Not done: a wide field of view without h1w (the engine's own projection) - a separate task.
- [x] Graphics: default to maximum settings and have the Options menu show them. FIXED: switch `max_graphics`: the
      installer's first install rewrites the graphics keys of Hitman.ini (build_mod.max_graphics_ini: DrawDll
      RenderOpenGL.dll, ColorDepth 32, TextureResolution 0, ShadowDetail 2, Anisotropy 2, TrilinearFiltering, DisableDXT,
      DisablePAL, no DisableLight / Antialias; Resolution and the rest untouched; old file kept as
      Hitman.ini.before_RemasteredRestored, put back by Uninstall; later installs leave Hitman.ini alone).
      mod/setup + mod/test-setup Hitman.ini got TrilinearFiltering. test_graphics_menu checks the screen shows all of
      it ticked / at maximum.
- [x] (from the session) F9 twice = restart mission (c47menu QuickRestart, `tests/test_quick_restart.py`): 47 dies the
      way a fatal hit ends him (HitmanDlc hit handler 0xfddf965: health 0 + vfunc 0x920(1)); the death screen goes to the
      briefing laptop by itself (~20 s; Enter does not skip it), the plugin presses power (Esc via LaptopKeys) and
      clicks OK (the laptop polls the real keyboard, so a posted Enter does nothing) -> the level reloads.

## Done 2026-11-28 (all verified in game)
- [x] **C1_4 enforcers** (2026-11-29, switch `disguise_enforcers`, `tools/rr_enforcers.py`): Lee Hong's personal
      guards (C1_4_TriadLeaderGuard, 14 of them) see through a Red Dragon / bodyguard disguise if 47 lingers within
      4 m: HUD hint after ~1.5 s, then they attack (~5 s). Lessons: ObjectVisible -> ValidateAttack is an EDGE event
      (fires when 47 comes into view, not while he stays), and these guards' idle routine is blocking animations,
      so suspicion is checked at the top of each idle round + in ValidateAttack and accumulates the time between
      checks (max 3 s each); a check finding him out of sight / far clears it. Test: tests/test_enforcer.py (hint
      10.9 s, spotted 21.1 s; the guard's suit check sees 'RedDragon_Test' in the test copy).
- [x] **Options > Graphics during a mission** (2026-11-29, switch `ingame_graphics`, plugin `c47menu`): the game
      greys the entry out whenever a scene sits under the options (HitmanDlc 0xfd2bf8d: scene count > 1 ->
      button flag 0x10); `jle` -> `jmp`. Measured mid-mission: Ok keeps the mission running (47's position and the
      clock carry on), light settings are written to the game's ini IN PLACE (e.g. `ShadowDetail 2` -> `0`,
      `DisableLight` added, every other line untouched), Hitman.cfg is rewritten byte-identical. Resolution,
      colour depth and display driver are ignored mid-mission (neither applied nor saved); from the main menu they
      apply live but are never written to the ini either (stock behaviour). Test: `tests/test_ingame_graphics.py`.
- [x] **Laptop keys** (2026-11-29, switch `laptop_keys`, plugin `c47menu`): Backspace = back a page, Esc = the
      power button. Stock: Enter/Esc page forward/back (window messages; Backspace already went back too), the
      power button's handler (0xfd39900) sends the state controller "StateExit". The laptop main state's update
      (vtable +0x8c, 0xfd39970) is also the MAIN MENU's, so the hook only counts while more than one scene is
      loaded; it stamps "laptop up" and runs StateExit on request; a window subclass swallows Esc (request) and
      passes Backspace on as Esc. Also closes the F2 laptop in a mission. Main menu, options, mission Esc unchanged
      (`scratch/try_menu_keys_regress.py`, stock vs plugin). Test: `tests/test_laptop_keys.py`.
- [x] **Menus by keyboard** (2026-11-29, switch `menu_keys`, plugin `c47menu`): arrows move between the shown
      buttons of any menu / laptop screen, Enter clicks the chosen one. Generic, no per-screen tables: window
      objects (+0x08 pos rel. to parent, +0x20 half size, +0x34 name, +0x3c flags 0x00100000 = shown, +0x44
      parent); buttons = vtable HitmanDlc 0xfeb8be8 (also level-list rows, laptop buttons, check boxes, slider
      knobs); the cursor lives in the ZWindows root (0xfeb86e8) as doubles +0xd6/+0xde (window px; 0xfd45550
      clamps, moves MousePointer_* (0xfeb3ce0), hover test). Writing them + Enter -> button down, key-up ->
      button up = a real click. Only while a MousePointer is shown: in missions arrows still steer 47 (the
      user's Hitman.cfg maps them to run / back / turn). Left/Right on a selected slider knob drag it (press on the
      knob, step 1/8 of the slider ~50 ms later, release after the key-up; spread over frames). Test:
      `tests/test_menu_keys.py`.
      With the widescreen fix (fixed 2026-11-29, `tests/test_menu_keys.py --wide`, 1280x720 + h1w.asi): the layout is
      the logical screen (ZSysInterface +0x19/+0x1d, not 640x480) and the 640x480 menus sit centred via a (320,120)
      offset on the StateController. Buttons get that offset through their parents, but the MousePointer is drawn
      at its own +8/+0xc without it - adding it made the pointer land ~(320,120) off every button. Clicks stay at
      the window centre: the game moves its cursor by the change in mouse-message position.
- [ ] **In-mission save / load (asked 2026-11-29; BACK BURNER)**: the engine has no mid-mission save. What
      exists: the profile (Hitman.sav: HitmanSave / LevelSave / CurrentSavegame = credits, level, clothes,
      weapons, ammo between missions; StateSavegame.cpp) and a pathfinder cache ("Saved tree:"). A real save
      means serialising every NPC's script VM state, AI/animation state, positions, doors, items, alarms - no
      engine support. Most promising route: a same-session SNAPSHOT (quicksave/quickload) of the engine's own
      heap (ZSysMem arena + GSC VM memory) while the level's GPU resources stay loaded; lockstep runs already
      show level loads are deterministic, which may even allow restoring after a fresh load of the same level.
      Research first: what lives outside ZSysMem (render objects, sound, DirectInput), and a headless test that
      snapshots, plays on, restores and compares. Risky; weeks rather than days.
      Snapshot spike 2026-11-29 (`tools/scratch/try_snapshot.py`, lockstep holds the game between frames): restoring
      only the game DLLs' writable sections is harmless but restores nothing; the 6 heap regions holding engine
      objects (2 MB each, found via the object table) crash when restored alone (inconsistent with the rest);
      restoring every writable private region (83 MB, minus thread stacks + headless control memory) makes the game
      quit cleanly with exit code 1 a frame later (no exception). Region 0 alone rewinds the game clock (8.4 -> 4.4 s)
      but not 47. ExitProcess is never called after a full restore (traced, `scratch/snapshot_exit.py`): the
      process is killed directly - a Windows heap fail-fast (corruption check), since rolling the NT heap's own
      bookkeeping back is not safe and engine objects reference NT-heap memory. => raw memory snapshots are a dead
      end; a save system has to be structured (per object: position/rotation, health, script state machine +
      variables, inventory, alarms, doors, scene ints) and replayed into a fresh load of the level. Back burner.
      Structured-save scoping 2026-11-29 (what a restore could use): scripts have TrackLinkObj.MoveHitman(ref),
      SetAbsolutePosition / SetFacing (NPCs), ChangeSuit, Die(), COM.Set/GetSceneInt/Float, IsObjectCarrying,
      IsDeadBody; the plugins already reach 47's position/rotation (+0x8e8/+0x8c4 + the pivot the c47turn hook
      sees), the item menu (quick keys) and the object table. Staged plan if wanted:
        1. 'checkpoint lite' (plugin + small script hook): save = 47 position/facing/suit/health, items + ammo,
           which characters are dead and where their bodies lie, every scene int/float; load = fresh level load,
           then replay (kill + move bodies, place 47, give items, set scene values). Honest limits: living NPCs
           restart their routines from the beginning, alarms/escorts in progress are lost, doors reset.
        2. per-NPC position + script state (current state name + member variables via the GSC VM) - research.
      Stage 1 is days, not hours, and could confuse mission scripts (e.g. a target killed on replay counts
      again) - needs your go-ahead before starting.
      Primitive spikes 2026-11-29 (remote calls, `scratch/teleport_probe.py`, `scratch/kill_probe.py`): the scripts'
      MoveHitman / SetAbsolutePosition natives (0xfe02170 / 0xfdff020) read a reference object's matrix + position
      (vfunc 0x190) and call character->vfunc 0x5a0(&matrix 3x3, &pos): on 47 that places him anywhere (3 m jump,
      stays put, walks on). Die native 0xfe009c0 (thiscall, no args: 0xfe00690 + 0xfe007a0, flag +0x76e = 1) kills a
      chosen NPC; vfunc 0x5a0 then moves the body too. So stage 1's restore steps 'place 47' and 'kill + place
      bodies' are available engine calls (to be made on the game thread from a plugin).
      Scene ints/floats: gsc.dll natives 0xfbf1dad / 0xfbf1dbc forward to the COM object's vfunc 0x30 (SetSceneInt) /
      0x14 (GetSceneInt) (0x34/0x38 the float pair); the storage to enumerate for a save is still to be found.
      (`scratch/scene_vars_probe.py`: no pointer anywhere in private memory points at a scene variable's name string
      - the store keys by hash or embeds names in its nodes; next: watch writes of a known value set by a script.)
      gsc.dll registers the scene/global natives in 0xfbf10c5 (GetSceneInt 0xfbf1dbc, GetSceneFloat 0xfbf1d8f, SetSceneInt
      0xfbf1dad, SetSceneFloat 0xfbf1d80, ... - thunks `mov eax,[ecx] ; jmp [eax+X]`), but execution breakpoints on
      them see no calls while C1_4's guards poll scene values: compiled scripts call the interface's vtable directly
      (`scratch/scene_com_trace.py`). Next: break on the vtable target instead (needs the object: e.g. watch the
      compiled code's call site).
      FOUND the store (2026-11-29, `scratch/scene_value_scan.py`, `scratch/scene_vars_dump.py`: a probe script sets a
      distinctive value, memory scan): one list = [count][pointer array]; each pointer p -> record at p+4 =
      {EngineData vtable (+0x37b48 int, +0x37b5c float, +0x37b70 'dTime' type, +0x37b84 object ref), dword 4, name
      (C string), value right after the name (packed)}. Variables appear when first set (C1_4 after 8 s:
      StatusSafeLocation, StatusSafeCombination, SafePosition). The list object is referenced from engine memory
      but not at a fixed offset from the scene object ([sysi+0x59]->vfunc 0x30) - path from a global still open; a
      save could also find it the way the probe does (scan for a record of a known name).
      47's health = player object +0x3024 (int, 150 full), armour +0x3028 (int, 50 full) (`scratch/health_probe.py`:
      door guard shooting 47: 150 -> 126 / 50 -> 14). Inventory NOT found yet (`scratch/inventory_probe.py`,
      `scratch/item_state_diff.py`): no pointers or object refs to item groups from the player object (or one level
      below), no items parented under Hero, and the item group objects are byte-identical whether owned or not
      (giveall) - ownership lives in another object (a player controller / the HUD inventory list's source).
      The item menu's row flags are set by generic window show/hide code (0xfd53398 / 0xfd55172) - the ownership
      check is further up (`scratch/menu_row_writer.py`).
      STARTED 2026-11-29 (your go-ahead: "Yes, start it"). Stage 1 milestones:
        a. restart the current mission from the plugin (the load step) - IN PROGRESS
        b. find 47's inventory (save: owned items + ammo; load: give them)
           2026-11-30: the laptop keeps the between-missions inventory in the config value "strHitmanInventory"
           ("item
count" lines; written by HitmanDlc 0xfd06470, read by 0xfd33370 = count of item X, used by the
           laptop shop / equipment pages 0xfd30a70 / 0xfd31840 together with the item table 0x0feb63b0). It is NOT
           set in a DefaultScene boot (`scratch/inv_string.py`) and it is the laptop's view, not the live one. Idea
           for LOAD: the F9 restart already goes through the briefing laptop - pre-set strHitmanInventory (and the
           laptop's selection) from the save so the game equips 47 itself at mission start. SAVE still needs the
           live list: c47menu's quick keys already read the shown rows of the item menu (items.rs qi_rows) = owned
           items; ammo per item is next.
           Ammo hunt 2026-11-30 (`scratch/ammo_probe.py`, `scratch/ammo_scan.py`): firing 2 pistol shots (C1_2,
           giveall, no god mode) changes NO dword/word/float by 1 per shot in the first 0x300 bytes of any of the
           5284 table objects nor anywhere in 47's object (0x3400 bytes); hero+0x4c is a generic 'Item' wrapper.
           Next: follow the item-menu rows (InventoryList children) to their item objects and check whether shots
           consume ammo at all in a DefaultScene boot (HUD ammo text before/after).
           SOLVED (ammo) 2026-11-30: shots do consume ammo (HUD Clip 7 -> 4; "Total" = clip + reserve, 7 + 999).
           The reserve per item is an engine API (found via the "lAmmoLeft" message, decompile ~0xfda...): 47's
           vfunc 0x7d8(item) = reserve ammo for that item, vfunc 0x7dc(item, n) = set it (`scratch/ammo_api.py`:
           999 -> set 50 -> HUD Total 55 with Clip 5). With the owned items from the item menu rows (items.rs
           qi_rows), a save can store item + reserve, and a load can set them back (clips reload full).
           But (2026-11-30): vfunc 0x7d8 wants the item's 'Item' wrapper (class 0fec78fc - like hero+0x4c, the one
           in hand); the weapon template objects (class 0fec827c, e.g. "SubUzi") crash it; no object has 47 as holder
           (+0x48) except the one in hand; the item menu's row buttons hold no pointer to a wrapper. Still needed:
           the inventory container that owns the wrappers (watch who reads the rows when the menu opens).
           Lead: CUI Inventory.cpp's constructor HitmanDlc 0xfcf3560 (this+8 = owner, this+0x14 = a growable list
           from 0xfe7e040(0x20,0); registers MSG_PICKUPITEM / InventoryOwnerDied). The only heap object with 47 at
           +8 and a list at +0x14 (vtable 0feb2f38, `scratch/inv_component.py`) holds just 2 refs (0x40553/4) after
           giveall - probably not it; next: break on 0xfcf3560 at level start to catch 47's real inventory.
           `scratch/inv_trace.py`: none of Inventory.cpp's 6 functions runs during console `giveall` - that file is
           the item MENU's side, not where ownership is stored. Next idea: watch writes while picking up ONE item from
           the floor (the pickup action path, "Pickup" / BasePickupTarget) instead of giveall.
           `scratch/inv_drop_diff.py` (hold the pistol, note the in-hand wrapper + its object ref, drop it, diff all
           private memory): 8 places lost it; the most list-like is a run [count=4, ref 0x81350, 0x81354, 0x81358,
           ref of the pistol] (heap, e.g. 0x129240cc) - consecutive refs = item objects created together; check it
           grows when an item is picked up and whether its other refs are 47's other items.
           Checked (`scratch/inv_list_check.py`): that run's refs are all 'Item' wrappers (class 0fec78fc), only the
           held one reports ammo; and there are 6 wrappers before AND after giveall - wrappers are made on demand (in
           hand / lying in the world), so they are not the ownership store. The owned set is still unidentified;
           the item MENU rows are the only reliable owned list found so far.
           SOLVED 2026-11-30 (shipped: checkpoint.rs ck_items / ck_ammo, test_checkpoint): ask 47 like Doors.cpp does -
           MSG_GETINVENTORYLIST(&list) via hero vfunc 0x268 -> his 'Item' wrappers (scratch/inv_getlist.py); add with
           MSG_ADDITEMTOINVENTORY(template ref) from the "Items_Group" templates (what the level start does with the
           laptop loadout), remove with MSG_REMOVEITEMFROMINVENTORY(wrapper ref) (scratch/inv_add.py). A wrapper's
           template = the Items_Group child that has a child named like the wrapper's model (+0x70).
           Signatures checked by `ret n` (scratch/ret_sizes.py): message manager 0xf8(name, file, line) ret 0xc; hero
           0x268(id, param, param2) ret 0xc - the earlier ChangedClothes call passed 5 and 1 args (stack off by 4;
           fixed). Pistols share one reserve pool (setting the Hardballer's also sets the Beretta's).
           Clip (rounds in the magazine) NOT found 2026-11-30: a scan of all private RW memory over 3 pistol shots
           (`scratch/clip_scan.py`, int32/int16/float dropping 1 per shot) gave one HitmanDlc global (0x0ff05e9c) that
           is NOT it (drifts without shots, ignores writes; `scratch/clip_global.py`). Checkpoint loads give a full
           clip - left as is.
        c. F5 = save to <level>.ckpt next to the profile: 47 position/facing/health/armour/suit, inventory, dead
           NPCs (name + body position), scene ints/floats
        d. F9 = restart the mission, then replay the file on the game thread (place 47, kill + place bodies, items,
           scene values); headless test: save, change things, load, compare
           v1 SHIPPED 2026-11-30 (c47menu checkpoint.rs, F5 / F8, `tests/test_checkpoint.py`: real route, 47 4 cm from
           the saved spot with health 90, both killed NPCs dead again with bodies 0 cm off; NPCs keyed by their unique
           group name = the parent of their track-link object). Saved to <game>\c47_checkpoint.bin with a level
           fingerprint (FNV over the character group names) - survives quitting. Disguise too: 47 vfunc 0x508() = the
           outfit ("Hero" = own suit, else e.g. "RedDragonMember"); restored like the level start does with
           strHitmanDress (0xfd06840): vfunc 0x504(outfit, "AllLevels/HitmanDress.zip\HitmanDress") + the
           "Hitman_ChangedClothes" message (scene vfunc 0xf8 -> 47 vfunc 0x268).
           PROTOTYPE WORKS 2026-11-30 (`scratch/save_proto.py`, Python + headless, C1_2): game 1 moves 47 3.3 m,
           kills 2 NPCs (Die native), health 90 -> save {47 pos + matrix, health/armour, dead NPCs + body pos/matrix};
           game 2 = fresh boot -> load (47 vfunc 0x5a0 + health; per dead NPC Die + vfunc 0x5a0) -> 47 within 4 cm,
           health 90, both NPCs dead with bodies 0 cm from the saved spots. To do for the plugin: identify NPCs by
           their unique group name (the prototype uses mesh name + order), items + reserve ammo (vfunc 0x7d8/0x7dc,
           giving items: via the briefing laptop's strHitmanInventory on the F9 route), scene ints/floats, the file
           format, F5/F9 keys and the game-thread replay after the restart.
      Findings so far: the game's own restart lives in the mission-status code: HitmanDlc 0xfd04f40 reads the scene
      value lHitmanMissionStatus and, when it is 2, the profile value "lNumberRestarts" into [obj+0x3d0/+0x3d4];
      0xfd30a70 (laptop side) writes lNumberRestarts - i.e. the after-death laptop offers the restart. The death
      sequence is a scene message "DeathSequence" ([sysi+0x37b1]->vfunc 0x14). Spikes (`scratch/death_flow.py`:
      menu -> C1_2 laptop -> start, then kill 47): the Die native called on 47 ends the process (it is meant for
      NPCs); writing health 0 does nothing (death is only checked when damage is applied). In a DefaultScene boot Esc
      opens no menu (`scratch/esc_menu_buttons.py`). Next: let damage kill 47 (health 1 + a guard's shot or a
      fall) on the real route and record the after-death laptop's buttons; the plugin can then press "restart"
      the same way MenuKeys clicks buttons. Alternatively re-run the level list's Push Scene for the current level.
      Scene switch found: StatePreScene (HitmanDlc 0xfd3b600, "Prescene push %s") starts a level with
      [sysi+0x59]->vfunc 0x88(name, 0, 0) after calling vfunc 0x90. Called from the start of a frame on the game thread
      mid-mission (`scratch/restart_probe.py pop|push`, real route into C1_2), both "0x90 + 0x88" and "0x88 alone"
      end the process within 3 s - the switch has to happen where the engine expects it (inside a state's update,
      like the prescene, or the after-death laptop's own restart). Next: the after-death route above.
- [x] **menu_smoke C1_1 was a false OK** (found 2026-11-29): C1_1's first laptop runs its arrival cutscene
      underneath; the power-button click did not close it, yet the check passed (a Pop Scene came from the
      cutscene and 47 exists under the laptop). FIXED: Esc first when a cutscene sits on the laptop (C1_1), Esc to
      skip a mission intro cutscene (C4_1, 47 is placed after it), and OK now needs 47 at a real position (not
      0,0,0) and game time moving. All 12 levels pass the real route (`re/menu_smoke.py`, ~60 s).
- [x] **Fast test setup**: boot straight into any level or laptop scene in ~20 s; smoke test for all levels.
- [x] **All 13 levels load and run** with the current build (incl. C2_2 and C5_1 with HiRes weapons,
      noted before as crashing). Screenshots: `tools/test-results/all_levels_sheet.png`.
      (C2_2's old crash was "near the ship", which a load test can't reach; still worth a playthrough.)
- [x] **Silverballer HUD icons** in C0_1, C1_1, C1_2, C1_3: loud one on the Hardballer slot, silenced one
      on the Beretta SD slot. Rendered in Blender from `Laptop Silverballer.glb`, insignia kept.
- [x] **Name mismatch**: "Unsilenced Silverballer" (shop) vs "Loud Silverballer" (in game) -> now
      "Loud Silverballer" everywhere (`Setup/locale.zip`).
- [x] **Main menu labels clipped** at the top ("Creaits" / "Siart game"): caused by the white area of the
      3D logo swirl, which the widescreen fix makes bigger. Swirl camera pulled back (z -314.9 -> -360) in
      `Intro.zip`; labels now fully visible, swirl slightly smaller.
- [x] **C4_1 briefing typo**: "planes crashed few days ago" -> "crashed a few days ago" (locale).
- [x] **Keyboard menus**: already mostly there. Enter = default button / next page, Esc = skip/back.
      Enter from the main menu goes Start game -> profile -> level list -> laptop pages -> mission.
- [x] Launch shortcut in the game folder pointed to a deleted GOG install; now points to the J: copy.

- [x] **Scene editor library** (`tools/c47spk.py`): reads and rewrites any object property in a level
      (byte-identical round trip on all 13 levels). `tools/c47_set.py` edits properties from the command line.
- [x] **Silenced Silverballer stats** = Silverballer (7 rounds, damage x1.5, precision 0.6, near range 10)
      in C1_2 and C1_3 (the levels where it's a Silverballer). Verified: HUD shows Clip 7.
- [x] **C1_4 flyer default crosshair**: every non-weapon item (flyer, envelopes, keys, cases...) still pointed
      at the stock big crosshair. Moved them to the small-crosshair picture in all levels except C4_3
      (C4_3 doesn't have the small crosshair). Backups `<level>.zip.before-crosshair-fix`. All levels load.
      Verified in game: Flyer equipped in C1_4 shows the small dot crosshair.
- [x] Weapon stats reference for balancing: `tasks/weapon_stats.md`.

- [x] **Reproducible build from the fresh GOG install** (`tools/build_mod.py`): fresh files + your hand-made
      files + scripted patches -> `build/release` (mod files only) and `build/Hitman Codename 47 TEST`.
      Verified: the build reproduces everything done earlier today exactly; all 13 levels boot.
- [x] **One-hit kills**: R93 DamageMul 1 -> 2 (24/20 damage vs 20 HP), knives DamageMul 1 -> 7 (21 damage).
      In the build; needs your playtest for feel (headshots/armor may change things).
- [x] Folder reorganised (see `C47/README.md`); old installs, other mods and the old Remastered folder are
      in `C47/archive/` for review.

- [x] **Silverballer in every level**: `tools/c47_transplant.py` copies your Silverballer meshes (loud + silenced,
      with slides) and their 13 textures from your C1_3 into C1_4 – C5_2 during the build; icons and stats
      follow. All 13 levels boot; HUD verified in C1_4 and C4_3. Not yet eyeballed in 47's hand in those
      levels (the camera only shows his back): worth a look when you play.
      Lesson learned: a level's `IXTP` record holds the last texture id; adding textures without raising
      it crashes the game on load.

- [x] **Silverballer checked in hand (C1_4)**: fires (Clip 7 -> 6), seen from above in 47's hand, and dropped on
      the ground it shows the long slide, engraving and leather grip ("Pick up Loud Silverballer").
- [x] **Fence shortcut on the HiRes C4_3** (`tools/c47_fence.py`, build switch `fence_shortcut`): adds your
      "Broken Fence Shortcut" mesh as a new object and empties the old fence panel. Geometry check
      (`tools/test-results/fence_cmp.png`) shows the hole exactly where the panel was; C4_3 boots.
      Verified in game: 47 walks through the gap (west end of the panel, next to the post, about 30 m
      straight ahead of the start, slightly left); without the switch he's blocked at the same spot
      (`tools/test-results/fence_walkthrough_mod.png` vs `_control.png`). Note the gap is narrow (~0.5-1 m):
      in the middle of the panel the fence still blocks. Could be widened later if you want it obvious.
      Lesson learned: adding an object needs the main-tree object count (TORP) raised, or the game crashes.
- [x] **Every scripted feature has an on/off switch** in `mod/features.ini` (13 switches). Tested all-off
      (ships only vanilla) and partial sets.
- [x] **Nexus package without nested zips**: `python tools/package_nexus.py` -> `build/nexus/` (228 MB upload).
      Contains an installer exe + `features.ini` + level data stored as loose files. The exe backs up the
      user's originals, builds the mod from them with their switches, and can `--uninstall`. Verified on a
      fresh GOG copy: result identical to the reference build.

- [x] Console + debug commands documented in `tools/CONSOLE.md` (god, giveall, ip_debug, teleport, free cam...)
      and driven by the test tools (`drive.py type "god 1" --enter`).

- [x] **C1_4: Tzun gets a Desert Eagle** (switch `tzun_deagle`): his `Weapon` pointed at the Hardballer, which is
      now the Silverballer. Verified in the file; C1_4 boots. Not seen in his hand yet (he's placed by script).

- [x] **Tzun's cut warning lines restored** (switch `tzun_warnings`): in his HQ room in your suit he warns
      ("This is a restricted area - leave immediately!", "You leave now, or you will not live to regret it!")
      with a red HUD warning each time, then attacks ("Tzun is attacking!"). Disguised: "Tzun is watching you
      closely" info, then warnings if you stay within ~4 m for 7 s. At dinner: warns if you get within 3 m of
      Lee Hong (unless dressed as a waiter). Verified in game: warning line + HUD + attack.
      Re-verified 2026-11-29 with in-world speech: line 1 + "leave this area", 8 s later line 2 + "final
      warning", 8 s later "Tzun is attacking!" - no camera cut, 47 can walk away during the lines.
      Disguise verified 2026-11-29: Tzun passes 47 on patrol, "Tzun is watching you closely" after 2 s close,
      line 1 at 7 s; line 2 on a later lap. Dinner verified: seated Tzun warns a non-waiter within 3 m of Lee Hong
      (line 1, line 2 8 s later, then he draws and fires). Test copies: `tools/test_tzun_copy.py --suit NAME`,
      `tools/test_dinner_copy.py --suit NAME` (suit is overridden in the test copy's Tzun script only).
      Real disguise verified 2026-11-29 (`tools/test_disguise_copy.py`): took a dead Red Dragon guard's clothes at
      the top of the HQ stairs, walked down into Tzun's patrol: "watching you closely", line 1 + "leave this area",
      later "watching" again, line 2 + "final warning", then "Tzun is attacking!". Note: a body left on the stair
      landing is seen from Tzun's floor and found ("Guards are now looking for a suspicious Red Dragon member",
      original game behaviour), so hide bodies upstairs.
      Warnings are 8 s apart.
      **How**: the game recompiles any script missing from the level's compiled-script block (PSCR) from the
      .sdl in the zip. Script modding is now possible for every level (see `tools/re/SCRIPTS_RESEARCH.md`).
- [x] **C1_4 trespassing, Hitman-WoA style** (switch `guard_escort`, `tools/rr_trespass.py`): in a restricted
      zone (the level's 20 NoGo boxes) in your suit or the wrong disguise, one guard holsters, walks up, plays the
      unused "You are not allowed in here." / "Restricted area - leave immediately." lines with a HUD warning and
      follows you until you leave ("You left the restricted area."). Second time: "Leave immediately!" + final
      warning. Ignoring the final warning for 20 s, or coming back after it: "guards are hostile" and they attack.
      Weapons, bodies, changing clothes and Lee Hong's HQ / tower guards are unchanged (instant hostility).
      Verified in game: warning, escort, left-area, final warning, hostility. Warnings never reset during a
      mission (could decay later if it feels too strict). Patches AlarmGuard + 3 subclasses, recompiled at load.
- [x] **Fixed: "warned, then shot" outside restricted zones** (2026-11-29, user report: walked into the C1_4
      restaurant, got warned to leave, then shot). Cause: GSC evaluates every operand of `&&` (no short-circuit), so
      `... && HitmanNotAllowedHere && RRTrespassHostile()` ran the escort logic whenever any AlarmGuard (incl. the
      restaurant's balcony door guard) validated 47, restricted or not: warning -> "you left" -> final -> attack in
      ~12 s. Now a nested if (`rr_trespass.py`); same fix for Tzun's `ZunShouldWarn()` (suspicion timer side
      effects). Also kinder strikes: stepping back in within 10 s of leaving is the same strike, 2 minutes outside
      every zone forgives the warnings. Rule for all R&R scripts: never put a call with side effects in an `&&`.
      Test: `tests/test_no_false_trespass.py`; restaurant before dinner verified quiet (`scratch/try_restaurant.py`).
- [x] **Fixed: mismatched script sources in hand-made C1_1-C1_3** (2026-11-29): those zips carry another mod's
      .sdl sources (renamed events like `SetMsn` / `CancelMission`, GuardDog.sdl, InitMod.sdl, ModMonitoring.sdl,
      AddKevlarVest.sdl...) but their precompiled code (PSCR) is the original game's (`C1_3_Person_SetMissionNr`).
      They never ran - until the script features started recompiling guard scripts from the zip sources, which mixed
      renamed and original events (C1_3 mission logic at risk). The build now writes the fresh GOG sources back
      into those levels (`fresh_sources`, not counted as a change) before patching. If you meant to use that other
      script set, it needs its own switch and a full recompile of the level - tell me where it came from.
- [x] **Cut guard small talk restored** (switch `guard_small_talk`, needs `script_size_limit`; `tools/rr_small_talk.py`):
      the game ships voiced guard barks no script plays (Sounds/Speech has the Chinese, European and South American
      sets). A relaxed guard who sees 47 within 2.5 m stops, looks at him and says one in-world: Provocation
      ("Nice haircut Kojak!", "Nice suit stud... is it bulletproof?") when 47 is in his own suit, Repel / GoAway
      ("Find another place to hang around!", "Move it buddy!") when he is closer than 1.4 m. Voice set by level
      (C1 Chinese, C4 South American, C2/C3/C5 European); real guard outfits only (no tribesmen, animals, named
      characters). Each guard 45-90 s apart, 15 s between any two remarks, never over other in-world lines, during
      trespass warnings / escorts, alerts, combat, or while 47 changes clothes or drags a body.
      Triggers: 47's footsteps near the guard (Guard.sdl Msg_Sound), idle loops, patrol animations and waypoint
      walks inside Guard/Patrol states. All 12 mission levels: every script compiles at load
      (`tools/re/compile_check.py`). Verified in game (C1_2 door guard): Provocation as 47 walks up; Repel with a
      test-only 9 m threshold. Note: restricted spots and door warnings take priority (correct).
- [x] **Warnings take turns** (part of `guard_escort` / `free_speech_guards`): at dinner a restaurant guard could
      run its own "restaurant closed" warning while the escort system warned 47 too (two HUD boxes, mixed lines,
      a bogus "You left the restricted area"). Now the escort stands down while a restaurant warning is pending
      (`WarningPending`) or the restaurant is closed for dinner (`RR_RestaurantClosed`, set by the restaurant
      guards' GoToDinner), restaurant guards wait while an escort is under way (`RR_Escorter`), and every in-world
      line waits for the previous one (`RR_SpeechUntil`; Tzun, guards, escort). Verified at dinner: Tzun's two
      lines, then the restaurant guard's "This place is closed today." / 47's reply, no escort box, then Tzun attacks.
      Note: `Com.SetSceneFloat` only takes a variable, not an expression ("Signature mismatch for NIF call").
- [x] **Guard warnings without the dialog cutscene** (switch `free_speech_guards`, `tools/rr_free_speech.py`): the
      original "leave" warnings ran through being.sdl's DialogRun (Dialog.Enter = camera cut, player frozen). 15 guard
      scripts in C1_1, C1_2, C1_4, C2_1, C3_1, C4_1, C4_3 (+ Tzun) now play the same lines with ShowText only: the
      camera stays, 47 keeps control, subtitle clears, then the script carries on as before. 47's reply lines are
      skipped. Verified in game (C1_4 lobby door guard: line plays while 47 walks away). All 7 levels: every script
      compiles at load. Not covered: C1_4 RestaurantGuard (see below); story dialogs keep their cutscenes.
- [x] **Script size limit raised** (switch `script_size_limit`, engine patch): gsc.dll gives every script a fixed
      30000-byte code segment (`mov edi, 0x7530` at file offset 0x14771, the only use of that constant in the
      game). Bytecode jumps/calls use 32-bit operands, so the build patches it to 131072 in the player's own gsc.dll
      (installer backs it up, `--uninstall` restores it; no DLL is shipped). With it: full in-world speech
      (incl. 47's replies, DialogRun's sound filtering) and C1_4's restaurant guards recompiled with escort + speech.
      Verified: all 7 levels compile every script; restaurant guard (41.7 KB) runs its warning in game at dinner
      ("Too bad - I just wanted something to takeout." from 47, in-world). Switch off = cut-down versions below.
- [x] **Script size limit found**: the compiler aborts with "cannot allocate segment space" once a compiled script
      passes ~39.6 KB (one failing script = that NPC has no AI). C1_4_RestaurantGuard is at the limit already, so it
      keeps its original precompiled code (`build_mod.TOO_BIG`; no escort, cutscene warning). The build now also
      recompiles every script that includes a changed one (e.g. door guards get the escort logic).
- [x] Testing tip found: `Hitman.ini` `ConsoleCmd god 1` runs console commands at startup (`c47test.py --cmd "god 1"`).

- [x] **Headless game for testing** (2026-11-29, `tools/re/headless.py`, details `tools/re/HEADLESS.md`): the real game
      off-screen, no focus stealing, no mouse grabbing, no sound, several instances at once (mutex bypass), up to 16x
      game speed (engine dt scale), console commands, posted keyboard/mouse input, script-print capture with game
      timestamps, PrintWindow screenshots. All in memory, no game files changed. Results: level up in ~5 s; all 13
      levels compile-checked in 16 s; all 13 smoke-tested for 60 s game time in 27 s; Tzun warning test passes in
      2 s at 16x (`tools/tests/test_tzun_warnings.py`). Also found: fixed-timestep/demo mode flag, RecordFile/PlayFile.
- [x] **Hand-made split, first pass** (2026-11-29): mission levels now build from FRESH + switches `hires_weapons`,
      `hires_suit`, `restored_crosswalks`, `no_invisible_walls`, `level_edits` (`tools/c47_handmade_split.py`,
      groups cached in `tools/handmade_groups.json`). Most former "level edits" were c47edit float artefacts
      (-0.0 vs 0.0) and are gone; real ones left: C1_3 pedestrian pose. C3_1 Terrorist_Guard_03 mesh (skinned
      character) can't be grafted (crashed the level) - skipped. All 13 levels boot and compile (headless).
      Installer packaging done: groups cache + split modules bundled, Repeat.PAL/DXT taken from the player's game
      folder; fresh-copy install equals build/release (24 files).

## Open
### From your Levels list: data found, needs your choice
- [ ] C1_4 "Change Tzun voice preset": it's his `SoundSet` property (1290). Tell me which character's voice.
- [ ] C1_4 render distance: gameplay camera far clip is 40 m (`NewFollowCamera` Far 4000); your widescreen fix
      also has `Draw_Distance = 6.0` in scripts/h47.ini. Raising either may fix seeing Lee Hong from the garden.
      Measured headless 2026-11-29 (`tools/scratch/try_render_distance.py X Z Y`, test install WITHOUT the widescreen
      fix): 47 turned towards Lee Hong's floor (110, 715, 12402) from two garden corners (80 m and 54 m away) - the
      view is identical with the gameplay cameras' Far at 4000 and at 10000 (the stilt house ~54 m away is fully drawn
      at 4000), so that camera value is NOT what hides him. From the far corner (-4260, -709, 5909) the garden wall
      blocks the view anyway. Likely limiter on your setup: the widescreen fix's Draw_Distance (try 12.0 in
      scripts/h47.ini - it's your third-party file, not part of the mod). To go further I need the exact spot (a
      screenshot or "stand here" description), or OK to test with the widescreen fix in the test install.
      Also tested WITH your widescreen fix loaded headless (h1w.asi from mod/setup as a plugin, private copy): from
      the corner (-4057, -358, 9109), 54 m away, the HQ on stilts and two people on its balcony are visible at both
      Draw_Distance 6 and 24 (24 only pushes the water's fade further out; the fix also widens the view)
      - `test-results/drawdistance_compare.png`, `balcony_zoom.png`. So from that corner it already works; I need
      your exact spot to reproduce the problem.
### From your CONTRACTS list ("Codename 47 Unofficial Remaster" + bugs), checked 2026-11-29
- [x] All guns HiRes -> `hires_weapons`. Fixed crosswalks in Hong Kong -> `restored_crosswalks`. Removes NoWalks ->
      `no_invisible_walls`. Blowguns pickupable -> restored blowgun (level edits).
- [ ] Turning jitter -> `steady_turn` (position sway fixed; head rocking reduced by SteadyHead - waiting for your
      confirmation). "Staying crouched and turning impossible -
      47 stands up when the mouse is moved": NOT reproduced (`scratch/sneak_turn.py`): holding sneak while turning
      with the mouse keeps sneak speed (69-75 cm/s; straight 97, walking 185) and the sneak-in-place pose looks the
      same before and after mouse turns, with and without the plugins. Which key/level shows it?
      Head sway while turning on the spot: renaming the set-up patterns 'Turn*L*' / 'Turn*R*' (0xfef04c8 / 0xfef04c0)
      to the standing pose at load changes nothing (`scratch/turn_anim_swap.py`: identical frames and drift) - that
      slot isn't what plays for key/mouse turning; the sway is in another animation path. Pablo's camp = C4_3.
- [ ] Restored Death Sounds - which sounds (cut death screams? a level?)
- [ ] Fixed holes in Find Uwa - which level / where (C4_x)? Not in the hand-made diff notes.
- [ ] Fix guards yelling at you in Pablo's drug den - which level (C4_3?) and when (in a disguise?).
- [ ] Make Bomb Illegal item / bomb remote crash - see "Balance" below.
### From your Levels.xlsx (checked 2026-11-29; items not listed above)
- [x] "Phantom Pain like cigar to fast forward time" -> hold T (switch `fast_forward`, c47menu FastForward: the
      engine's time-step scale ZSysInterface +0x398d = 4.0 while held; back to 1.0 on release, focus loss, a menu,
      the laptop or the console; test `tests/test_fast_forward.py`: 4.0x held, 1x released, no effect in the console).
- [x] "Make a first shot increased accuracy script" -> switch `first_shot_accuracy` (c47menu FirstShotAccurate, test
      `tests/test_first_shot.py`): the shot code holds the weapon's spread in st0 at HitmanDlc 0xfdb07fc with ebx = the
      held Item and [Item+0x48] = its holder; a hook zeroes the spread when the holder is 47 and his previous shot is
      >= 0.8 s of game time ago. Measured (silenced Silverballer, first person, shots 1.5 s apart): shots 2-5 within
      0.02-0.06 deg of each other (the view's own drift) vs 0.27-0.6 deg with spread. NPC shots untouched.
- [x] "Let agent smith run farther before disappearing" (C1_4) -> switch `smith_escape` (`tools/rr_smith_escape.py`,
      test `tests/test_smith_escape.py`): his Leaving state waited for OBS_PATHREQUEST (= path requested) and then
      teleported/hid him at once; the run to the first exit point was commented out. Now he runs to PosPreExitCia1
      then PosPreExitCia2 (top of the basement stairs), each until within 1.2 m (horizontal, GetPosition vs
      GetObjectPos - GetDistanceToObject only works for characters) or 10 s, then vanishes. Measured: 4.6 m / 1.5 s of
      running vs 3.9 m / 0.75 s stock - the level's exit points are close to the cell; farther needs new points.
      2026-11-29 evening: no new points needed - RunToAbsolute to the top of the far basement stairwell, 19.6 m (see
      the playtest list above).
- [x] "New binds? number key to equip weapon" -> quick item keys 3/4/6 + mouse wheel (switch `quick_items`).
- [x] "Flyer still has default crosshairs" -> item crosshair (small crosshair for held items).
- [x] "typo his planes crash (a) few days ago" -> C4_1 briefing typo fixed. "give Tzun a deagle" -> done.
- [?] "Make toilet key droppable" (C1_3): checked 2026-11-29 (`scratch/toilet_key_drop.py`) - in the current build the
      key DOES drop (G removes it from 47's hand and from the item menu, like a pistol). Did you mean something else
      (it should land on the floor / be picked up again)?
- [ ] "Fix muted derringer audio" (C1_4): the Derringer's weapon properties match C3_1's (DropSound, ammo, ...) and it
      has the same children; the firing sound isn't on those objects (item templates / sound packs) - needs a listen
      test in the real game, which headless can't do.
- [x] "Skippable Agent Smith breakout / Lei Ling cutscenes" (C1_4): Agent Smith's DONE 2026-11-29 evening - the engine
      has an Esc skip (action DropCutSequence) that the list's MustFinish flag blocks; see the playtest list above.
      Lei Ling's DONE 2026-11-30 (switch `skip_lei_cutscenes`, `rr_skip_cutscene.py`, `tests/test_skip_lei_cutscenes.py`):
      MustFinish 1 -> 0 on her ladder list (FreeConcubine.zip/Cuts, state CutSeq_Ladder) and goodbye list
      (C1_4_ConcubineExit.zip, PlayCutSeq_GoodBye); she starts them with a plain sendcommand (no requester) and the
      skip works all the same. Goodbye: a skip leaves 47 15 cm from where a full viewing does, Lei runs off as usual.
      Ladder: the sequence carries both from the brothel roof down the backyard fire stairs, so a skip 3 s in left 47
      ON THE ROOF (3170, 1249, 4246) and Lei with no path to her safe spot. Now her script checks how long the
      sequence ran (< 13.5 s of ~14.9 = skipped) and puts them on the sequence's own ground marks - 47 with
      TrackLinkObj.MoveHitman(Pos_hitman06) (as C1_3's police chief after his throw-out), Lei with
      SetAbsolutePosition(Pos_Concubine04); measured: 47 1.6 m from the full-viewing spot, Lei runs on to the backyard.
      The refs are two new script parameters on her character (ZGEOMREF appended to her script DBL: declaration
      string + value entry before the end marker - first time we add a script parameter). A full viewing is unchanged.
      Found on the way: NIF call arguments must be variables (`SendCommand_i(..., GeomObj.Ref())` = no AI).
      Older notes: these are in-level CutSequence objects started by
      scripts (`SendCommand_i(rCutSequence, "CutSequence_Start")`, wait for CutSequence_End); there is no skip property,
      but the engine knows a "CutSequence_LastFrame" message - next: try sending it from the script to jump to the end,
      then a way for Esc to trigger that.
      Static look 2026-11-29: CutSequence.cpp registers "CutSequence_Begin" / "CutSequence_LastFrame" (0xfe11280..)
      side by side as its own message ids - LastFrame looks like a notification it SENDS, not a skip command. A skip
      would have to move the sequence's frame counter; needs one of those scenes reachable headless first. Parked.
- [ ] "Remove invisible walls around guard tower" (C1_4): the two C1_4_TowerGuard guards stand 4 m up at about
      (-3122, 410, 9253) and (-3921, 410, 9152) (garden towers); no NoWalk objects there - nearest blockers are
      `pathfinder_pos` ZBoxPrimitives (C1-4_GardenBalcony) 0.6-2 m from them. Removing those needs a test with a
      real shot (ragdoll impulse) off the tower.
- [ ] "Make the sea wider than a puddle" (C1_4): the sea is one plane, `OceanWater` (C1-4_TriadLeaderHQOutside, at
      -1600, -687, 12800). Object matrices are stored as two compressed unit vectors + a position (no scale), so it
      can't be stretched with a transform - it needs its mesh vertices edited (or a bigger plane added).
      Tried 2026-11-29 (`scratch/sea_wider.py`: vertices scaled 4x in a test copy, screenshots from the pier): the plane
      is already ~160 x 130 m (543 vertices, x -7300..8639, z -4772..8450) and the stock view shows water out to the
      haze; scaling only stretches the wave texture (looks worse). The "puddle" look is more likely the camera's 40 m
      far clip / fog - where do you see the edge (from the garden, the pier, the HQ)? Not shipped.
- [?] "Send message that holding control can be used for dual wielding" (C0_1): holding Ctrl with a Silverballer
      drawn changes nothing visible headless (`scratch/ctrl_dual.py`), and 47's animation set has no two-gun slot
      (see Dual-wield) - was this a planned feature, or does it work in your game?
- [?] "Add more F1 camera angles": V now cycles over the shoulder / first person / classic (switch `first_person`) -
      does that cover it, or did you mean the F1 key itself / other angles?
- [?] "Bulletproof vest in middle of road??" (C1_2): the KevlarVest item template sits at world (0,0,0) - on the
      street in front of the restaurant - but nothing is drawn there in the current build (`scratch/vest_check.py`,
      47 placed 3 m from it, four directions). Where did you see it (maybe the old hand-made level)?
- [ ] "Lower rooftop railings for better sniping" (C1_1): possible now - a mesh's vertices can be scaled in place
      (REVP chunk, header p[6]/p[10]; tried on the C1_4 sea). C1_1 has many parapet pieces (Build01_Top*Reg /
      Top*Crnr / Reg*Top / Crnr*Top at y 1338-2600); which rooftop do you snipe from (or a screenshot)?
- [ ] Tribe chief's crown / earrings (C4_1): he is one skinned mesh (Characters/Tribe_Chief/Ground, 1920 vertices,
      + 6 cloth parts), so the crown and earrings are faces of that mesh: one-sided crown = needs back faces added,
      square earrings = the texture's transparency not used. Mesh/texture surgery - best in your c47edit/Blender
      pipeline; `scratch/chief_look.py` teleports 47 next to him for screenshots.
      2026-11-30: his mesh uses ONE texture atlas (id 13, 628 faces), so crown / earring faces must be picked by
      geometry (`scratch/chief_flags.py MASK TOP_CM`: ORs face flags on the faces in the top TOP_CM of the mesh in a
      private copy and photographs him in first person from 4 sides; the front shot works, the facing for the other
      sides still needs fixing). c47edit's face flags (editors/c47edit-master gameobj.h FTXFlag): 0x200 opac =
      alpha-tested (-> earrings, if the atlas has alpha there), 0x800 'mirror' = candidate for double-sided (crown).
- [ ] Not started yet: lower C1_1 rooftop railings; Diana explaining rules (C1_1);
      C1_2 kitchen side entrance / crane sniping; C1_3 toilet key droppable, disappearing
      knife, shutter shadows; C1_4 derringer audio, safe location, leave in the car, wider sea, guard tower walls; suit-only routes; C4_1 suit
      illegal / tribesmen vs officers / suit map marker / idol / chief textures / tree aliasing; C4_2 jaguar;
      economy rework; Oyabun knife grip; more disguises; cut pre-mission briefing;
      C0_1 agility intro, crates, "holding Ctrl for dual wielding" message.
### Customisation
- [x] (done 2026-11-29: switches hires_weapons / hires_suit / restored_crosswalks / no_invisible_walls / level_edits,
      see "Hand-made split" above; history below)
      Split the hand-made c47edit work (HiRes weapons, crosswalks, invisible walls, C1_3 tweaks, blowgun,
      SPAS-12 names...) into separate switchable features. Today it's one switch (`handmade_levels`, plus
      `skip_levels` per level) because it's baked into the level files. Same method as the fence: diff each
      level against fresh, turn each change into a scripted patch.
      Progress 2026-11-29: `tools/handmade_diff.py` -> `tasks/handmade_diff.md` (object level: added/removed/moved
      objects, changed meshes split into HiRes items vs level geometry, changed properties; REFs compared by path).
      Groups found: HiRes item/weapon meshes in every level (12-27 per level); C1_1 29 removed objects (invisible
      walls?) + 1 moved; level-geometry meshes in C0_1 (12), C1_2 (9), C1_3 (36 + 4 moved), C1_4 (5 brothel walls),
      C2_2 (1), C3_1 (61), C4_1 (73), C4_2 (31), C4_3 (16), C5_1 (3), C5_2 (12); small crosshair props; C1_1-C1_3
      script edits. Blocker for building from fresh: fresh levels carry only a small PackRepeat.* (textures come
      from the global Repeat.* packs) while c47edit writes full Pack.* files, so c47_transplant needs to learn to
      write into a PackRepeat level (or convert it) before item meshes can be grafted onto fresh levels.
      Format note: PackRepeat.PAL/.DXT is a small chunk (~19 KB) indexing textures inside the global 57 MB
      Repeat.PAL/.DXT at the game root; c47edit expands it into full per-level Pack.PAL/.DXT on save. Next step:
      a converter that expands a fresh level the same way, then graft each change group as its own switch.
      Converter done (2026-11-29): `tools/c47_unrepeat.py IN.zip OUT.zip` expands PackRepeat.PAL/.DXT into full
      Pack.PAL/.DXT (texture data = level texid + Repeat.<KIND>[off+4 : off+len], headers in texid order, table
      sorted by offset; rebuilt size equals the size the index declares). Fresh C1_4: 811 of 812 textures identical
      to the hand-made level's copies (+46 HiRes extras there). Converted fresh C1_4 boots with correct textures
      (WAV/ANM stay PackRepeat; the engine accepts the mix). Next: build levels from fresh + unrepeat, then one
      switch per group: HiRes items (c47_transplant from the hand-made level), C1_1 invisible walls, level geometry,
      C1_1-C1_3 scripts, crosshair (already separate).
- [x] **Installer window** (2026-11-29): double-clicking the exe opens a checkbox window (`tools/installer/c47rr_gui.py`):
      game folder (auto-detected, Browse...), every switch from features.ini with its description, skip_levels,
      Save and install / Uninstall / Save switches only, live log. Saves back into features.ini with comments kept;
      the command line (game path, --uninstall, --cli) works as before. Fixed on the way: uninstall left the files
      the mod adds (BARCODE.txt) behind and the next install then backed them up as "originals" (19 instead of 24
      files installed); now `_RemasteredRestored_added.txt` records added files and uninstall removes them.
      Verified: window run on a fresh GOG copy (knives switch off -> DamageMul 1.0 installed), packaged exe opens
      the window and closes cleanly, CLI install -> uninstall leaves the folder identical to fresh -> reinstall 24.
      Tests: `tools/installer/test_gui.py GAME`, `tools/installer/test_exe_window.py`.
### Needs your decision
- [x] **C4_3**: the copy in the old Remastered folder was a downloaded "play as Pablo Ochoa" mod (moved to
      `archive/mods/Play as Pablo Ochoa (downloaded, C4_3)`). The build now uses your HiRes-weapons C4_3,
      and the build copies your small HUD crosshair into it. Boots fine, 47 starts at the camp.
### Menus / UI
- [x] **HUD scaling** (2026-11-29, switch `hud_scale`, Rust plugin `plugins/c47hud` -> `scripts\c47hud.asi` + `c47hud.ini`):
      the HUD is laid out once per level load in pixels of ZSysInterface +0x19/+0x1d (e.g. weapon box at x = width
      - 175, HitmanDlc 0xfd164cf) and the 2D layer is mapped with the same fields, while the renderer keeps its copy
      at +0x21/+0x25. The plugin (thread started from DllMain, no imports) sets +0x19/+0x1d = copy / scale whenever
      the renderer (re)sets them -> HUD drawn `scale`x with corners anchored, 3D at full resolution. Scale=auto =
      height/480 (so 640x480 laptop screens still fit; also the cap). Ctrl+= / Ctrl+- (main row) change it in 0.25
      steps, saved to the ini. Verified headless at 1280x720 through the real ASI loader + widescreen fix (logical 853x480,
      render 1280x720, screenshot) and `tests/test_hud_scale.py`.
      How found: hardware-breakpoint watcher `tools/re/watch.py` on +0x19 during a level load.
      2026-11-29 follow-ups:
      - Hotkeys were Ctrl+PageUp/PageDown read with GetAsyncKeyState: that fired while another program had focus, and
        PageUp/PageDown are the default "select next/previous item" keys (the item menu popped open). Now Ctrl+= / Ctrl+-,
        read from the game window's own messages (window subclass in the plugin) and swallowed, so the game never sees
        them. Tested headless (posted keys): '-' alone no change, Ctrl+- -> 1.25 + logical 1024x576, Ctrl+= x2 -> capped 1.50.
      - Level loads do NOT reset the resolution fields (only renderer start-up does; checked with a sentinel value
        through a real menu -> level load), so the new size is written at once and each scene lays out with it. Until
        the next level/scene load, right-anchored boxes (weapon box) sit off their corner (they were laid out with the
        old size); a forced HUD re-layout would need calling CIngameDisplay methods on the game thread (vtable
        `0xfeb3908`, e.g. weapon box slot 0x19c at `0xfd163b0`).
        Traced in play: the weapon box re-lays itself out (x = width - 175) whenever the shown weapon changes (message
        handler 0xfd15be0 -> vtable +0x68 -> 0xfd163b0), so switching/holstering puts it back at once. The ammo labels
        (width - 73, 0xfd16510) and centred menus (width / 2, 0xfd142b0) are laid out by setup code that also CREATES
        their text objects, so re-running it from the plugin would duplicate them - not done.
      - Laptop at 1.5x: 960x720, centred, all pages fine (briefing text types out over ~8 s, same as vanilla).
      - Mouse: the cursor clamps at the logical screen edge and every resolution read during laptop mouse use is the
        logical one (watch.py on +0x19/+0x1d), so cursor drawing and hit tests share the HUD space; the crosshair stays
        centred in game.
- [ ] **Display modes** (later goal): "Sharp" = full resolution, HiRes textures and models; "Retro" = lower render
      resolution upscaled with a CRT effect (scanlines / curvature / bloom). Pieces: render resolution vs window
      size in the render DLL, a post-process pass (OpenGL renderer, or a dgVoodoo/ReShade-style wrapper), a switch.
- [x] Keyboard selection in the **level list** (arrows don't move the highlight). DONE 2026-11-29 by the generic
      MenuKeys feature (c47menu): the rows are shown ZBUTTONs, arrows move the cursor (ZWindows root +0xd6/+0xde)
      between them, Enter selects, Enter again starts (tests/test_menu_keys.py). Older notes:
      2026-11-29: the Rust plugin can now hook the game window (c47hud does, on the game thread). Findings: the list
      is a `ZListBox2` window (class registration `_ZListBox2_PointerList` 0xfd173e0, message handler 0xfd17410,
      helper vtable 0xfeb3b08) inside the menu's window group state `StateSelectLevel` (set at 0xfd3c92b). Input reaches
      it through the engine's generic window messages, not through a key handler; next step would be finding the
      "select item" message (or the item list + selected index) so Up/Down can drive it. The menu cursor isn't in
      ZSysInterface; posted mouse moves don't steer it reliably headless.
      More (2026-11-29, `tools/scratch/try_levellist.py`): headless lockstep reaches the level list from Game(None)
      with `--seq=w3,esc,w3,esc,w4,esc,w4,esc,w4,enter,w4,enter,w4` (two intros + the blood-cell cinematic each need an
      Esc; then menu -> profile -> list, "Kowloon" highlighted). Posted moves DO move the menu cursor in lockstep (the
      arrow is drawn), but the ZListBox2 helper object (vtable 0xfeb3b08) does not exist yet at that point (created
      lazily on the first list message), and a snapshot diff found no clean int/float cursor cell (moves look
      coalesced/accelerated). Next: crash_bp on the list handler 0xfd17410 logging message ids ([esi+0x14]) while
      clicking/pressing keys, to find the select message and the selected-index field.
      Tried next (same day): crash_bp on 0xfd17410 never fires while the list takes keys/mouse (not its input path);
      Up/Down/PageDown/Right do nothing in the list. Mouse now works headless (`menu_click`, linear 0.32 px/px), so
      clicking rows is automated; a 3-run memory diff (rows 2/3/5, `tools/scratch/try_levellist.py`,
      `try_listindex.py`) found no index or per-item flag cell - the first run of a series is not byte-identical to
      the next ones (~1500 cells), so diff runs 2-4 of a series next time. A plugin-side "Up/Down = move the cursor
      one row (56 posted px) + click" would work without knowing the index, but clicks outside the list hit
      Cancel/Ok, so it needs the list's screen rectangle first.
      Also checked (`tools/scratch/try_list_wheel.py`): hover, WM_MOUSEWHEEL, arrow keys and PageDown leave the highlight
      alone; only a click selects, and the highlighted row at start is the profile's last level (from Hitman.sav).
      So a keyboard plugin = own row counter (seeded from the profile) + cursor walk + click, with the list rectangle
      and the cursor scale at the player's resolution (0.32 px/px measured at 800x600).
- [ ] **Retro mode needs your choice**: the stock GOG install renders with RenderD3D.dll (DirectDraw/D3D7 through
      DDrawCompat), the OpenGL renderer is optional. A CRT pass means either hooking DirectDraw in our plugin
      (works with any setup, more work), or recommending dgVoodoo2 + ReShade (CRT shaders exist; third-party
      downloads). Which way?
- [ ] Optional: the swirl could be shrunk more / moved; try `c47_menu_logo.py --cam-z -400`.

### Silverballer / HiRes weapons
- [ ] Silverballer as a separate shop item instead of a replacement (research).
      Scoping 2026-11-29: the laptop (e.g. C1_1_Laptop.zip, only Pack.* files) carries the shop's item groups through
      its Items.zip clip: ZITEMGROUPWEAPON / ZITEMGROUP objects with `Price`, `LocaleID`, `rPointerPicture`,
      `HeroCanPickup`, ammo ref. C1_1's laptop holds 28 item groups (Beretta, Uzi, M16, M60, Hardballer, R93, knives,
      wire, binoculars, compass, envelopes...) but its shop lists only 6, so a per-mission filter exists somewhere else
      (not a named property of StateEquipment/StateWeapon; likely HitmanDlc Laptop code - next: find the code that
      fills the "SelectedEquipment_" rows). A separate Silverballer then needs, per laptop AND per level: a cloned
      ZITEMGROUPWEAPON (new LocaleID + price + Silverballer mesh), an InventoryListItems ZBUTTON + monitor picture for
      the in-game menu, and the locale string - all appendable with c47spk like the C4_3 fence. Large; do after the
      filter is understood.
      Filter found (2026-11-29): HitmanDlc has a static shop table at 0xfeb63b0, 63 entries x 24 bytes:
      {flags = section | item bit, item group name, HiRes model, float, 0, ammo}, e.g. GunHardBaller 0x01020001,
      GunBeretta92_Silenced 0x01020040, RifleR93Tactical 0x02080002, Compass 0x00800040. The laptop's StateEquipment
      code (0xfd30c19...) walks the table once per section and calls AddAvailableEquipment (0xfd316e0) for entries
      whose bit is in that section's mask. The masks are LEVEL DATA: the laptop zip's StateEquipment object, unnamed
      ints after its class block = [3 money values, then one mask per section: close combat, pistols, SMGs, rifles,
      sniper, shotguns, ..., items, ...]. C1_1: knives 6 (Oyabun 2 + wire 4), pistols 1 (Hardballer), sniper 2 (R93),
      items 192 (compass 0x40 + binoculars 0x80); C2_1 pistols 65 (Hardballer + Beretta SD).
      So a separate Silverballer = (1) a table entry: slot 7 is empty (flags 0x01010080, empty name) -> flags
      0x01020080 (pistols, bit 0x80 unused) + a "GunSilverballer" name string (patch HitmanDlc.dlc like gsc.dll, with
      backup); (2) pistol mask |= 0x80 in each laptop's StateEquipment; (3) a "GunSilverballer" ZITEMGROUPWEAPON
      (clone of GunHardBaller with the Silverballer model + its own LocaleID) in every laptop and mission level,
      plus its inventory-list button and monitor picture; (4) the shop name in locale. The Hardballer then goes back
      to its original model/name. Next step: (1)+(2) on C1_1 only and check the shop lists it headless.
      Verified headless (2026-11-29, `tools/scratch/try_shopslot.py`, C1_1 laptop copy):
      - mask edit alone: pistol mask 1 -> 0 removes the Silverballer row; 1 | 0x04 adds "Beretta 92 $475" (so any
        mission can sell any existing item: a cheap "more shop choices" feature if wanted);
      - table slot 7 set to pistols bit 0x80 (here pointing at the Beretta's names) + mask 0x81 adds the row (listed
        first: slot order). This only works with HitmanDlc.dlc patched ON DISK - patching the table in memory when the
        DLL maps is too late for the laptop. So step (1) = a file patch of HitmanDlc.dlc (backed up, like gsc.dll).
      Left for the Silverballer: a free 16-byte spot in HitmanDlc for the "GunSilverballer" name (e.g. reuse the
      unused 66-byte "WARNING TIO KOON ... pItem=NULL" message), the GunSilverballer item group in laptops + levels,
      its inventory-list button + monitor picture, the locale name, and the Hardballer back to its own model.
      Spike (`tools/scratch/try_silverballer_shop.py`): DLL slot 7 -> "GunSilverballer" (name written over that
      warning) + mask bit + a clone of GunHardBaller appended as a TOP-LEVEL object: no row, because the shop looks
      items up by full path - "AllLevels/LaptopMain.zip\AllLevels/Items_Hires.zip\AllLevels/Items.zip\Items\" + name
      (0xfd302f0). The clone must sit inside that Items group, i.e. be inserted mid-tree, which shifts the id of every
      later object (ids are depth-first) - so c47spk needs an insert-with-renumbering of every object reference
      (DBL ref types, scripts by name are fine), or the clone is made once per file in c47edit (duplicate object).
      That is the one real blocker left; the DLL + mask half is proven.
      Blocker solved (2026-11-29): `c47spk.Level.insert_object(parent, ...)` inserts an object anywhere and renumbers
      every T_REF / T_REFTAB (also in nested script DBLs), like c47edit's save (`tests/test_insert_object.py`: all 62
      refs of the C1_1 laptop and 2351 of C1_4 still hit the same objects). With it the spike shows a new
      "GunSilverballer $550" row in the C1_1 shop next to the Loud Silverballer (`test-results/silverballer_shop.png`).
      In game (C1_4, headless, `tools/scratch/try_insert_boot.py`): MAIN-tree inserts work, even with ~7900 later ids
      shifted (empty group under C1-4__ExitBoxes: level runs) and at the end (last child of "Sound"). CLIP-tree inserts
      (the PLCP library the item groups live in: MainSetup.zip/.../Items) make the level exit while loading - even an
      empty ZGROUP, with refs renumbered, scripts recompiled, headers rewritten in tree order, and even as the last
      child of the last clip group (no clip id shifts at all). The scene header has no clip count (words: 10,
      textured faces); PLCP's count is raised. Next idea: compare with a level c47edit itself saved after adding a
      clip object, or watch where loading exits (trace the exit path).
      Crash caught (headless `Game(crash=[])` = debugger from process start, `re/watch.py catch_crash`): access
      violation in HitmanDlc 0xfe33fd7 (camera code: CamFollowGeom / CameraControlList / SelectNotify, func
      0xfe33d70), reading [obj+0x54] = 1. The notify struct (message MSG_CHOICEMADE) holds runtime ref 0x411d6 =
      object-table index 4566 = "MouseConCam" (a camera control, class 0x1fd728) in a normal run; after any clip insert
      that index is the next camera object (creation order shifted by one), not initialised -> crash. So some camera
      data stores an object INDEX outside the typed refs (not T_MSG: those are 0-35 message ids). Also: the earlier
      "empty group" tests cloned SoundRefGroup (random-sound routines); re-done with a routine-free group - same crash.
      Next: find what feeds that ref (watch writes to the notify struct's first dword during load).
      The level data itself is consistent after the insert: ActiveCameraList (2288) lists MouseConCam (2286) in a
      T_REFTAB, which is renumbered. Runtime table indices are not file id + constant (47: 2223 -> 2887, MouseConCam:
      2286 -> 4566), so the loader creates objects in its own order and resolves something positionally - the
      loader (how it turns file ids into runtime objects for the clip) is the thing to read next.
      More (crash hook reading the object table while the game is stopped at the crash): the runtime object table is
      IDENTICAL with and without the clip insert (Camera01 4565, MouseConCam 4566, NewFollowCamera 4567, ...; all
      with +0x54 = 1 in both runs). So clip objects are not created at runtime, only main-tree file ids moved up by
      one, and the camera notify that normally never fires on MouseConCam now does. Leaving PLCP's count unchanged
      doesn't help. The mapping from file ids to runtime objects lives in the scene loader (EngineData/HitmanDlc,
      not in the decomp yet) - that is where to look.
      Loader located: EngineData.dll ~0xff6c4c0 ("EngineData.cpp") walks the SPK, finds PROT (0xff6c4e9) and PCLP
      (0xff6c529), reads their object counts and fills a stack table at [ebp-0x8258] (~8342 slots, asserts "INT3 in
      %s at line %d" on overflow) while creating objects - the file-id -> object mapping to read next.
      Read further: that table is a 0x2000-bucket hash keyed by virtual +0x14 & 0x1fff over a list at scene+0x136.
      Checked with an execution breakpoint from process start (`Game(crash=[], crash_bp=(addr, fn))`,
      `tools/scratch/try_loaderlist.py`): the list holds 74 entries with 74 different HitmanDlc vtables - it is the
      CLASS registry (class id -> class info), not objects. So the file-id mapping is further on in that loader. Also not valid parents:
      a sound object, C1-4_BackDrop. Ruled out: header order, the tag state byte (now copied from a sibling: 1 =
      clip, 2 = included scene), PSCR, the pathfinder (rooms by name), AllLevels/*.zip (fonts only). Found on the way:
      a clip root and its main-tree instance SHARE one object header (e.g. AllLevels/MainSetup.zip ids 64 and 2284),
      so clip objects are tied to main-tree ones in some way the engine checks. The laptop is fine (shop row
      appeared). Repurposing an unused item instead
      does not work either: each level's Items group only holds that level's items (Luger in 2 of 24 files).
      `c47spk.clone_subtree` (item group + its 13 parts, refs kept like c47edit's Duplicate) is ready for when the
      crash is understood; c47edit itself only appends at the end of the main tree, which is why its edits load.
      SOLVED (2026-11-29): not a clip problem at all. Bisecting insert positions in C1_4 (`tools/scratch/
      try_insert_boot.py under=#ID@CHILD`) showed ANY insert (clip or main tree) that shifts MouseConCam (2286) kills
      the level, while shifts starting one object later are fine. Two side tables hold ABSOLUTE object ids that
      insert_object did not renumber:
        * ZDEF chunk (`FEDZ`): the scene globals (HitmanGround, CrossHair, MainCamera -> CameraControlList,
          DialogCamera, CUI, Items_Group, ScopeCamera ...) as a names list + a normal DBL with T_REFs. After a shift
          the engine's SelectNotify routine (StdRouts.cpp "CamFollowGeom", HitmanDlc 0xfe34060, msg 16 -> 0xfe33d70)
          runs on MouseConCam instead of CameraControlList and reads its +0x54 as a list -> the access violation.
          Found by a deep stack at the crash (`tools/scratch/try_camstack.py`) -> switch table -> routine strings.
        * Pack.LGT (zip member): "TGL\0", size, chunk count, ABGR chunk, then 2792 NLAP chunks {tag, size, object
          id, data} sorted by id - per-object records for groups, cameras, meshes.
      `c47spk.insert_object` now renumbers both (ZDEF in the chunk, Pack.LGT on save via `remap_lgt`), and takes
      `index=` to insert at any child position. Result: clip-tree inserts, the 14-object GunHardBaller subtree clone
      and inserts before the cameras all run (`tests/test_clip_insert.py`, in game; `tests/test_insert_object.py`
      now also checks every ZDEF ref and LGT record keeps its target - it fails without the LGT remap).
      End to end in a MISSION level (`tools/scratch/try_silverballer_mission.py`, C1_4 + HitmanDlc slot-7 patch):
      giveall lists "Silverballer" as its own item next to "Loud Silverballer"; selected, the HUD shows
      "Silverballer", Clip 7, and it fires (7 -> 4). It shares the .45 ammo pool (Total 1003). Remaining for the
      feature: the user's naming choice, then per level: clone + LocaleID + Silverballer mesh on the clone, laptop
      mask bit, DLL table patch in build_mod.
      Through the REAL shop too (`tools/scratch/try_silverballer_e2e.py`, test install patched temporarily and
      restored byte-identical): main menu -> C1_2 -> briefing laptop shows a "GunSilverballer $550" row; clicking it
      charges $550; the C1_2 mission then creates the item for 47 (log: "Inv pic not initialized yet for
      GunSilverballer"). Still missing for a release: locale strings `/AllLevels/Items/LongNames/GunSilverballer` and
      `/ShortNames/GunSilverballer` (Setup/locale.zip; the log asks for both), its own inventory/shop picture, and the
      clone's mesh (the clone shares GunHardBaller's).
      Still to do, needs your call on the naming first (today: Hardballer slot = "Loud Silverballer", Beretta SD slot =
      "Silverballer"): the item group in every mission level (+ its model children), inventory-list button and
      monitor picture, locale name, and which slots go back to their original guns.
- [x] Patched files mirrored into `mods/Remastered and Restored` (C0_1, C1_1, C1_2, C1_3, plus new
      `Intro.zip` and `Setup/locale.zip`); changelog lines added to `C1_HongKong/BARCODE.txt`.

### Balance (your "Check" list: one-hit kills for sniper, shotgun, knife)
- [x] Applied as switches: `one_hit_sniper` (R93 DamageMul 2 -> 24/20) and `one_hit_knives` (DamageMul 7 -> 21).
  Damage = ammo NearDamage/FarDamage x weapon DamageMul; NPCs have 20 HP. Shotguns left as is (range falloff).
- [ ] "Make bomb/suit illegal": legality is decided in engine code (`DoesObjectCarryWeapon`), not in data;
  (Your Levels.xlsx: "Make suit illegal" is a C4_1 task; CONTRACTS.xlsx: "Make Bomb Illegal item" - which suit in
  C4_1, and should a visible bomb make guards hostile like a gun?)
- [ ] Your CONTRACTS.xlsx task "Fix crash by freezing player when pulling out bomb remote": NOT reproduced
  (2026-11-29, `scratch/bomb_remote_crash.py`): C1_2 + giveall, each of BombRemote, BombRemoteControl,
  BombCarTrigger, BombCar taken via the item menu, held, walked with, fire button pressed - no crash (the remote
  control / trigger set off the car bomb cutscene). Which level / situation crashed for you?
  now that scripts can be changed, a guard-side check (e.g. in ValidateAttackForGuard) could do it.

## Future goals (big, later)
- [ ] **Mission statistics, ratings and the economy (asked 2026-11-30; design - not started)**:
  - End-of-mission STATS screen like the later games: bodies found, witnesses, times spotted / cover blown, shots
    fired, kills (targets / guards / civilians), time taken, alarms raised, disguises used.
  - RATINGS from those stats, from Silent Assassin (the mark of a true professional) down to Mass Murderer when you
    kill everyone and get spotted. Study how Hitman 2 / Contracts / Blood Money score and name the ratings (their
    code + data are readable: `tasks/OTHER_TITLES.md`; BM's 1344 class names should name the stats classes).
  - ECONOMY rebalance: pay per mission; CLEANER FEE deducted per civilian killed (and maybe per body found / witness).
  - RESPAWNS: drop them for the normal game (too gamey); keep them only on an EASY difficulty when difficulty settings
    are tuned. Instead AUTO-SAVE regularly (extend the checkpoint system: c47menu checkpoint.rs) so getting spotted
    and losing = load a recent save.
  - FINAL STRETCH: before the second-to-last mission (SWAT hunting you) and the last one (the Agent 48 clones), let the
    player SPEND everything saved so far - you can't bring weapons in, so the purchase is RESPAWNS: the more money
    saved over the campaign, the more respawns for the final push.
- [ ] **C2_2 gate: show the "follow a guard through" trick (asked 2026-11-30; BACK BURNER - not started)**: in Rotterdam
  Harbor (with Boris) the player has to tail a guard through the password gate, and nothing teaches it. Idea: a
  low-level guard (orange overalls) runs up to an elite guard (gas mask) - "Hey, can I pass through with you? I
  forgot the password." - "Yeah, sure." - and the player watches them pass the gate together. WHERE: at the FIRST
  gate, right by 47's start - he begins in a small enclosed area, so the scene plays in view as the mission opens.
  Look for CUT voice
  lines that already explain the mechanic (all speech is global in Sounds/Speech/English.bin, so any level can play
  any line; cf. guard_small_talk / rr_small_talk.py for restoring cut barks) and script the scene in the C2_2 guards'
  .sdl (walk-to, ShowText / speech, then both walk through). Also restore 47's cut reactions to the dogs ("Easy
  there") when a dog notices him.
- [x] **Noise lure / distraction (done 2026-11-29, switch `noise_lure`, `tools/rr_lure.py`, test `tests/test_lure.py`)**:
      guards have no investigate-the-noise behaviour (Alert.HeardCreepySound only draws the weapon); sound types are
      1 shot, 2 gun empty, 3 pain, 4 footstep, 5 door, 6 bullet impact, 7 death, 8 strangled, 9 silent shot - no
      item/throw sound, so no coin. The patch adds to Guard.sdl's main Msg_Sound (case 6, impact 4-12 m, 47 unseen,
      guard idle): walk over aiming (Alert.SlowApproachAiming), look ~10 s, stand down, back to the post.
      Verified headless (C1_2 door guards, 47 8.5 m away, one silenced shot into the street ~4 m from them): both walk
      to within 15 cm of the impact, then return to their posts. Why it first looked broken: headless runs leave
      Sound.dll out by default (3+ instances with sound crash) and WITHOUT the sound system the AI gets NO Msg_Sound
      events at all (no footsteps, shots or impacts) - AI hearing tests need `sound=True` and RUN_ALONE.
      Probe (`scratch/lure_probe.py`, prints in every Msg_Sound handler): footsteps reach the main handler while
      idle; an alerted guard gets sounds in the Alert sub-state handlers instead.
- [ ] **First-person mode (asked 2026-11-29)**: walk around and shoot in first person, with 47's gun visible in
      his hand. STEP 1 DONE (switch `first_person`, c47menu, key V): the gameplay camera's update (MouseConCam,
      HitmanDlc 0xfce7000..0xfce7ec9) eases its follow distance [esi+0x51] to [esi+0x55] = 150.0 / 100.0
      (immediates at 0xfce7152 / 0xfce715b), then raycasts and sets pos = target + offset via [cam+8]->vfunc
      0x160(matrix, pos). Distance 0 = camera at the target, 181 cm above 47's feet: no head in view, turning,
      walking and the game's aiming all work (tests/test_first_person.py). STEP 2 DONE (gun in hand): a hook
      before the camera set call (0xfce7ea1) moves the camera 30 cm along view-matrix row 0 (forward, measured)
      and 40 cm down: no head/body in view in any movement, 47's hand + pistol show at the bottom when drawn and
      firing (ini FirstPersonForward / FirstPersonDrop; 15/15 clips the head, 20/25 shows the gun only when
      firing, a negative follow distance breaks the look-at = grey screen). Over-the-shoulder view added (V
      cycles shoulder -> first -> stock): distance 110, 35 cm right (view row 2; 45 looks right at 4:3 only), 40 cm lower; raising the
      camera pushes 47 out of frame because the view direction is computed before the offset.
      Up/down research (2026-11-29): the stock camera never pitches; with a weapon drawn, vertical mouse moves
      the orbit camera's HEIGHT (+-45 cm, sysinterface mouse y +0xa99) and the 3D CrossHair object (attached ~10 cm
      in front of the camera) follows, so stock "aiming up" = a higher, still level view. In first person (distance
      0) that does nothing. Real pitch = rotate the view matrix [ebp-0x104] about row 2 in the 0xfce7ea1 hook (sin/cos
      from accumulated mouse y, computed by the worker) AND check shots follow the camera ray (CrossHair position /
      the game's aim raycast) - spike 2026-11-29: CrossHair (the visible one) is written by 0xfe270f9 / 0xfe26230
      (its placement code, via the generic SetPosition 0xfd629c1/d5) and read only by 0xfd6ca2b / 0xfd6e0c3
      (render-side) while 47 fires: the firing code doesn't read it, so shots use their own aim. Next: watch the
      projectile / hit code (who reads 47's weapon matrix, or the camera's +0xeb0 world copy, on a shot).
      STEP 3 DONE (up/down look): the 0xfce7ea1 hook rotates view rows 0/1 (forward/up) by a pitch the worker
      derives from the accumulated vertical mouse (sysinterface +0xa99; 0.08 deg/count, +-50 deg, baseline follows
      at the limits). The game aims along the camera: bullet ray elevation level +1.6, up +19.7, down -18.7 deg
      (bullets are projectiles; their per-frame raycast is called from 0xfdd7123 -> tests/test_first_person_aim.py,
      breakpoint trace with the ray read at call time). All 13 levels checked 2026-11-29 (`scratch/fps_all_levels.py`
      + `scratch/fps_shots.py`): V -> shoulder -> first person -> stock, walking, turning, looking up/down, no crash,
      first-person view in every level (the camera's +8 position is parent-relative, so a raw distance check is
      only meaningful where the camera hangs off the world root).
      Walls (fixed 2026-11-29, `scratch/fps_wall.py`, `scratch/fps_wall2.py`): pressed against a C1_4 building corner the
      first-person camera (30 cm ahead + 40 down, applied AFTER the game's own wall check) ended up behind the facade
      -> the void outside the level. The hook now ends with fp_clamp: the game's camera ray (scene vfunc 0x3c0(ray,
      5, -1), layout taken from the camera update at 0xfce7dcc) from the pre-offset position to the offset one, and on
      a hit the camera stops 15 cm short of it (facades sit ~10 cm in front of the collision surface the ray finds;
      4 cm still showed the void). Also covers the shoulder view's sideways offset. Ini FirstPersonWallMask (5).
      Formerly NOT YET: (a) up/down look - the stock
      camera has a fixed pitch (vertical mouse unused; view dir [esi+0x2d] from 0xfce6300 with mouse x only);
      (b) the gun in view - 47 holds it low, the game has no view model: next try = in first person, set the
      held weapon object's world matrix each frame to camera matrix x offset (after the camera set call at
      0xfce7eb1), or a camera-attached copy of the weapon mesh. Original notes: Pieces: (1) camera - the follow camera's offset/target (the engine already has a scope camera,
      ZDEF `ScopeCamera`, and debug cameras) moved to 47's head bone, yaw/pitch from the mouse; (2) hide 47's own
      head/body meshes (or near-clip them) so they don't fill the view; (3) the gun: keep the third-person
      weapon model in the hand bone and let the camera see it, or a separate view-model attached to the camera;
      (4) aiming: crosshair at screen centre and shots along the camera ray (the scope camera path may already
      do this); (5) toggle key (plugin window hook) and a features.ini switch. Tier: plugin (big). Start by
      finding the camera update and the scope camera code with headless + re/watch.py.
- **Modern-Hitman controls and gameplay (reach goal, asked 2026-11-29).** Tiers = how deep we must go.
  Tools that make these possible now: Rust ASI plugins (in-process hooks), `re/watch.py` (who reads/writes X),
  headless runs with posted input + screenshots for before/after checks, script modding for AI-side changes.
  - Smoother turning (turn-left/right animation jitter): engine-side. Find the player turn code (watch 47's facing
    angle while posting turn keys / mouse), then blend or rate-limit the turn and suppress the turn-in-place
    animation restart. Tier: plugin (medium).
    Measured 2026-11-29 (`re/find_yaw.py`, `re/turn_model_steps.py`, keyboard turn keys held, C1_4, slow motion):
    - The game logic turns 47 at a fixed 30 Hz: exactly 5 deg every 33.3 ms (150 deg/s). Written by HitmanDlc
      `+115b8e` (called from `+12d742`) into 3x3 matrices (left-handed, Y up, det -1).
    - A second copy is interpolated per rendered frame: linear between the last two logic steps (one tick behind),
      an even 0.227 deg per frame at 660 fps - written by `+a2a02` (from `+a1f5c`). The camera turns every frame too.
      So the rotation itself is smooth at any frame rate.
    - What does move unevenly on screen: the turn-in-place animation - 47's head and shoulders sway left/right by a
      large amount while he turns on the spot (`test-results/turn_body_strip.png`). Likely "the jitter"; waiting
      for confirmation of what exactly looks wrong (keyboard turn keys, mouse turning while standing, or walking).
    - Lockstep measurement (47's position per frame, turn key held): facing +5 deg every frame, smooth; his position
      walks a small loop (up to 7 cm) once per ~24 frames (0.8 s) - the turn-in-place animation's foot steps moving
      the root. The follow camera tracks that position, which would explain the on-screen sway. Possible fix if
      confirmed: hold 47's position still while he turns on the spot (engine-side, plugin).
      Trail for that fix: the only writer of 47's position (+0x8e8) is HitmanDlc 0xfde35bb in 0xfde3120 (per game
      step: position = base + rotated(velocity at +0x2eda x dt); rotation -> +0x8c4), called with (rotation, base
      position) from 0xfdea3a7 via vtable +0x82c. While turning on the spot the velocity is 0, so the wobble is in the
      base position the caller computes (likely animation root / foot planting) - next: watch that caller's inputs.
    - [x] DONE 2026-11-29 (switch `steady_turn`, Rust plugin `plugins/c47turn` -> `scripts\c47turn.asi`, test
      `tests/test_steady_turn.py`). Logged per logic step (`tools/scratch/try_turn_log.py`): the "base" from 47's
      animation controller ([esi+0x2eb9] vfunc +0x30 -> [ebp-0x10]) is a PIVOT that stays fixed while he turns on
      the spot. 0xfde3120 then sets position = pivot + rotated centre of the box around his two feet
      ([esi+0x2ea9] / [esi+0x2ead], the "SetBox" code), so the stepping feet of the turn animation move him in a 3-4 cm
      loop every ~24 frames, and the follow camera with him. The plugin hooks 0xfde358f (just before that sum): for
      the player only (vtable 0xfec9eb4) and only while his velocity x/z (+0x2eda/+0x2ee2) is exactly zero, it keeps
      the world-space offset at its value from when he stopped; moving -> engine value. Measured: turn-in-place
      drift 8.14 cm -> 0.01 cm (max step 1.53 -> 0.01 cm/frame), walking 30 frames 156 vs 168 cm (start points
      differ), the hand-back at walk start adds ~5 cm to the stock game's own ~67 cm first step. Patch site checked
      byte for byte (other versions untouched); `c47turn_state()` export (1 patched, -1 unknown version).
      Not yet confirmed by you as THE jitter you meant (the rotation itself was already smooth).
      SteadyHead (2026-11-29, c47turn.ini [Turn] SteadyHead=1, your CONTRACTS bug "turning has a jittery head
      animation"): read watches show the two turn slots (+0x20a9 Turn*L*, +0x214d Turn*R*) are read only while
      turning on the spot; renaming their set-up patterns changes nothing, but copying the standing-pose slot
      (+0xae1) over them does: he turns in his standing pose. The hook does it on the game thread (only when the
      slots differ). Measured (`scratch/steady_head_check.py`): head x on screen spread 13.7 -> 7.0 px (range 47 ->
      20 px) over a 170-degree turn; same turn rate; pistol and sneaking turns and walking off fine; turn-in-place
      drift 0.59 cm (was 0.01 with only the position fix; stock 8 cm) - test threshold now 1 cm.
  - [x] DONE 2026-11-30 (owner's design: HOLD Ctrl = crouch, Space = stock sneak): c47menu crouch.rs + Contracts'
    crouch clips ported from the player's own copy (tools/anm_crouch_port.py, anm_expand.py, apply_crouch.py;
    tests/test_crouch.py). Details: tasks/OTHER_TITLES.md "Crouch". Old notes below.
  - Crouch-walk behind cover: C47 has only "sneak" (slow walk), no kneeling. Needs a crouch pose + crouched walk cycle
    Animations already in the data (2026-11-29 search of all levels + HitmanDlc): NPC `Crouch_Down` / `Crouch_Ambient`
    / `Crouch_Listen` / `Crouch_Up` (hide-crouch, Neutral.sdl), `Shoot_Kneeling` / `Shoot_Pose_Kneeling`, 47's
    `Sneak_Forward/Left/Right/Backward/Tense/Check_Back`, prone `Crawl_2..7` (+ Gravel_) in C4_1, `KneelLR` (C5_1).
    So a crouched IDLE exists (Crouch_Ambient on the shared skeleton), a crouched WALK cycle does not -
    (new animation: author in Blender on the C47 skeleton and write the .ANM format, or reuse NPC kneel poses),
    lower camera, lower visibility for AI checks. Tier: plugin + new animation data (large).
    Spike 2026-11-29 (kneel when sneaking in place): 47's animations are looked up ONCE at set-up by name pattern
    (e.g. "Sneak_Ambient" at 0xfdddd23 -> vfunc 0x690 -> handle cached at [esi+0x1001]; Sneak_Forward* etc. nearby
    at 0xfdddfee..). Renaming that pattern at load (Hide_Crouch / Crouch_Ambi* / Stand_Rel*) changes nothing while
    sneaking in place, and the push never runs during play - that handle isn't the sneak-still pose. Next: find
    which cached handle plays while sneaking still (watch reads of [esi+0xf5d..0x1100] during sneak), then try
    pointing it at an NPC crouch (if 47's animation set has them). Sneak itself works headless (71 vs 155 cm/s).
    Follow-up: the set-up code caches ~48 animations in 0xa4-byte slots on the player object (map: Std_Pose
    +0xae1, Stand_Rel* +0xe15, Drag_Ambient +0xf5d, Sneak_Ambient +0x1001, Walk_Forward* +0x1cd1, Turn*L* +0x20a9,
    ...; `scratch/watch_anim_slots.py`). While sneaking in place the game reads the Sneak_Ambient slot (90 reads/s,
    0 when standing) and Std_Pose. Renamed at load, "Hide_Crouch" resolves to a different animation (slot pointer
    0x120133a0 vs 0x120063a0; "Crouch_Ambient" falls back to the stock one), yet the back view of 47 barely changes
    (pixel diff 0.2) - the slot may be an overlay on the sneak base pose. Next: side view (debug camera) / head
    bone height to see what that slot really drives.
    Slot map + copy test 2026-11-29: 47's set-up caches 47 animation slots (0xa4 bytes each; Std_Pose +0xae1,
    Shoot_Pose_Gun +0xb85, Stand_Rel* +0xe15, Drag_Ambient +0xf5d, Sneak_Ambient +0x1001, UB_Hold_* +0x1149.., Run*/
    Walk*/Sneak_* moves, Turn*L*/R* +0x20a9/+0x214d, LeanOut*, Cut_Throat, Poison, Die_Stomac, ...) - no kneel or crouch
    among them. Copying a slot over another DOES change what plays (that is how SteadyHead works); Drag_Ambient over
    Sneak_Ambient makes sneaking-still a bent-over drag pose (head lower, arms reaching) - not a crouch. A real crouch
    would need a crouch animation entry from an NPC slot (NPCs have Crouch_Ambient) or new animation data.
    Side view tried 2026-11-29 (`scratch/crouch_side.py`: turn 47 by writing his rotation at +0x8c4, screenshot a
    frame later): no visible turn - the renderer uses the interpolated copy (written by +a2a02), so that needs
    both copies or the debug free camera. Renamed slot still shows no pose change from behind. Parked.
  - [x] Fiber-wire kill flows straight into dragging the body (done 2026-11-29, switch `garrote_drag`,
    `tools/rr_garrote_drag.py`, test `tests/test_garrote_drag.py`). Turned out to be script-only: being.sdl (base of
    every character, identical in all levels) has `Strangulated()` (negative-damage instant kill = the wire's
    close-combat kill; knives do positive damage) -> Killed -> `Dead()`, which already sends 47 `ActorDeadRef`. After a
    strangle it now also sends `GeomObj.SendCommand_i(iRefHitman, "DragdeadBody", ref)`: script commands are engine
    messages (same registry as MSG_*), and 47's character handler (HitmanDlc ZT1Obj, message slot +0x971) calls
    Drag(body) (vtable 0xfec9eb4 slot +0x934, `0xfddec70`: flag 0x200000 in +0x3034, MSG_DRAGSTART to the body) - the
    same thing the action key does. Verified headless: IsDraggingBody(47) = 1 one second after the kill, 47 in the
    drag pose and walking backwards. Real wire kill end to end also automated (`tests/test_garrote_real.py`: giveall,
    PageDown x14 + click selects the Fibre wire, fire held 4 s from right behind the C1_4 stairs guard, strangle ends
    ~5 s later, IsDraggingBody = 1 one second after; walking forward/left/right moves the body along with 47, 20-40 cm
    behind him - positions read straight from memory). Respawned characters reset the flag.
    Tried on the way: the sibling message "CarryDeadBody" (+0x975) does nothing visible on a fresh body (no carry).
  - [ ] Enforcers in every level? (question for you) Guard.sdl already knows each guard's own outfit
    (`sGuardDress = GetSuit(iRefThis)`), so "guards in the same outfit as your disguise get suspicious within 4 m
    after ~5 s" is a small generic patch. But in C47 you walk among same-outfit guards for long stretches (C2
    sailors, C4 soldiers, C5 SWAT), so this would make those levels much harder - WoA only lets a few named
    enforcer roles see through. Your call: all same-outfit guards / only officers (per level list) / leave as is.
    BUILT 2026-11-29 as switch `enforcers_all` (OFF by default; `tools/rr_enforcers_all.py`, test
    `tests/test_enforcers_all.py`): same-outfit guards poll next to every small-talk poll (idles, patrol animations,
    waypoint walks, 47's footsteps), hint after ~1.5 s, attack after ~5 s within 4 m; compiles in all 13 levels
    (`re/compile_check.py all` on a build with it on). Turn it on in the installer to try it.
  - Other WoA features, roughly easiest first: guard warnings/escorts and small talk (done), disguise suspicion
    (partly done for Tzun - generalise to all "enforcer" NPCs per disguise), HUD scaling (done), quick weapon/item
    hotkeys (done, see below), mission objectives/HUD prompts via HUD messages, coin/item throwing distraction (AI already reacts to
    sounds - Msg_Sound), body hiding in containers, non-lethal subdue (knock-out instead of kill), save anywhere,
    over-the-shoulder aim camera, cover system, instinct-style target highlight. Each needs its own spike.
  - [x] Quick item keys (done 2026-11-29, switch `quick_items`, c47menu, test `tests/test_quick_items.py`): 3 = fibre
    wire then knives, 4 = pistols (silenced first), 6 = SMGs / rifles / shotguns; pressing again takes the next one
    carried; ini Quick1..4 / Quick1Key..4 (item object names, '*' prefix match, '-' exclude). How: the item menu
    (ZWindows list `InventoryList`, vtable 0xfeb41c8) has no pointer - PageDown/PageUp move a highlight bar
    (+0xd4 = row y + 4; writing it only moves the picture), the fire button takes the row; rows are ZBUTTON
    children named after the item objects, only owned ones shown (+ InvNothing = holster, InvCancel), and the
    first PageDown opens it with the bar on the item in hand; the bar wraps at both ends. The plugin posts
    PageDown, reads rows + held item, steps the bar the shorter way (one press per ~50 ms, re-reading the bar
    every step, so a dropped press is just retried), then a left click. Nothing of that kind carried = the
    menu closes on the item in hand. Gameplay keys are window messages (only system.dll's key query reads
    GetAsyncKeyState), checked with RR_NO_KEYTAB=1 too. Item names seen across levels: CloseCombat*/Closecombat*
    (wire, knives), Gun* (pistols + GunSawnOffShotgun), Sub*, Rifle* (incl. snipers, blowgun, minigun).
    All 13 levels checked (`scratch/quick_all_levels.py`, giveall, 3 3 4 4 6 6): right category every time, menu
    closed; C5_1 has no wire/knife: slot 1 also takes its `PoisonInjection` and `Stun Gun` (names can have spaces).
    HitmanDlc loads at another base in C2_1 / C5_1: the plugin relocates its vtables (tests must too).
    Faster picks (2026-11-29): the menu's selection object (vtable 0xfeb3a3c; slot +0x1c = its per-frame update
    while shown, 0xfd15b00) has +0x50 = the selected row's ZBUTTON. A stub in that slot records the object and, on a
    request from the worker, does what the game's step (slot +0x7c, 0xfd16a90) does - old row ->vfunc 0x268(color
    [+0xd8], 0, 0), +0x50 = target, target ->vfunc 0x268(color, 1, 0), this ->vfunc 0xa4 - on the game thread;
    then the worker clicks. Menu up ~9-13 frames instead of 16-65. First version wrote +0x50 from the worker: the
    monitor picture of the row the menu opened on (follows the row highlight) stayed on screen under the weapon box
    - caught on a screenshot; tests/test_quick_items.py now checks MonitorPics is hidden after every pick (fails on
    that build). Stepping stays as the fallback. Checked with `scratch/quick_clean.py` (key presses + memory reads
    only, item in hand = hero +0x4c -> held Item +0x70 mesh): same items as the stepping build in C1_3, C1_4, C3_1,
    C4_1, incl. a 0.8 s double tap and after holstering. Game rules (same with stepping): no switch while carrying
    C1_1's suitcase or C4_3's starting M16; keys ignored during C1_2's limo cutscene.
    LOCKSTEP PITFALL found on the way: `g.plugin_call()` (remote thread) between presses makes the NEXT posted key
    press do nothing - never call plugin exports mid-sequence in input tests (shot() is fine).
    Mouse wheel (2026-11-29, ini WheelItems, test `tests/test_wheel_items.py`): the game ignores WM_MOUSEWHEEL;
    now the first notch opens the item menu, every notch steps a row (down = next), and a click takes the
    highlighted item 0.7 s after the last notch - all through the game's own PageDown/PageUp. A step sent right
    as the menu appears is lost, so the first one waits ~60 ms. Not while a quick key, menu, laptop or console is up.
    Soak 2026-11-29 (`re/soak.py 120`, all 13 levels, ~1500 seeded random actions with every shipped plugin: views,
    quick keys, firing, item menu, laptop Esc/Backspace, arrows): no crash.
    garrote_drag stress 2026-11-29 (`scratch/repeat_test.py tests/test_garrote_drag.py 12 4`): 12/12 PASS, identical runs -
    the one earlier crash under the full parallel suite did not reproduce.
    Same at 1280x720 WITH the widescreen fix (h1w.asi, like the playtest copy; `re/soak.py 120 --wide`): no crash.
- [ ] **Frame rate** (note 2026-11-29: RenderOpenGL looks up wglSwapIntervalEXT but never calls it, so on a real
  machine the driver's default vsync - usually on - caps the frame rate at the monitor's refresh; the uncapped
  hundreds of fps are the headless harness turning vsync off. A frame cap only matters with vsync forced off.)
  (checked 2026-11-29, `scratch/fps_dependence.py`, `scratch/ragdoll_fps.py`): the game renders
  through OpenGL with no frame cap (hundreds of fps; DDrawCompat's FpsLimiter only covers the D3D path). 47's
  walking / running distance per game second is identical at 30, 60, 144 and 300 fps (logic runs at a fixed
  30 Hz). Ragdolls: an uncontrolled Uzi kill moved the body ~3 m at 30-144 fps but 0.55 m at 300 fps - not a
  fair comparison (different hits per run; the aiming harness picks the wrong door guard up close). If bodies
  do behave differently at high fps, an optional frame cap in c47menu would fix it cheaply.
- [x] **On-screen messages from the plugins** DONE 2026-11-29 another way (c47menu `Messages=1`,
  `tests/test_messages.py`, also `--wide`): the plugin draws its own text. RenderOpenGL.dll's GDI32 SwapBuffers
  import -> hook that draws with the game's GL context (Arial bold, height = window/24, GDI font display lists via
  wglUseFontBitmapsA, centred 1/6 from the top, black shadow; every GL attribute / matrix pushed and popped) and
  then swaps. Shown: "Fast forward x4" while T is held, "Nothing of that kind" for a quick key with no item of
  its kind, the view name when V cycles the camera. D3D / Glide renderers: no messages (nothing else changes). Older research, the engine's own route:
- [ ] **HUD messages from the plugins** (research 2026-11-29, would allow quick-key feedback like "no pistol",
  an instinct-style target hint, objective reminders): scripts' `Ctrl.DisplayWarning` / `DisplayInfo` natives
  (0xfd93a50 / 0xfd93a70) tail-jump to Ctrl->vfunc 0x394 / 0x398 with the native's argument block (msg, type, x, y,
  z); `TrackLinkObj.DisplayWarning` (0xfe036e0) gets the scene object "rIngameBriefer" ([sysi+0x59]->vfunc 0x30
  -> scene->vfunc 0x9c(name, &out); out = an object REF id, e.g. 0x409ec) and calls actor->vfunc 0x26c(briefer,
  actor+0x865, msg). Not ZSysInterface (its vtable is shorter). Next: resolve the briefer ref to its object and
  check it for the 0x394 slot, or call 47's vfunc 0x26c on the game thread (window hook) with a locale id.
  Tried (remote call, `scratch/briefer_probe.py`): 47->vfunc 0x26c(briefer ref, [47+0x865], "AllLevels/Warnings/
  AlertedByShooting") returns 1 but nothing shows (maybe needs the game thread, or 47 is not a valid sender). Parked.
  The `Ctrl` interface entry (gsc.find_interfaces) holds no object pointer: Ctrl natives get `this` per call from
  the calling script's context, so a plugin can't reach it without a script-side hook. Parked.
- **Nexus release**: `build/release` is the upload folder; draft notes in
  `mod/handmade/README - Remastered and Restored.txt`. Needs screenshots, a short video, final changelog.
  Screenshots (2026-11-29): `python tools/nexus_shots.py` takes 1920x1080 shots headless with the HUD plugin into
  `build/nexus/screenshots/` (HUD at 1080p with the Silverballer, laptop Equipment page, in-world guard warning,
  restored small talk; `garrote` on request - its only scripted spot is a cramped stairwell). ~15 s for all.
  Clip: `python tools/nexus_shots.py clip` records 47 walking up to the C1_2 door guard until his remark, one shot per
  lockstep frame (exact 30 fps): `smalltalk_clip.webp` (640 wide, 7 MB), `.gif` (480 wide, 15 fps), frames in
  `build/nexus/clip_smalltalk/`. A real video (MP4 for YouTube) needs an encoder such as ffmpeg - not installed.
  Distraction (2026-11-29): `nexus_shots.py lure` (2 stills) and `clip_lure` (`lure_clip.webp` 3.3 MB / `.gif`, guards
  coming down the C1_2 steps to the impact; cut before the limo cutscene).
  Don't bundle the widescreen fix (third-party); link to it instead.
- **Safehouse between missions**: 47's hideout with a shooting range; weapon racks showing every weapon
  taken from missions (like Hitman 2/Contracts); collected weapons can be brought into later missions.
  Pieces to research: a new hub level (could start from C0_1 training), carrying inventory between levels
  (the laptop already transfers purchases), persistent collection (save file or a script flag per weapon).
- **Dual-wield sidearms**: buy two of each pistol in the shop (game supports dual Hardballers/Berettas when
  you carry two; shop would need a second item entry per pistol).
  Checked 2026-11-29: AddAvailableEquipment's 2nd argument (always 1) is not a quantity - 2 only moved the pistol row
  after the sniper (sort position). A second entry per pistol is possible now (shop table slot + mask bit +
  `c47spk.insert_object` item clone, see Silverballer above).
  Tried 2026-11-29 through the real shop (`tools/scratch/try_dual_shop.py`, test install patched + restored): table
  slot 7 = a copy of the GunHardBaller entry (pistols bit 0x80), C1_2 laptop mask |= 0x80 -> a second "Loud
  Silverballer $550" row appears and both can be bought ($550 charged twice), but in the mission 47 has ONE Loud
  Silverballer (Clip 7; the item menu lists it once): the inventory merges items of the same name. So dual pistols
  need either an engine change (inventory count -> dual mode) or finding how a picked-up second pistol triggers it.
  Spike 2026-11-29: a second `giveall` doesn't give two guns either. The data has a two-gun aim animation
  (`Ub_Aim_Gun_Two_Guns` in Skeleton_01.mor, every level) and HitmanDlc caches it for CHARACTERS (NPC animation
  set-up 0xfda5b20: `*Aim_Two*` -> +0x2d0, `*Aim_Gun` -> +0x2d4, plus *_L/*_R pull/drop/pick-up variants); the NPC
  aiming code 0xfda2913 picks +0x2d0 when vfunc 0x794 == 1 and a left-hand item exists (vfunc 0x788, cf.
  GetLeftHandRef). So NPCs can hold two guns; 47's own animation set (0xa4-byte slots on the player object) has
  no two-gun slot found. Dual pistols for 47 = new player-side engine code (aim/fire/reload with a left-hand gun):
  large, parked. An NPC with two guns (give one a left-hand item) would be a cheaper first look.
- [x] Keyboard selection in the level list (done 2026-11-29: c47menu MenuKeys, arrows + Enter).

## Tips
- Esc skips the intro and cutscenes; on the laptop, the **power button** skips straight to the mission.

## Sneak is already a toggle (2026-11-30)
hero+0x3034 bit 0x40000 = sneak. Measured: press sneak -> 0x40100, stays set 60 frames after key-up, a second press clears it. Stock behaviour is press-to-toggle, so no SneakToggle option is needed.

## Death music (levels-2 item 5): findings, not done (2026-12-01)
- Music = DirectMusic segments in `Music/<region>/*.sgt`. HitmanDlc 0xfd07950 (`FUN_0fd07950(this, level)`) registers each
  level's segments on the music object (`[[sysi+0x38f5]+0x1c]` vfunc 0x10c(dir, file, level, mood id); vfunc 0x110(0) clears):
  China: Stealth 1, Fight 2, Scary 3, InsideHQ 6, Movie1 7, Movie2 8; Holland: Main 1, InsideShip 9, StripClub 10; Hungary:
  Main 1, Fight 2, Scary 3, Pool 0xc, Elevator 0xb; Columbia: Main 1, DarkJungle 3, Village 0xd; Romania: Main 1, Discovery 0xe,
  Fighting 2, Basement 3, Movie1 0xf, Movie2 0x10.
- Never referenced by name anywhere in HitmanDlc: `Romania/Mellow Fighting.sgt` (and `Main/Main.sgt` for the menu). It is the
  prime candidate for the cut track; not confirmed. Next: find where the mood id is switched (callers of the music object's
  mood setter) and what 47's death does there; then register the unused segment under a new id and set it on death.

- [x] Shop Silverballer SD preview (2026-12-01; `tools/rr_laptop_silverballer.py` apply_silenced, same feature
      silverballer_shop_model, `tests/test_laptop_silverballer.py --sd`, --stock FAIL): the (i) preview of the silenced pistol
      loaded the stock Beretta SD hires (`Weapons/Beretta92_Silenced_Hires/..01/BerettaSilencedHires`, one mesh, 1014 verts,
      long along y). Your in-game silenced import (mod/handmade C1_3: Items/GunBeretta92_Silenced/Beretta92Silenced 1128 verts +
      _Slide 329; the clean game has 41 + 20) now replaces it (frame + a cloned _Slide sibling; X = y, Y = z, Z = x, muzzle +y)
      with its 4 textures. Compared by screenshot: same silhouette (your silenced model follows the Beretta's body), the
      textures differ (mean diff 1.7 grey levels over the preview). NOT used: the hires glbs in source-art (3309 + 737 verts) -
      importing glb needs c47edit's ModelImporter (GUI); say if you want those instead of the in-game import.
      Still open: the SD sounds (reload / shoot / chamber from `sounds/`): not started.
      SD sounds, findings: weapon sounds are IMA-ADPCM RIFFs in the global `Repeat.WAV` (744 of them back to back) plus each
      level's `PackRepeat.WAV` (a small table of 'MCPW' + u32 entries). The gun's ReloadClipIn / ReloadChamber / Empty item
      states (ZGROUP ZGEOM_ItemState, e.g. Items/GunBeretta92_Silenced/Beretta92_Silenced_ReloadClipIn) carry a type-11 value
      (1110 clip in, 1112 chamber, 1098 empty click) that is probably the sound id - the loud Beretta uses the same ids, so
      the SD would need its own sounds added to the pack and its states re-pointed. The owner's files
      (`source-art/HiRes/Hardballer/Silenced Hardballer/sounds/converted/`: Silenced Shot, chamber, load, empty click,
      weak hammer) are already 22050 Hz mono (IMA ADPCM, WAV format 17) like the game's. Not done: the pack format and the id ->
      RIFF mapping are unconfirmed.
