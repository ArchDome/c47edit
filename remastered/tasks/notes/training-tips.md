# Training tips (C0_1) - for the owner to review and edit

Feature `training_tips` (mod/features.ini, on; C0_1 only). Built by `tools/rr_training_tips.py`, which **reads the
table below at build time**: edit a text here, rebuild, done. Keep each text on one line, no `|` and no `<` `&`
characters; ASCII is safest (the game's font). The "pad" text is used when the controller was the last input device
(scene int `RR_InputPad`, set by c47menu; empty = the keyboard text also for the pad).

How they show: after the trainer has finished his lines for a room (or for a picked-up item), the tips for that room /
item come up one after the other in the HUD info box (the game's own info messages, `DisplayInfo`, shown by one of
the training dummies - the trainer's subtitle line cannot show a line without a voice), each "secs" apart. The info
box's own display time is the engine's; very long texts may be cut (check in game). Each tip shows once per profile: c47menu remembers it in c47menu.ini `[TrainingTips]` (delete the
section to see them again); without c47menu they show once per visit of the level.

Triggers: `room:<check box name>` = 47 enters that area (the trainer's own room names); `item:<name>[,<name>]` = 47
picks up one of those items (first time); several triggers with `;` (whichever comes first; the tip still shows once).
The dual-wield tip fires in the pistol course (the three pistols lie on its table) or on the first pistol picked up.

Key names follow the mod's defaults (stock: lean Z / C, drag B, take clothes T; mod: c47menu.ini [Menu] keys). A
rebound key is NOT followed yet (the texts are fixed; hints.rs rewrites only short context-menu texts).
Pad names follow the controller branch defaults (`[ControllerMap]`, tasks/notes/re-controller.md on `controller`):
Fire RT, Sneak LT, Action A, Reload X, Holster Y, Drop B, items LB / RB, quick items D-pad left / up / right
(slots 1 / 2 / 5), Map D-pad down, View R3, Menu Start, Laptop Back, Drag L3. The pad has no lean, camera-key or save
buttons: those tips name the keyboard keys.

**Owner: please check** the lines marked (?) in the notes column.

| id | trigger | secs | keyboard text | pad text | notes |
|---|---|---|---|---|---|
| Camera | room:C5-2_HitmanCell | 8 | Tip: F1 switches to first person, F2 cycles the camera modes, V changes the camera distance and H swaps the shoulder. | Tip: R3 changes the view. On the keyboard: F1 first person, F2 camera modes, V camera distance, H shoulder. | after the wake-up lines |
| Saves | room:C5-2_HitmanCell | 6 | Tip: F5 saves your game, F9 loads the last save and F6 opens the save menu. | Tip: saving is on the keyboard - F5 save, F9 load, F6 save menu. Start opens the game menu. | difficulty limits saves (?) |
| Clothes | room:C5-2_ShowerRoom | 7 | Tip: pick up clothes to wear them. On a body, T takes its clothes and B drags it out of sight. | Tip: pick up clothes to wear them. On a body, L3 drags it; Take clothes is in the context menu (hold A). | |
| Context | room:C5-2_ShowerRoom | 8 | Tip: hold E for everything you can do with what is in front of you (or the right mouse button); the mouse wheel picks, let go of E to choose. | Tip: hold A for everything you can do with what is in front of you; let go to choose. | pad hold-A path (?) |
| Lean | room:C5-2_Corridor-101_Enter | 9 | Tip: hold Z or C to lean left or right and peek round a corner. Tap the key, then press it again and hold: 47 steps out of cover and aims. | Tip: leaning is on the keyboard - hold Z or C to peek round a corner; tap, then press again and hold to step out of cover and aim. | from tasks/notes/re-lean.md (re-weapons): stock LeanOut*Shoot = DoubleTap of the lean key; window not measured (?) |
| Sneak | room:C5-2_ObstacleCourse_Enter | 6 | Tip: hold Ctrl to crouch and sneak - slower, but guards hear you far less. | Tip: hold LT to sneak - slower, but guards hear you far less. | |
| Items | item:CloseCombatKnifePentagon,CloseCombatPianoWire | 9 | Tip: the number keys pick items by kind: 1 wire and knives, 2 pistols, 3 SMGs, 4 shotguns, 5 rifles, 6 sniper rifles. The mouse wheel steps through everything you carry. | Tip: LB and RB step through your items. The D-pad holds quick items: left wire and knives, up pistols, right rifles. | |
| DualWield | room:C5-2_PistolCourse; item:GunHardBaller,GunBeretta92,GunDeserteagle | 8 | Tip: two pistols can be fired at once. Pick one, then select the second in the item menu with Tab - dual wield. | Tip: two pistols can be fired at once: select the second one with Tab on the keyboard (no pad button yet). | pad way once the wheel is merged (?) |
| Drag | room:C5-2_CloseCombatCourse | 6 | Tip: B drags a body - hide it before someone finds it. | Tip: L3 drags a body - hide it before someone finds it. | |
| Laptop | room:C5-2_FirearmsCourse | 8 | Tip: before each mission the laptop shows the briefing, the map and the shop. Press I there to see what you carry. | Tip: before each mission the laptop shows the briefing, the map and the shop. Back opens the laptop in a mission. | I = LaptopInventoryKey (?) |
