"""Scratch: docs + shipped ini for the first-person placement (gun now in view)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert old in s, (rel, old[:60]); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py",
    '"; FirstPerson=1: V in a mission toggles a first-person camera (eye height, mouse turns 47).\\n"\n'
    '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\nMenuKeys=%d\\nFirstPerson=%d\\n"\n',
    '"; FirstPerson=1: V in a mission toggles a first-person camera (mouse turns 47, the gun in your hand).\\n"\n'
    '                        ";   FirstPersonForward / FirstPersonDrop: camera cm ahead of / below the stock eye point\\n"\n'
    '                        ";   (less forward or drop can show the inside of 47\'s head while he walks).\\n"\n'
    '                        "[Menu]\\nInGameGraphics=%d\\nLaptopKeys=%d\\nMenuKeys=%d\\nFirstPerson=%d\\n"\n'
    '                        "FirstPersonForward=30\\nFirstPersonDrop=40\\n"\n')
sub("mod/features.ini",
    "; first person: V in a mission switches the camera to 47's eyes and back (smooth). Mouse turns 47, shots use the\n"
    ";   game's own aiming (the stock camera has no up/down look). The gun is not drawn in first person yet.\n",
    "; first person: V in a mission switches the camera to 47's eyes and back (smooth). Mouse turns 47, his hand and\n"
    ";   gun show at the bottom of the view, shots use the game's own aiming (the stock camera has no up/down look).\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "- First person: V in a mission switches the camera to 47's eyes and back (the game's own aiming; the gun is\n"
    "  not shown in first person yet).\n",
    "- First person: V in a mission switches the camera to 47's eyes and back - walk, sneak and shoot with your\n"
    "  gun in hand (the game's own aiming; no up/down look yet).\n", enc="latin-1")
sub("tasks/FIXES.md", "      walking and the game's aiming all work (tests/test_first_person.py). NOT YET: (a) up/down look",
    "      walking and the game's aiming all work (tests/test_first_person.py). STEP 2 DONE (gun in hand): a hook\n"
    "      before the camera set call (0xfce7ea1) moves the camera 30 cm along view-matrix row 0 (forward, measured)\n"
    "      and 40 cm down: no head/body in view in any movement, 47's hand + pistol show at the bottom when drawn and\n"
    "      firing (ini FirstPersonForward / FirstPersonDrop; 15/15 clips the head, 20/25 shows the gun only when\n"
    "      firing, a negative follow distance breaks the look-at = grey screen). NOT YET: (a) up/down look")
print("wired")
