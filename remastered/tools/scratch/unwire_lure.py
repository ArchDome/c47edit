"""Scratch: noise_lure off by default (unverified), README line removed, findings to FIXES.md."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/features.ini", ";   wall is your \"coin\". Needs script_size_limit.\nnoise_lure = yes\n",
    ";   wall is your \"coin\". Needs script_size_limit. EXPERIMENTAL - not verified in game yet, so off.\nnoise_lure = no\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "- Distractions (World of Assassination style): a silenced shot into a wall or the floor 4-12 m from an idle guard\n"
    "  who can't see you brings him over to check it out - lure him away from a door.\n", "", enc="latin-1")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
anchor = "## Future goals (big, later)\n"
add = ("- [ ] **Noise lure / distraction (experimental, switch `noise_lure`, OFF)** (2026-11-29, `tools/rr_lure.py`): guards\n"
       "      have no investigate-the-noise behaviour (Alert.HeardCreepySound only draws the weapon) and sound types are\n"
       "      1 shot, 2 gun empty, 3 pain, 4 footstep, 5 door, 6 bullet impact, 7 death, 8 strangled, 9 silent shot - no\n"
       "      item/throw sound, so no coin. The patch adds to Guard.sdl's main Msg_Sound (case 6, impact 4-12 m, 47 unseen,\n"
       "      guard idle): walk over aiming (Alert.SlowApproachAiming), look ~10 s, stand down. Compiles in all 13 levels,\n"
       "      but NOT verified: tests/test_lure.py (C1_2 door guard, first-person aim at the street ~4.5 m from him) sees\n"
       "      no lure, and a debug print at the top of that Msg_Sound handler never fires either (not even footsteps) -\n"
       "      either the engine only delivers sounds within a short audible radius, or 'invisible 1' hides 47's sounds,\n"
       "      or the print never reached the copy under test. Next: confirm sound delivery with a known-good case\n"
       "      (small talk's footstep hook within 2.5 m), then measure the impact sound's radius.\n")
assert anchor in s and "Noise lure" not in s
open(p, "w", encoding="utf-8").write(s.replace(anchor, anchor + add, 1))
print("ok")
