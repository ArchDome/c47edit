# Playtest 023 plan (coordinator, 2026-12-10 18:10)

Target: ready 2026-12-11 20:00. Lanes code-done 14:00, merge 14:00-16:30, full checks, build 19:30.
Theme: the owner's 022 feedback + the new shop / elevator features, all switched ON in the playtest copy.

## In (branch tips as of 2026-12-10)
- movement-020 bbec4ee+: strafe right = mirrored strafe left (StrafeRight=1; side-step shelved, SideStep=0); Blender
  round trip tools; unlocked-camera camera-relative movement in progress;
  head follow pass (one body-turn speed, 60 deg neck cap, no jitter) + animation note/tools.
- a2-022fixes 79f8ca9: doors stay open (EYES-ON: guards seeing 47 through patrol doors left open); draw distance (undo h1w's fixed 82 m far plane); map pad zoom centred, left stick pans, pan default; CRT on HUD (on); opaque banners (AlphaDepth).
- elevator-drag 6664f4e: body over the sill + ride, knife out of a resting car, no save while a car moves.
- a2-buymenu 54b17a5: new Silverballer + SD, 2x box (pistols), Armory first cut + "Unlocked:" line.
- load-polish 5c22704: stray load sounds silenced (DirectSound buffer mute under the curtain), the game's red load bar.
- load-polish 456dd3f: turntable Silverballer on the load screen; death jingle test hardened (47 never died in
  020-022 sessions; before 022 the wav never reached playtests). EYES-ON: die once and listen for the jingle.
- badass-022 f27365c: mission timer bug, live timer + live stats options, slow-mo meter (EYES-ON: real Esc menu /
  laptop times, real gunshots refilling the bar).
- Leaves: ~65 % less flicker via AlphaDepth (cause: ScreenSway sub-pixel motion); alpha-to-coverage after 023.
- disarm-023 5996470: guard no longer invisible after re-picking his gun.

## Playtest switches ON for the owner
new_silverballers, dual_pistols, armory, elevator_body_ride, elevator_knife_exit, slow-mo meter, live timer,
live stats. Music muted (owner 022; remind later): Hitman.cfg <Sound MusicVol="0">, [Menu] LoadScreenTrack=none;
DeathJingle stays on (an intended cue).

## Out (research / estimates only)
Draw distance plan, rotating load-screen object estimate, strafe-right hip-turn decision (owner to judge the sheet),
dual Uzis / new animations (backburner).
