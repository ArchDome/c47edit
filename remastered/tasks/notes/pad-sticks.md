# Controller sticks (playtest 032: "left stick doesn't move 47", "right stick Y far too sensitive")

## Done (see commit on this branch)
- LEFT STICK, root cause: pad_game.rs read_cfg took the FIRST <Mapping> per action from the install's Hitman.cfg.
  The installed cfg maps every action twice (numpad first: WalkForward 76, Run 72; WASD last) and the engine uses
  only the LAST (lean.rs had found this for LeanOut). So the pad posted numpad scan codes, which do nothing. Probe
  (scratch scan_probe.py, no plugins): posted W scan 17 walks 206 cm, scan 76 walks 0 cm; S scan 31 234 cm, scan 80
  0 cm; the PAD_TAG bit makes no difference. Earlier tests loaded the plugin from outside the install, so no
  Hitman.cfg was found and the WASD defaults hid it. Fix: first key of the LAST mapping.
- RunAt=0 meant "always run" (`> 0`); now 0 = never (RB runs), as documented.
- Left stick: radial dead zone (DeadZone), 8-way direction (sin 22.5 deg share per axis).
- RIGHT STICK: the dead zone was per axis and the curve (sign*a)*a ran on both axes once either passed it: an axis
  at rest gave a < 0, squared positive -> turning also pitched (~42 deg/s at LookSpeed 50) and vice versa. X and Y
  were also different units (turn 0.032 deg/count at mouse speed 4, first-person pitch 0.08 deg/count -> pitch 2.5x),
  and counts were per worker tick, not per second. Now: radial dead zone (RightDeadZone, default 9830 = 0.3, Blood
  Money's), rescaled, squared (LookCurve=2; 1 = linear), deg/s per axis (LookTurnDps 160, LookPitchDps 125 = ~0.78 of
  X, x LookSpeed/50) over real elapsed ms, converted with each axis's own deg/count.
- test_pad_sticks.py (plugin loaded from <install>\padtest\ so the real Hitman.cfg is read): PASS; with main's
  c47menu.asi (--old): FAIL, walks 0 cm (the owner's bug reproduced headless).

## Open / owner checks
- Real pad: left stick walks, small pushes do nothing, camera up/down rate matches left/right in first person,
  no drift when the right stick is let go. Half push is slow by design (squared): LookCurve=1 if it feels sluggish.
