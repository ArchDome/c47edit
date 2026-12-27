# Aiming: lock, back snap, close camera (owner, 2026-12-27 00:50)
1. LOCK (done): branch aim-lock / quick-046 d38aaf51 (= 045 + camera work only). Shooting or right click locks the F3 camera until he lowers the gun. Tests on 045 + this: aim_lock, rmb_aim, free_look PASS; unlocked_move FAILS the same with 045's own plugins (left: he walks -97 instead of -131, not looked into yet).
   To play it: c47turn.asi + c47menu.asi from C47-wt/quick-046 into the 045 folder, ini lines [Camera] AimLockCamera=1 and [Menu] AimRightMouse=1. Only on the owner's yes.
2. BACK SNAP ("47 shooting back snap"): his back twists only as far as looks natural, his legs come round just enough to keep it there. A2 job 99. First guess 60 degrees; owner judges on pictures of 45 / 60 / 75.
3. CLOSE CAMERA for right click: at his side, close, crosshair = where the bullet goes, H swaps the side. A2 job 100. The owner points at Absolution as the feel; our own numbers.
