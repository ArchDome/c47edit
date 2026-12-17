# RE: vanilla Shift+Esc instant restart ("QuitLevel") - 2026-12-09

Addresses at HitmanDlc base 0x0fcc0000 / system.dll base 0x0ffa0000.

## What it is
- It is not a raw key check but an engine **action**: HitmanDlc's level-control action table has
  `{"QuitLevel", "VK_ESCAPE+VK_SHIFT"}` (string 0xfee53f8, table entry near file offset 0x2253e4, next to
  Continue=VK_SPACE, SlowMotion=VK_SCROLL, ShowStatus/OptionsScreen, ShowMap=VK_M, ShowLaptop=VK_F2).
  The mod already knows it: window.rs swallows Esc while Shift is down since playtest 006 (FIXES.md ~l.329).
- Checked in **FUN_0fd06a70** (LevelControl per-frame update, vtable method; its map is "LevelControl", removed in
  0xfd06fc0): `actions = [sysi+0x37b1]; if (actions->vfunc 0x24("QuitLevel", 0))` (0x24 = "action pressed",
  system.dll 0xffa2380 -> 0xffa2430, reads the action's +0x1c state).
- QuitLevel branch (0xfd06a70, end of function):
  1. `name = [sysi+0x59]->vfunc 0x84()` (current scene name, e.g. `C1_HongKong\C1_2`; "" if none)
  2. `sprintf(buf, "%s_pre", name)` (fmt 0xfee57a4)
  3. `([sysi+0x59]->vfunc 0x2c())->vfunc 0x1c("strPreScene", buf)` (scene variable)
  4. `[sysi+0x59]->vfunc 0x90()` (pop the current scene)
  5. `[sysi+0x59]->vfunc 0x88(buf, 0, 0)` (push `<level>_Pre`)
- `<level>_Pre` = StatePreScene (0xfd3b600, Laptop/Source/StatePreScene.cpp): after its timer at +0x36 runs out it
  pops itself, maps strPreScene (`C1_HongKong\C1_2_Pre` -> `C1_HongKong\C1_2`, a hard-coded if-chain for all 14
  levels; "Invalid prescene" otherwise) and pushes the level ("Prescene push %s"). That is the same reload the
  laptop's restart OK and the death route use, minus the death screen and the laptop clicks.
- restart_probe.py crashed because it pushed the LEVEL directly (no `_pre` scene, no strPreScene) from a
  game_thread_call. The engine always goes through `_pre`.

## Other hard-coded debug keys seen on the way
- Same function: `sysi->0x40(0x53)` (S pressed) && `sysi->0x3c(0x11)` (Ctrl held) -> param_1[0x51]=6, +0x74=1,
  vfunc 0xbc() = the same end call the mission timeout uses (Ctrl+S = end mission, debug).
- Action tables (strings in HitmanDlc ~0x21f7e5, 0x230142, 0x234893): AllLevels=Ctrl+Shift+A, DemoLevels=Ctrl+Shift+D,
  RecordDemoN=Shift+N / PlayDemoN=N, CheatMove=Ctrl+F9, ToggleT1Display=Shift+F9, BackToLife=F, GetAll=Ctrl+Shift+G,
  Explode/InstantKill/DisplayName = Shift+F12/F11/F10 (R variants RShift), DisplayGrid/Cameras/Lights/Gates =
  Shift+F8..F5, ToggleShadows=Shift+F4, DisplaySounds=Shift+F3, ToggleTexture=T.

## Key-query slots (ZSysInterface vtable 0xffd35d8, system.dll)
- Per-VK table at sysi+0xab1, 15 bytes per VK (256 entries); a second 0x200-entry table at sysi+0x19b1 feeds the
  action manager (0xffa1e80 copies byte +0x19b7+idx*15 into each action's key state).
- +0x3c (0xffacc50) returns byte +6 of the entry, +0x40 (0xffaccb0) byte +5, +0x44 (0xffacd10) byte +4 - each
  latched and cleared on read when its flag byte is set; all three return 0 while game speed (sysi+0xa75) is 0.
  +0x4c (0xffacd90) = +0x3c without the pause check. +0x48 (0xffacd70) = raw GetAsyncKeyState(vk) & 0x8000.
- Codes are VK (0x10 Shift, 0x11 Ctrl, 0x25-0x28 arrows). Usage (Ctrl+S above, arrows) says +0x3c = held,
  +0x40 = pressed this frame (not verified at runtime).
- The table and the actions are fed by window messages (WM_KEYDOWN/UP); the mod's window.rs swallowing Esc
  disables QuitLevel, which confirms the message route.

## How the mod can trigger it
- Simplest and identical to vanilla: from the game thread (our subclassed window proc / a posted private message),
  call the ORIGINAL proc with WM_KEYDOWN VK_SHIFT, WM_KEYDOWN VK_ESCAPE, then the two WM_KEYUPs (the swallow in
  window.rs must let these through). The action fires at the next LevelControl update, inside the engine's own frame.
- Calling the 5-step sequence ourselves is fine only from the same place (inside a scene update), e.g. a hook on
  LevelControl's update; from an arbitrary point mid-frame the pop/push risks the crash restart_probe saw.
- Only valid in a mission scene whose name has a `_Pre` entry in StatePreScene's list.

## Runtime check (2026-12-09, tools/scratch/shift_esc_probe.py, vanilla, no plugins)
Menu route to C1_1, power-button click, walk, then key_down Shift + press Esc (posted messages + keytab).
Scene log within the next 0.25 s of game time / 0.5 s wall: `Pop Scene`, `Push Scene C1_HongKong\C1_1_pre`,
`Prescene push C1_HongKong\C1_1`, `Pop Scene`, `Push Scene C1_HongKong\C1_1`, `Push Scene C1_Hongkong\C1_1_Laptop`,
(C1_1 also its arrival cut scene). Game time restarts at 0. So it is a full level reload that lands on the
briefing laptop again (the level pushes its laptop) - it skips the death screen (~20 s) and the laptop's
"restart?" box, not the briefing. Our AutoBriefing / power press is still needed after it.
Note: the posted keys reach it (message route), so headless key_down("run") + press("esc") is a working test input.
