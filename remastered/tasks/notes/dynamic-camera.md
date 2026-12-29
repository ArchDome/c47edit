# Far camera and crosshair + dynamic camera (owner 2026-12-29) - nothing built
## 1 Crosshair on 47's head, centred view, all the way zoomed out (owner: only that one)
Cause: camera.rs CLS_LIFT = [0, -8, -30]: the far view lowers the camera 30 cm to show his shoes, which lifts his head onto the crosshair. Seen in our own test picture
camera_keys_classic_far.png (dot in the back of the head; head top 31 px over it, about 2 px a cm at 826 px height).
Cure: CLS_LIFT[2] -30 -> about -5: head top about 9 cm under the dot, shoes still in the picture (some 34 px left of 826). Close and medium stay as they are.
Check: standing, running, sprinting, sneaking, hat on (C4), looking up and down; camera_floor test. New check in test_camera_keys: head box clear of the middle.
## 2 Dynamic camera
Owner: "maybe for controller players ... closeness level 2 by default but sprinting switches to level 3 so the camera pulls back."
Pad last used = medium (260 cm); sprinting for 0.3 s = far (420 cm); 0.6 s after the sprint ends = medium. Eased both ways: the height too (it jumps today, only the distance has a spring).
V / the pad's own button still picks a distance: then that one stays until the next mission. Not while aiming, first person, scope, stairs of a cutscene, dragging. The wall check stays the game's.
Switch dynamic_camera, option "Dynamic camera: Off / Controller / Always", default Controller. Belongs to controller-casual.md part 1. Needs 1 first.
