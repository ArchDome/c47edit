# ui-native - building our screens from the game's own GUI objects (research spike, branch `ui-native`)

Newest first. Addresses are HitmanDlc at its preferred base 0x0fcc0000. Owner's direction: build screens from the engine's
GUI objects instead of drawing an OpenGL overlay on top. Result: **it works** - new engine text and new clickable engine
buttons can be made at runtime on a stock screen, with the game's own font, pointer, hover and click routing.

## 2026-12-06 - playtest 015 items 2-5 (camera text, HUD F4, pause difficulty, field of view)
- **Pause menu difficulty** (pause_diff.rs): Esc in a mission = the Options hub (OptionsScreen, state class vt
  0xfeb5c6c, window StateMainMenu; the main menu's hub lacks the "Exit to main menu" button, id 6). Its buttons are
  made AFTER Activate (+0x84) returns: build from a WM_CK posted by the worker until they exist. Handler +0x94
  (switch on ids 1..8). Profile: vfunc 0x54 = Save() (writer 0x5c(1)); Hitman.sav is encrypted (read back with the
  game's loader).
- **Field of view** (fov.rs): Camera01 (ZCAMERA vt 0xfebd728) +0x16e = horizontal angle (rad), turned into the
  frustum by both renderers. A camera rig re-sets it every frame through vfunc 0x37c SetFov(double deg) (0xfd50520):
  hook that slot and scale. Level angles differ (C1_4 / C2_1 67.4, C3_1 60): the setting is a %.
- **A native slider, not yet:** the Graphics page's scene keeps the cut ZSlider "SliderLOD" parked under a second,
  unused StateDisplay. Window vfunc **0x43c AttachChild(child, 0, 1)** (what the factory calls) moves it into the
  page; ZSlider +0x294 (0xfd4c1c0) init finds knob (+0x11f, a ZBUTTON child) and track (+0x123, a ZWINOBJ
  "BackGround"); +0x107 = positions - 1; 0x4f4 get / 0x4f8(idx, 1) set. It works as a control but does NOT draw:
  its pictures never got a texture (+0xd4 = 0, +0xe8 = 0 vs the page's own; copying those fields, flags 0x80000,
  depth 0x438, re-show: no change). Next step for a real slider: find what binds a ZWINOBJ's texture when a scene
  part is shown (or load the picture the way ZWINOBJ's ctor / scene loader does). Until then FOV is a click row.
- Window vfuncs found: 0x43c AttachChild, 0x440 DetachChild, 0x438 set depth, 0x214(1/0) hide / show,
  0x220(flags, 0) propagate flags. Graphics page = StateConfigDisplay vt 0xfeb5b88 (+0x84 Activate 0xfd2aef0,
  +0x94 buttons 0xfd2afd0; c47gfx hooks 0xe0 / 0xdc / 0xd4 / 0xd8 / 0x90).

## 2026-12-05 (3) - playtest 015: version text missing after Options (fixed)
- Cause: back from Options the game pops OptionsScreen.zip and loads Intro.zip again, but the Intro state object
  (C++, lives on) gets **no new StartState** (slot 0x58), so nothing built the text in the new StateIntro window. Owner
  snapshot 006 was taken right after Options -> back. Renderer had nothing to do with it.
- Fix: also hook Intro's Activate (vtable 0xfeb5044 slot 0x84 = 0xfd21400, thiscall(show), ret 4; StartState ends
  with this->0x84(1); called again on the return). The window is now taken from the state itself ([this+8] =
  its StateIntro window, the scene being shown), falling back to the object-table scan.
- Test: test_native_version_text now also goes Enter -> profile list -> Esc (hidden, then shown again) and
  Right x3 + Enter (Options) -> Esc: a second object in the new window, all object checks again, and text pixels in
  the label's grey (110..235; the white engine debug-stats line also crosses the bottom band in test installs).
  PASS at 640x480 and 2560x1440; the old plugin stays at 1 object after Options (probe). test_signatures has the
  Activate row. Not covered by a test: leaving a mission to the main menu (same Intro.zip push) - a playtest step.

## 2026-12-05 (2) - version text ON by default (owner approved the native UI lane; item 1)
- `[Menu] NativeVersionText=1` is the default now (plugin default and build_mod's c47menu.ini; 0 = off).
- **The version lives in ONE place: `mod/VERSION`** (one line, now `0.14`). build_mod writes
  `VersionText=Remastered and Restored v<VERSION>` into c47menu.ini (placeholder `@VERSION@` in the ini block, replaced
  after the file is written). Bump that file for a new build (make_playtest / ship could bump it automatically).
  Without the file: "Remastered and Restored".
- Placement: bottom left of the main-menu page, box (12,462)-(234,476) in 640x480 layout units, menu font
  NewTimesRomanItalic18 and the stock label colour. The widescreen fix keeps the menu a 640x480 page centred on the
  screen (black around it), so on wide screens the text sits at the bottom left of that page, on its dark band, not in
  the screen corner. test_native_version_text, all PASS: 640x480 (4:3), `--res 1920x1080`, `--res 2560x1440` (h1w
  with h47.ini Width/Height). Each run checks one object, our text, shown, inside the page, overlapping no stock button,
  text pixels in the box, and gone on the next page (Enter -> profile list: hidden, 0 pixels). `--stock` FAILS (0 pixels).
- Only on the main menu: the object is a child of StateIntro (Intro.zip scene), made only from Intro's StartState. Other
  pages hide it with StateIntro, and missions are other scenes (the Intro scene is popped). Nothing else draws a version
  text: no overlay/c47hud/c47gfx code (grep). The stock "b192" build label (top right) is the game's own.
- **Owner playtest step: check the main menu under Direct3D** (RenderD3D: the text must show bottom left like under
  OpenGL), and at the owner's own resolution.

## 2026-12-05 - findings

### Proof (headless, muted, hidden desktop)
- **Prototype, `[Menu] NativeVersionText=1` (default 0; text = `[Menu] VersionText=`, default "Remastered and Restored"):**
  `plugins/c47menu/src/native_ui.rs`. The main menu shows the text bottom left as a real ZCHAROBJ made through the
  engine's window factory, in the menu's own font. Test `tools/tests/test_native_version_text.py`: the object is a
  ZCHAROBJ "RRVersion", a child of StateIntro, with our text, a font and the shown flag; 544 text pixels in the bottom-left
  band (stock: 0, `--stock` FAILS as expected). Screenshot: `tools/test-results/native_version_text.png`.
  With the switch off nothing is hooked (nv_init returns before touching the vtable).
- **New button (scratch `scratch_un/button_probe.py`, remote calls, no shipped code):** a new ZBUTTON + ZTEXT label
  "Saves (native)" on the main menu, command id 6, clicked with the harness pointer -> the stock Intro handler opened
  the Credits page. No hook: the stock pointer, hover colours and hit test all worked, and the button sized itself from
  its label (half 53 x 10). Not done in that probe: keyboard (arrows) on it, and a NEW command id caught by our own
  handler hook.
- Quirk: "(" and ")" were missing in the button label (rendered "Saves  native") but showed in the version text. Both
  used a NewTimesRomanItalic18 object, but two different ones (the test took the font found by name; the probe took the
  Start button's). Check glyph coverage per ZTTFONT object before using punctuation.

### 1. How a stock screen is built
- **Data, not C++ layout.** Each menu is a scene = a level-style pack: `Intro.zip` (main menu, profile list, level list,
  new game, credits, all in one scene), `OptionsScreen.zip` (options), `AllLevels/LaptopMain.zip`, `C*_*_Laptop.zip`.
  Each holds `Pack.SPK` (the object tree with its properties) and `Bitmaps/Fonts/*.ttf`. A C++ class gives each state its behaviour
  (`Z:\Hitman\Laptop\Source\Intro.cpp`, `StateNewGame`, `StateEquipment`, `StateLocation`, `StateExit`, ...).
- **Scene stack** = ZSysInterface+0x59 (the scene manager): vfunc 0x88(zip, 0, 0) push, 0x90 pop, 0x120 count, 0x2c
  global store, 0x30 scene database (0x9c(name, &ref) resolves `rWindows`, `rStateController`, `rMusicControl`), 0xe0
  class lookup by name (used by the factory below). Example: Options = 0x90 pop, then 0x88("OptionsScreen.zip"), with
  store `sConfigPushScene = "Intro.zip"` so that leaving Options rebuilds the main menu (Intro 0x0fd214b0 case 2).
- **Tree at the main menu** (`scratch_un/tree_probe.py`, dump `scratch_un/tree_main.txt`):
  ZWindows root (vt 0xfeb86e8, keeps the cursor doubles at +0xd6/+0xde) -> StateController (vt 0xfeb5e38) -> one window per
  state (vt 0xfeb41c8): StateIntro (the main menu page), StateMain (the background picture), StateSelectLevel,
  StateLoadGame (profiles), StateNewGame, StateCredits, StateOverlay (MouseGroup -> MousePointer_03), StateExit, StateGfx.
  StateIntro holds 4 ZBUTTONs (vt 0xfeb8be8) at y 400 with command ids at +0xb4 (Credits 6, Start game 3, Options 2,
  Quit 1). Each has a ZCHAROBJ child "ZTEXT" (vt 0xfeb4b48). StateIntro also holds the build label "b192" (ZCHAROBJ at
  630,40). Other classes seen: slider 0xfebbab0 (+ SlideButton), ScrollList 0xfebb4a4, EditControl 0xfeb340c, frames
  0xfebab24, pictures/pointers 0xfeb3ce0 (also full-screen images such as MainScreen_01), ZTTFONT 0xfebbfcc
  ("NewTimesRomanItalic18", "...20"), cameras 0xfebd728.
- **Object fields** (menu.rs already uses these): +0x08/+0x0c position relative to the parent (640x480 layout units; the
  widescreen fix centres the page), +0x20/+0x24 half size, +0x34 name, +0x3c flags (0x100000 shown, 0x80000 set on
  runtime-made objects), +0x44 parent. ZCHAROBJ: +0x10b text, +0x20f font, +0xb7 colour (0x00bbggrr, menu labels
  0xa0b1b8). ZBUTTON: +0xb4 command id (vfunc 0x4c4 returns it), +0xd1..+0xf5 its colour sets.
- **State logic objects** (C++, not in the window tree): StateBase init (0x0fd26450) stores its window at +8, resolves
  `rWindows` (+0xe) and `rStateController` (+0x16) and registers itself with controller vfunc 0x498. The controller
  keeps them in a list at +0xb1. 0x494(name) finds one by its window's name, 0x4a0(state) switches (old ->0x88 end,
  history +0xbf, new ->0x84(1)), and **0x49c(name) = find + switch**. The current state is at +0xc3 and the overlay
  state at +0xc7. Intro = vtable 0xfeb5044: +0x58 StartState (0x0fd21780), +0x5c EndState, +0x94 button handler
  (0x0fd214b0, switch on button->0x4c4()), +0x98 key handler (0x0fd26870 base; Intro's 0x0fd21600: Enter ->
  StateLoadGame).
- **Clicks:** the root's hover test (0xfd45550) finds the button. The path from there to the message is not traced;
  StateBase::OnMessage (0x0fd26720) dispatches it (message id 0x80000000, event struct at +0x28). Event 0x80000001 = button pressed -> state->0x94(button, arg) (also forwarded to the
  controller's overlay state). 0x80000003 -> 0x98 (keys). 0x80000004 -> 0x9c. 0x80000005 -> 0x90. The controller's 0x94
  (0x0fd2df60) forwards to the current and the overlay state.
- **Dialogs:** a state can open the engine's own message box: window(+0x3f/+0x3b)->vfunc 0xdc(parent, x, y, text, 4,
  5, ...) (Intro case 1 "Confirm" on Quit). Close it with box->0x368(1). Not explored further.

### 2. Creating objects at runtime
- **Factory:** `window->vfunc 0x444(name, class, 0)` = 0x0fd6c5f0 (ret 0xc) on every window class (ZWindows root, state
  windows 0xfeb41c8, ZBUTTON). It asks the scene manager for the class by name (0xe0), creates an instance (class info
  +4), attaches it (this->0x43c(child, name, 1)) and returns it. **Careful: on geometry classes (ZCHAROBJ 0xfeb4b48,
  MousePointer) slot 0x444 is a different 4-argument function (0x0fd8b790, ret 0x10).** Check the slot before calling.
  The game uses this itself: StateBase helpers 0x0fd26d10 (text), 0x0fd26d90 (line), 0x0fd26ea0 (button + label), and the
  mission HUD helper 0x0fd13930 (stdcall, 8 args: parent, text key, colour, font, x, y, z, -) for the OSD headers.
- **Text (ZCHAROBJ)**, as in 0x0fd13930 / native_ui.rs: `0x294()`, `+0x3c |= 0x80000`, `0x25c(1,0,0,0)`,
  `0x4d4(font,0,0)` (0x4d0(font,n,0) = font + n spaces), `0x4e0(text,0)` raw text (copied), `0x4e4(section,key,0)`
  localised text through Locale (ZSysInterface+0x3905, the RR* keys that build_mod already adds for c47gfx work here),
  `0x14c(&[x,y,z])` position, `0x488(colour)`, `0x47c(flags,alpha)` per-glyph colour/alpha (the HUD passes 0x12,0xff;
  "b192" is right-aligned, so alignment probably sits there: not decoded). All arg counts are in test_signatures.
- **Button:** `win->0x444("Button","ZBUTTON",0)`, then a label `button->0x444("ZTEXT","ZCHAROBJ",0)` set up as above
  plus label->0x4c0(1). Copy the colour sets +0xd1..+0xf5 from a stock button (or write them as 0x0fd26ea0 does),
  button->0x25c(1,0,0,0), flag 0x80000, button->0x4c0(0), the command id at +0xb4, then 0x14c position. The size
  follows the label.
- **Fonts:** take an existing ZTTFONT object (by name in the object table, or a stock label's +0x20f). Loading a new
  TTF (ZTTFont.cpp) was not explored. The fonts come from the scene's zip.
- **A new state (page) on an existing controller: plausible, not built.** A window: controller->0x444("StateRR...",
  <state window class>, 0); state windows are class vt 0xfeb41c8, whose class NAME is still to find (class info near
  0xfeb5e20 / the factory's 0xe0 table). Logic: a StateBase-shaped object with our own vtable (copy StateBase's and
  override 0x84/0x88/0x94/0x98), registered with controller->0x498(obj) and switched with 0x49c(name). The hard part is
  that StateBase's init expects to be built from the SPK. Next step: find the StateBase ctor/vtable and call its init with
  our window.
- **A whole new scene: possible only as data.** 0x88 pushes a .zip whose Pack.SPK we would have to author (the SPK
  format is not known here; no tool). Cheaper: add a page (state) to the existing Intro / laptop / options scenes as above.

### 3. Which overlay features could move to native objects
| Feature (today) | Native route | Gain / cost |
|---|---|---|
| options.rs extra rows (Subtitles, HUD size/mode, Centre dot, Item keys panel) | ZBUTTON + ZTEXT rows in the Options scene's state windows. Values change through 0x4e0. Hook the screen state's +0x94 for our command ids | D3D works; the game's pointer, hover and arrows for free (menu.rs nav already walks ZBUTTONs); no `gl_arrow` workaround (ui-4 item 4); the widescreen centring for free. The biggest win, and the biggest module (1034 lines) |
| newgame.rs rules panel + Permadeath line | ZCHAROBJ lines under StateNewGame (re-texted when SliderDifficulty moves) + a ZBUTTON for Permadeath | small, low risk; a good second step |
| saves screen (saves.rs `sv_swap`) | a new state window with a ScrollList (0xfebb4a4, as StateLoadGame / StateSelectLevel use) or a column of buttons | needs the "new state" work above; the largest step |
| death prompts (`ov_draw_prompt`), skip_hint.rs, overlay.rs messages (mission) | ZCHAROBJ under the mission's ZWindows (`rWindows`) with IngameDisplay's font (its +0x184 = param_1[0x61]), exactly like the OSD headers (0x0fd13930) | D3D works. Lost: the thick black outline (engine text has colour + alpha only) and any size scaling. Needs a mission-time trigger on the game thread (not SwapBuffers) |
| loadscreen.rs curtain (black + spinning pistol) | none: it covers frames that have no scene/GUI; procedural geometry | stays an overlay (under D3D: needs its own path) |
Common gains: renderer-independent (the engine draws them, so D3D too: **not verified**, the tests run OpenGL),
nothing drawn over the pointer, the menu's own font and centring, localisable through the RR* locale keys.
Common costs: the trigger must run on the game thread (vtable hooks such as Intro +0x58, not the SwapBuffers hook),
objects die with their scene and must be re-made on every push (native_ui.rs keys "already made" on the window),
and layout uses fixed 640x480 coordinates.

### 4. Recommended plan for the UI lane (one component at a time, each with a gate)
1. **Native version text** (this prototype) -> default on after the owner looks at it; drop any overlay version text.
2. **New-game rules panel** native (texts + Permadeath button; hook StateNewGame's +0x94 for a new command id;
   gate: test_newgame + the controller navigation tests).
3. **Options rows** native, screen by screen (Sound first: one checkbox-style row), replacing options.rs drawing;
   gate: test_options_pages / test_options_pointer / test_options_pad, and an owner check under D3D.
4. **In-mission texts** (death prompt, skip hint, messages) as engine text, with a way to keep them readable (dark
   backing picture or the stock OSD colours).
5. **Saves screen as a new state** after the "new state" RE step (StateBase ctor/init with our own window).
Open RE items: the state-window class name; StateBase ctor; text alignment flags (0x47c); glyph coverage per font;
the keyboard path onto a runtime button (menu.rs should find it, since it walks ZBUTTONs); D3D check by the owner.

### Files
- `plugins/c47menu/src/native_ui.rs` (new), `lib.rs` (mod + `nv_init`), `tools/build_mod.py` (`NativeVersionText=0`
  + comment), `tools/tests/test_native_version_text.py` (new), `tools/tests/test_signatures.py` (+8 rows, PASS).
- Scratch (not in git): `scratch_un/` - dasm.py, vt.py, xref.py, vtstart.py (capstone/pefile on the clean install),
  tree_probe.py + tree_main.txt (live tree dump), button_probe.py (+ before/after screenshots).

Owner decision 2026-12-05: the version text stays at the bottom-left corner of the centred 640x480 menu page (not the screen corner).
