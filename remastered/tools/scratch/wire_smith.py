"""Scratch: wire smith_escape (features.ini, build_mod, README, FIXES)."""
import os
C47 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("mod/features.ini", "disguise_enforcers = yes\n",
    "disguise_enforcers = yes\n"
    "; C1_4: Agent Smith (the CIA agent) runs to the top of the basement stairs before he disappears - he used to\n"
    ";   vanish mid-stride right after the cut sequence (the original script's run was commented out).\n"
    "smith_escape = yes\n")
sub("tools/build_mod.py",
    '    if tag == "C1_4" and on("disguise_enforcers"):     # WoA-style enforcers: Lee Hong\'s guards see through disguises\n',
    '    if tag == "C1_4" and on("smith_escape"):           # Agent Smith runs off before he disappears\n'
    '        import rr_smith_escape\n'
    '        swap.update(rr_smith_escape.patch(read)); notes.append("Smith escape")\n'
    '    if tag == "C1_4" and on("disguise_enforcers"):     # WoA-style enforcers: Lee Hong\'s guards see through disguises\n')
sub("mod/handmade/README - Remastered and Restored.txt",
    "- C1_4: Tzun's cut warning lines restored",
    "- C1_4: Agent Smith runs off up the basement stairs once you free him instead of vanishing on the spot.\n"
    "- C1_4: Tzun's cut warning lines restored", enc="latin-1")
p = os.path.join(C47, "tasks", "FIXES.md"); s = open(p, encoding="utf-8").read()
old = "- [x] \"New binds? number key to equip weapon\""
add = ("- [x] \"Let agent smith run farther before disappearing\" (C1_4) -> switch `smith_escape` (`tools/rr_smith_escape.py`,\n"
       "      test `tests/test_smith_escape.py`): his Leaving state waited for OBS_PATHREQUEST (= path requested) and then\n"
       "      teleported/hid him at once; the run to the first exit point was commented out. Now he runs to PosPreExitCia1\n"
       "      then PosPreExitCia2 (top of the basement stairs), each until within 1.2 m (horizontal, GetPosition vs\n"
       "      GetObjectPos - GetDistanceToObject only works for characters) or 10 s, then vanishes. Measured: 4.6 m / 1.5 s of\n"
       "      running vs 3.9 m / 0.75 s stock - the level's exit points are close to the cell; farther needs new points.\n")
assert s.count(old) == 1
s = s.replace(old, add + old, 1)
s = s.replace("C1_4 derringer audio, Agent Smith run + skippable breakout,", "C1_4 derringer audio, skippable Smith breakout,")
open(p, "w", encoding="utf-8").write(s)
print("ok")
