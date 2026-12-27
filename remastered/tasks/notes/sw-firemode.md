# sw-firemode (swarm 2026-12-22): Q34 fire mode in the weapon name, Q31 binoculars "m" off

Newest first.

## Evidence (2026-12-22 19:00-19:20)
- run_all fire_mode_label bino_distance: bino_distance PASS (with BinoDistance=1 in its own ini); fire_mode_label's
  text checks all ok, its first picture check (pixel diff at the old label place) FAILED on recoil camera tilt - the
  check was wrong, replaced by a near-white count there (0 / 0 / 0 on the new build).
- Change undone (main's c47menu.asi copied in for one direct run): FAIL - box text "(not a ZCHAROBJ)", name line not
  longer (35 / 31 / 52 lit), near-white at the old label place 227 / 407 / 227. The new build: 86 / 129 / 103 lit.
- mutate.py fire_mode_label: baseline PASS (51 s), FireModeLabel=0 red (verdict) - "proven".
- Unproven: names longer than "UZI"/"MP5" with " (semi-auto)" may overflow the box (the box is ~120 layout px wide
  and the game's font is upper case); other auto guns (M60, AK, M16) not looked at; HUD sizes other than 1 not shot.

## Q31 - binoculars "M" marker off (efb3219)
- The "M" the owner saw is bino_dist.rs's small "m" drawn after the stock "DIST." number. It sits at a fixed spot
  (BD_X 0.687 / BD_Y 0.331 of the window) while the stock number's width and the haze view vary, so it lands off the
  number (041 snapshot 003: not next to "025,9" at 2560x1440).
- Owner (041): low priority, disable. Done as a default, not a removal: `[Menu] BinoDistance=0` in build_mod.py and
  the plugin's own default (lib.rs ini_int ..., 0; BD_ON starts 0). 1 turns it back on (the ray and the export
  c47menu_bino_dist only run when it is on).
- test_bino_distance tests the feature when on: it now writes BinoDistance=1 into its private ini (test_scope_zoom's
  plugin copy). Nothing tests "off by default" beyond the ini default itself.

## Q34 - the fire mode in the weapon's own name
- Probe (scratch probe_wbox.py, C1_2 giveall, UZI in hand): the HUD weapon box is the ZWindows group "ActiveGroup"
  (parent "NEWWeaponDisplay"). It has one ZBUTTON (vtable 0xfeb8be8) per inventory item, named after the item
  ("SubHKMP5", "GunBeretta92", "InvNothing" = Holster, "InvCancel"), each with an "InventoryFrame" and a ZCHAROBJ
  "ZTEXT" (vtable 0xfeb4b48) whose text pointer (+0x10b) is the display name ("UZI", "MP5", "Beretta 92SD").
  HitmanDlc 0xfd163b0 shows the button of the item in hand and hides the others; the shown one has +0x3c & 0x100000.
  The ZTEXT text is set through vfunc 0x4e0 (copies the string, tasks/notes/ui-native.md).
- Change (firemode.rs): the drawn "(auto)" / "(semi-auto)" label above the weapon box is gone. With an auto-capable gun
  in hand (Operation 2/3) the shown ZTEXT gets "<name> (auto)" / "<name> (semi-auto)" via its own SetText, only when
  the text differs (X, a new gun, the game resetting it). The previous one gets its own name back when another item
  comes into the box or a non-auto item is in hand. The game draws it in its own font (it shows as "UZI (SEMI-AUTO)").
  ini key unchanged: `[Menu] FireModeLabel=1` (0 = the stock name only). The click on X is unchanged.
- Find: one object-table scan for the shown ZTEXT, at most every 8 frames while it isn't found. It was 250 ms of real
  time first; in lockstep 60 frames ran inside one wait and the probe saw a plain "UZI" in auto.
- Test: test_fire_mode_label rewritten: shots (auto / semi / auto), the game's own text read from the object the plugin
  names (checked on its own: ZCHAROBJ, shown button, ActiveGroup in NEWWeaponDisplay), the picture (the name line has
  more lit pixels in semi-auto; the old label's place doesn't change), and the click.
