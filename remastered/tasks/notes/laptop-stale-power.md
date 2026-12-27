# A leftover Esc closed the next briefing laptop (2026-12-25)

Seen: C5_1, F9, then F11 twice: the briefing laptop came up for one frame, then the mission's intro. Found by
test_c5_1_elevator_restart in the 044 run (its second Esc then opened the pause menu, where F11 is ignored on purpose:
"restart 2: no briefing laptop").

Cause: laptop.rs laptop_power. No power button to click = it leaves a request for the laptop's per-frame code. An Esc right
after a laptop closed (laptop_up() stays true a little longer; the load's own repeated briefing press does this) left the
request standing, and the next laptop closed on its first frame. Measured: request standing before F11 -> briefing gone.
Old: the code is from November, so 043 has it too. Whether the Esc falls in that gap is timing: 044 most runs, 043 none of ~11,
the Load game fix alone and owner-1225 alone both did it.

Fix: lap_request_expire (worker, every tick): no laptop up = the request is dropped. Test: test_laptop_stale_power (its MUTATE
brings the old way back and fails both checks). Export c47menu_lap_req.

## The test itself (17:50)
With the fix in, test_c5_1_elevator_restart failed once more. Traced: its Esc makes the plugin click the power button, down and up
30 ms apart in REAL time; the test steps the game in bursts, both fell into one frame and the click was lost. The test went on
in a menu, where F11 is ignored on purpose. It now waits until no menu is up. Then: 044 2 of 2, 043 2 of 2 passed.
Open idea (not tested): hold the button until a frame or two were drawn; a real game at a low frame rate could lose it as well.
