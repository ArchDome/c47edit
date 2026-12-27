# Draw distance: [ and ], per level (branch draw-keys, 2026-12-25)

Owner: "lets bring back [ and ] keys adjusting draw distance. I think we should consider decreasing our default
distance, the framerate drops in big levels like C2_1 and C4_1 aren't worth it."

## What it does
- `[` less, `]` more: 50, 75, 100, 125, 150, 200, 250, 300, 400 percent of the level's own range. Held: about three steps a
  second. Live; the fog follows by itself. "Draw distance 150 %" on screen. A step stops at the ends.
- Kept per level at once: c47menu.ini `[DrawDistanceMine] C2_1=200`. That wins over the level's default. Stepping back to
  the default takes the line out again ("Draw distance 150 % (default)" on screen), so later defaults reach the player.
  The default is always one of the steps, also when it is a number like 175.
- The defaults: `[DrawDistance] C2_1=150`; a level without a line takes `[Menu] DrawDistance`. Scenes that are no level
  share the line `Other`. An update keeps the player's lines and brings new defaults.
- Not while the console, the laptop, a menu, an options screen, a text field or the save screen is up, nor in a cutscene:
  then the key goes to the game as before.
- Keys by position (the two right of P on any keyboard), rebindable in the game's own key list (actions RRDrawLess /
  RRDrawMore) and listed on "All mod keys". Nothing else in the mod or the game's default keys uses them.
- Switch `draw_distance_keys` in mod/features.ini ([Menu] DrawDistanceKeys). Off = no keys; the ini's numbers still count.

## The default numbers
One place: `DRAW_DEFAULT` (250) and `DRAW_LEVELS` in tools/build_mod.py; more levels are more lines there. C2_1, C2_2, C4_1,
C4_2 and C4_3 are 150, all others 250 (the other levels were measured 12-26). Measured 12-25 on a quiet PC, average fps at 100 / 150 / 200 / 250 percent (the owner's cap is 165):

| Level | 100 | 150 | 200 | 250 |
|---|---|---|---|---|
| C2_1 harbour | 283 | 190 | 133 | 96 |
| C4_1 jungle | 242 | 166 | 110 | 82 |
| C4_1 camp | 257 | 165 | 110 | 85 |
| C1_4 street | 269 | - | - | 184 |

## How (c47menu draw_dist.rs, dd_pure.rs)
- The gameplay camera "MouseConCam" has the range as a double at +0x186. Only that object is written, so cutscene
  cameras keep theirs.
- Before, the plugin remembered the last value it wrote and multiplied anything else. Now every value it writes carries a
  mark and the percent in the double's low 32 bits (under 0.02 cm on 60 m). The camera itself so says what the level's own
  range is: no step, F9, restart or copied camera can multiply twice, and 100 % writes the level's own number back
  bit for bit.
- fp_clamp (camera hook, game thread) applies it; the worker finds the camera, reads the level's percent, writes the ini.
- CameraHooks=0 still leaves the camera stock (no keys then either).

## Test
tools/tests/test_draw_distance_keys.py (three parts), unit tests of dd_pure.rs in test_plugin_units.py.
Results 12-26, all in the game: green in all three parts; red without the plugin and with DrawDistanceKeys=0. test_draw_distance,
test_h1w_draw_distance, test_keys_page and test_native_keys pass; test_key_presets passes (its reference picture is only in
the main checkout: compared there by hand). mutate.py's own baseline hit its 900 s limit (waiting for a game slot counts), so
it prints "NOT proven"; the red run itself is in its output.
"Camera01" follows the game camera's range in the stock engine too (`--copy`).
