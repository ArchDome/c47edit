"""Scratch: docs + shipped ini for first-person up/down look."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert old in s, (rel, old[:60]); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py", '                        "ShoulderDrop=40\\n"\n',
    '                        "ShoulderDrop=40\\nFirstPersonPitch=1\\nPitchSpeed=8\\nPitchMax=50\\n"\n')
sub("tools/build_mod.py",
    '";   ShoulderView=0 skips the shoulder view. Shoulder*: cm behind / to the right / below.\\n"\n',
    '";   ShoulderView=0 skips the shoulder view. Shoulder*: cm behind / to the right / below.\\n"\n'
    '                        ";   FirstPersonPitch=1: mouse up/down looks up/down in first person (shots follow);\\n"\n'
    '                        ";   PitchSpeed = degrees per 100 mouse counts, PitchMax = limit in degrees.\\n"\n')
sub("mod/features.ini",
    ";   gun show at the bottom of the view, shots use the game's own aiming (the stock camera has no up/down look).\n",
    ";   gun show at the bottom of the view, mouse up/down looks up and down and the shots follow.\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "  First person: walk, sneak and shoot with your gun in hand (the game's own aiming; no up/down look yet).\n",
    "  First person: walk, sneak and shoot with your gun in hand; the mouse looks up and down and your shots follow.\n",
    enc="latin-1")
sub("mod/handmade/README - Remastered and Restored.txt",
    "  V                in a mission: camera over the shoulder -> first person -> classic\n",
    "  V                in a mission: camera over the shoulder -> first person -> classic\n"
    "  Mouse up/down    first person: look up and down (shots follow)\n", enc="latin-1")
sub("tasks/FIXES.md", "      NOT YET: (a) up/down look",
    "      STEP 3 DONE (up/down look): the 0xfce7ea1 hook rotates view rows 0/1 (forward/up) by a pitch the worker\n"
    "      derives from the accumulated vertical mouse (sysinterface +0xa99; 0.08 deg/count, +-50 deg, baseline follows\n"
    "      at the limits). The game aims along the camera: bullet ray elevation level +1.6, up +19.7, down -18.7 deg\n"
    "      (bullets are projectiles; their per-frame raycast is called from 0xfdd7123 -> tests/test_first_person_aim.py,\n"
    "      breakpoint trace with the ray read at call time). Formerly NOT YET: (a) up/down look")
print("wired")
