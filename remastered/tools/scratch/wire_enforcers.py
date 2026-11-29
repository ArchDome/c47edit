"""Scratch: wire the disguise_enforcers switch (build_mod script patch + locale, features.ini, README)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py",
    '        out, _ = rr_trespass.patch(read); swap.update(out); notes.append("guard escort")\n',
    '        out, _ = rr_trespass.patch(read); swap.update(out); notes.append("guard escort")\n'
    '    if tag == "C1_4" and on("disguise_enforcers"):     # WoA-style enforcers: Lee Hong\'s guards see through disguises\n'
    '        import rr_enforcers\n'
    '        swap.update(rr_enforcers.patch(read)); notes.append("enforcers")\n')
sub("tools/build_mod.py",
    '        extra = b"".join(b\'<resource id="%s">\\n<string>%s</string>\\n</resource>\\n\' % (k.encode(), v.encode()) for k, v in rr_trespass.LOCALE)\n'
    '        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))\n',
    '        extra = b"".join(b\'<resource id="%s">\\n<string>%s</string>\\n</resource>\\n\' % (k.encode(), v.encode()) for k, v in rr_trespass.LOCALE)\n'
    '        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))\n'
    '    if on("disguise_enforcers"):\n'
    '        import rr_enforcers\n'
    '        anchor = b\'<resource id="Recievedsafecombination">\'\n'
    '        extra = b"".join(b\'<resource id="%s">\\n<string>%s</string>\\n</resource>\\n\' % (k.encode(), v.encode()) for k, v in rr_enforcers.LOCALE)\n'
    '        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))\n')
sub("mod/features.ini", "guard_escort = yes\n",
    "guard_escort = yes\n"
    "; C1_4: Hitman-WoA-style enforcers - Lee Hong's personal guards see through a Red Dragon / bodyguard disguise\n"
    ";   if you stay within 4 m of them: a warning after 1.5 s, attack after 5 s (keep your distance and you're fine)\n"
    "disguise_enforcers = yes\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "- Guard warnings in seven missions play in the world",
    "- C1_4: enforcers (World of Assassination style) - Lee Hong's personal guards see through a Red Dragon or\n"
    "  bodyguard disguise if you linger right next to them; keep your distance.\n"
    "- Guard warnings in seven missions play in the world", enc="latin-1")
print("wired")
