# Playtest 030 menus / HUD lane (branch worktree-agent-a160450144d1c0431)

Newest first.

## 2026-12-15
- **Shop rank markers** (markers.rs): the laptop shop (StateEquipment) has the level list's layout (12+ row checkboxes
  left of x 300), so the SA / BA markers drew there and vanished once the list scrolled. They are per-mission markers:
  the page is now recognised by its "Checkbutton_<item>" buttons and gets no markers (c47menu_markers[5] counts those
  frames). tests/test_shop_menu_fixes.py.
- **Shop "2x"** (dual_buy.rs): the box was made once at its row's first place, as a sibling of the checkbox; the
  long lists scroll by moving / hiding rows, so a box could sit over another row's name. db_follow (game thread,
  after each sync and every ~100 ms while the laptop is up via WM_DB_FOLLOW posted from db_tick) keeps each box on its
  checkbox's line and mirrors the checkbox's shown state (ZCHAROBJ vfunc 0x214(hide), in test_signatures).
  c47menu_dual_layout / c47menu_dual_moves for tests. At 800x600 in C1_2 / C1_4 (stock lists, no scroll) no box
  overlaps an engine text; the scroll case needs a laptop with new_silverballers + armory rows (not in the TEST build).
- **Inventory "2nd"**: rr_second_pistols.SUFFIX is empty; the second copies carry the first copy's name.
  tests/test_second_pistol_names.py (static).
- **Native row hover colours** (native_rows.rs nr_button_colours, used by native_rows / fov / pause_diff): ZBUTTON
  +0xd1 = 1 makes the button recolour its text children per state (HitmanDlc 0x0fd467c0: state 1 -> RGB float
  triple at +0xd2, 2/8 hover -> +0xde, 4 pressed -> +0xea, 0x10 -> +0xf6; floats 0..255, cf. 0x0fd26ea0). Stock SPK
  buttons have +0xd1 = 0 and switch child objects per state instead, so their +0xd2.. bytes are meaningless: copied
  into our rows they gave blue on hover and red after. Now: normal = the menu grey 0xa0b1b8, hover / pressed =
  darker grey 0x687074. The sets are R, G, B floats, and 0x488's u32 shows as 0x00rrggbb on screen (0xa0b1b8 =
  R 160 G 177 B 184 in the screenshots; the "0x00bbggrr" in ui-native.md is wrong for the colour as displayed).
  tests/test_native_subtitles.py checks the sets in memory: on the Sound page the engine's hover test never reaches
  our button (state +0xbc stays 0), so the hover colour itself was not seen in a headless run there.
- **Pointer start** (new mouse_start.rs, [Menu] PointerStart=1): the game's cursor (root +0xd6/+0xde) goes onto
  "Start game" (StateIntro ZBUTTON id 3) when the main menu shows and onto "Ok" (label text) when StateLoadGame
  opens; when the level list opens and the pointer wasn't moved, it gets its old place back so arrow-key flows
  (test_checkpoint.to_mission's 3 x Down) pick the same mission as before (headless: that place is (0, 0), the
  corner). tests/test_pointer_start.py.
- **HUD bars** (meter.rs hud_bar_slot, slowmo.rs): both bars vertical, side by side right of the SA circle (slot 0
  suspicion + its warning triangle above, slot 1 slow-mo + "SLOW-MO" above), filling bottom up, colours unchanged.
  c47menu_hud_bar_rects + c47menu_sus_preview (forces the suspicion bar at 60 %) for tests/test_hud_bars.py.
  At 640x480: suspicion (60,331)-(74,456), triangle (55,301)-(80,324), slow-mo (85,331)-(99,456), label above it.
  The debug stats column (rt_mini, debug mode only) still runs over them; the player HUD does not.
- **Silverballer models in menu previews**: not changed (see report). With new_silverballers = yes the new
  Silverballer / SD rows already get the owner's models in their (i) previews (rr_new_pistols.preview_zip via
  rr_laptop_silverballer, donor = preview_donor()); the stock Hardballer / Beretta rows keep the stock hi-res
  previews unless silverballer = yes + silverballer_shop_model. Side finding: build_mod.preview_donor() writes
  c47_sb_preview_donor.zip to tempfile.gettempdir() (C: drive) - should move to J:.
