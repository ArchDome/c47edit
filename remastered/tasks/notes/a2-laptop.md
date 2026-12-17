# a2-laptop (playtest 021 laptop items)

2026-12-10.

## Map: "Pan not picked, wheel doesn't zoom - all three ways in" (owner, mouse)
- Not reproducible here: menu route, laptop scene paged, opened straight on the map (map key route); with the owner's
  021 ini files, plugins in the ASI loader's order, with / without the widescreen fix: hand picked, wheel zooms
  (tools/tests/test_map_hand.py, test_map_zoom --level C1_4). Owner's F12 snapshots: c47menu_state 0x1D3FFFF since 013.
- Added a playtest-log trail (PlaytestDebug=1): "map" events in Feedback\session_*.jsonl (laptop.rs map_diag /
  map_wheel_diag). Read them after playtest 022.
- The map now takes the wheel before the scope zoom (the scope's "recent" clock is game time, frozen on the laptop).
- Harness notes: laptop_up() is 0 when the laptop scene is loaded directly (map_up() never true there): use the menu
  route for anything that needs map_up. With C47_WIDE=1 the menu route stalls on the greeting page (Enter does nothing).

## Controller on the map (owner: "right stick pans, triggers zoom, clear glyphs")
- laptop.rs map_pad: right stick / triggers set the map page's own key bits ([StateLocation+0x9e]: Up 1, Down 2,
  Left 4, Right 8, PageUp 0x10 zoom in, PageDown 0x20 zoom out - KeyDown 0x0fd38410's jump table) and clear only
  theirs. RT zooms in, LT out. Panning needs some zoom (fully out the pan is clamped).
- map_pad_draw: with a pad connected, "RS" next to the hand and "LT RT" next to the magnifier (PlayStation style:
  "R3 stick", "L2 R2"). Screenshot: tasks/notes/a2-laptop/map_pad_labels.png (local).
- Test: tools/tests/test_map_pad.py PASS x2, --stock FAIL.

## Mercers digits "a fitting black, not grey"
- The counter font (ZFONT LiquidCrystal01-26: white glyphs, shape in the palette alpha) renders black in every
  harness shot (640x480, 1280x720 widescreen + c47gfx). Recolouring it to the label's ink changed nothing visible:
  reverted. Needs the owner's 1440p F12 of the laptop.

## Purple fade pixels
- No purple in any laptop picture or harness shot; harness renders at most 1600x960. Needs the owner's F12.
