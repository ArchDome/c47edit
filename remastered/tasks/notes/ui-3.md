# ui-3 (playtest 006 owner notes, second batch) - branch `ui-3`

One commit per item. Tests: `tools/tests/test_<name>.py`.

1. **Right mouse drops the dragged body again** - `plugins/c47menu/src/keys.rs` `drag_rmb`: while 47 drags a body the right
   mouse button no longer vanishes (playtest 005 "B only"); its down counts as a DragKey press (`c47menu_keys[0]`, c47turn
   toggles the drag) and does not open the context menu. Outside dragging the right button is stock. The wheel-only context
   menu is untouched. Test: `test_action_keys` (D: after a right click the body is let go; `c47menu_drag_rmb` counts them).
2. **Q = Holster, nothing dropped** - the stock Q is the EmptyHands action (it drops what is in his hands). The window hook
   (`window.rs`) now takes the key Hitman.cfg maps to EmptyHands (`items.rs holster_init`, read once at start, so a rebind
   made in the game's own options counts from the next start) and runs the item menu's own `InvNothing` row through the
   quick-key machinery (a hidden 9th slot `QI_HOLSTER`, pattern "InvNothing", always clicks - `QuickTake` does not matter).
   The pad's Y posts the same scan code, so it holsters too. Test: `test_holster_key` (weapon in hand -> Q -> hands empty,
   weapon still in the inventory).
3. **Death screen prompts** - `overlay.rs ov_draw_prompt`: a message with `|` between lines is drawn 1.35x, white with a thick
   black outline (8 black copies around it), one line under the other. `saves.rs death_prepare` / `death.rs dh_text` now
   say "Enter = respawn at the latest save (n left)" / "Backspace = give up" (controller: "A" / "B", chosen by `PAD_USED`
   = the pad was touched since the last key or click, `input.rs`). Enter / Backspace are fixed actions (not rebindable in
   the game), so the names do not follow rebinds. Test: `test_death_prompt` (dark outline pixels in the screenshot; needs
   a real route into C1_2, same as test_death_wait).
4. **"Esc to skip" in cutscenes** - new `skip_hint.rs`: a stub on the cut sequence's per-frame update (vtable slot
   0xfecb7b0 -> 0xfe13820, [this+0x7c] != 0 = running) counts frames; any key / mouse button / pad button while the count
   moves shows "Esc to skip" for 4 s (key name from Hitman.cfg `DropCutSequence`, "Esc / Start" with the pad). Esc itself is
   unchanged (engine's DropCutSequence; MustFinish levels are fixed by rr_skip_cutscene.py). Videos (intro / FMV) are not
   covered - they are not cut sequences. Test: `test_skip_prompt` (the C1_4 CIA-agent sequence of `test_skip_smith_cutscene`).
5. **First launch resolution** - done in the installer (`tools/installer/c47rr_install.py first_launch_resolution`), the only
   place that knows the player's desktop and runs once: on the first install (no `_RemasteredRestored_backup` yet) the
   desktop size (DPI-aware `GetSystemMetrics`) goes to `scripts\h47.ini` Width/Height when the widescreen fix is there (Hitman.ini
   then keeps a stock 4:3 `Resolution` - a wide one there made the next start fail, see c47gfx notes), else to Hitman.ini
   `Resolution WxH` (c47gfx lists every display size). Later installs and sizes picked in Options > Graphics are never
   touched (the note file `_RemasteredRestored_resolution.txt` also blocks a second call); uninstall puts the old
   values back. Existing installs (backup folder present) are left alone. Test: `test_first_resolution` (no game).
   Not run: `installer/test_install_cli.py` (needs a packaged exe; Hitman.ini is not part of `build/release`, as with max_graphics).
