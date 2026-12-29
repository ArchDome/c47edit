# Two keys for every action (owner 2026-12-29) - PLAN, nothing built
Owner: in the options' key list "you can bind up to 2 keys for any bind", natively or another way if that is easier.
## Why not the game's own way
Hitman.cfg may hold several mappings per action, but only the LAST one acts (measured: mouse_turn.rs head, keybinds.md). The four codes inside one mapping are a chord (all together), not a choice.
## Way: the second key presses the first one
The controller and Mouse 4 / 5 already work like this (pad_game.rs, mouse_turn.rs send the action's own key to the game). New file second_key.rs in the window hook, before every other key
reader: second key down / up -> the action's first key down / up, scan code and VK both, so stock actions and the mod's rows (VK statics) take the same road.
- Held keys count presses: with both held, the first key goes up only when the LAST one is let go. Focus lost, level load, menu open: let go of everything we hold.
- Not in text fields (names, cheats), not while a key is being captured, not in menus that use letters / arrows themselves.
- First key empty: the new key becomes the first one, no carrier needed.
- Key repeat, tap / hold rules (Tab, H, F1), sprint and crouch hold must feel the same: they see the first key.
- Code that reads the key STATE and not messages (GetAsyncKeyState: dual_reload.rs, jump.rs, playtest.rs, load_lock.rs, saves.rs, laptop.rs) must ask second_key too: list them, a static that finds new ones.
- Shared keys (B = drag / laptop carrier): a second key belongs to ONE action, but it presses a key that others may share. Actions with a shared first key get called directly instead; list them first.
- Mouse 4 / 5, middle button and the wheel may be a second key where the row takes them.
## Saved
[SecondKeys] in c47menu.ini, one line per action. Not in Hitman.cfg: a second mapping there would replace the first one, and without the mod the game stays as it was.
## The page
Two key columns in the game's own list: Key 1 | Key 2, an empty one shows "-". Click a column (or left / right with arrows and pad), press a key. Backspace clears that one only. A key that is
taken elsewhere: say where and swap out as today ("moved from Reload"). Load default resets both. The list is 400 wide: check long names (Left Alt, Page Down) beside long labels.
The Laptop has two rows today (I, F2): becomes one row with two keys. Hints and tips keep naming the first key.
Defaults: second keys empty, but Laptop F2; arrow keys as second walking keys = worth asking.
Test: walk, sprint, fire, crouch hold, tap / hold keys, both held and let go in either order, alt-tab while held, rebind in mission, restart keeps both, `--stock` red.
Controller buttons are not part of this (own page).
## Survey by A3 (01:59, code read at 23e3fc942, no game): medium to large
Shared first keys: 1 / 2 (turn / slots), B (laptop / drag), F12 (snapshot / overlay), Ctrl (crouch / MultipleSelection). Key state read directly: load_lock resend_held, crouch_release, e_release
(a second key held through a load would be let go), jump.rs, modern.rs (small). The sent key must not carry PAD_TAG. Decided: turn = scan code only, laptop = direct call, overlay keeps one key,
load_lock asks second_key; switch second_keys off until the owner has seen it.
