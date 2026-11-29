"""Scratch: docs + shipped ini for the V camera cycle (over the shoulder -> first person -> stock)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert old in s, (rel, old[:60]); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py",
    '"; FirstPerson=1: V in a mission toggles a first-person camera (mouse turns 47, the gun in your hand).\\n"\n',
    '"; FirstPerson=1: V in a mission cycles the camera: over the shoulder -> first person -> stock.\\n"\n'
    '                        ";   ShoulderView=0 skips the shoulder view. Shoulder*: cm behind / to the right / below.\\n"\n')
sub("tools/build_mod.py", '"FirstPersonForward=30\\nFirstPersonDrop=40\\n"\n',
    '"FirstPersonForward=30\\nFirstPersonDrop=40\\nShoulderView=1\\nShoulderDistance=110\\nShoulderSide=45\\n"\n'
    '                        "ShoulderDrop=40\\n"\n')
sub("mod/features.ini",
    "; first person: V in a mission switches the camera to 47's eyes and back (smooth). Mouse turns 47, his hand and\n",
    "; camera views: V in a mission cycles over the shoulder (modern Hitman style) -> first person -> stock (smooth).\n"
    ";   First person: mouse turns 47, his hand and\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "- First person: V in a mission switches the camera to 47's eyes and back - walk, sneak and shoot with your\n"
    "  gun in hand (the game's own aiming; no up/down look yet).\n",
    "- Camera views: V in a mission cycles over the shoulder (modern Hitman style) -> first person -> classic.\n"
    "  First person: walk, sneak and shoot with your gun in hand (the game's own aiming; no up/down look yet).\n",
    enc="latin-1")
sub("tasks/FIXES.md", "      firing, a negative follow distance breaks the look-at = grey screen). NOT YET: (a) up/down look",
    "      firing, a negative follow distance breaks the look-at = grey screen). Over-the-shoulder view added (V\n"
    "      cycles shoulder -> first -> stock): distance 110, 45 cm right (view row 2), 40 cm lower; raising the\n"
    "      camera pushes 47 out of frame because the view direction is computed before the offset.\n"
    "      NOT YET: (a) up/down look")
print("wired")
