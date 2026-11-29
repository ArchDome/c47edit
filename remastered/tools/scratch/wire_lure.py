"""Scratch: wire the noise_lure switch (build_mod, features.ini, README)."""
import os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); C47 = os.path.join(T, "..")

def sub(rel, old, new, enc="utf-8"):
    p = os.path.join(C47, rel); raw = open(p, "rb").read(); crlf = b"\r\n" in raw
    s = raw.decode(enc).replace("\r\n", "\n")
    assert s.count(old) == 1, (rel, old[:60], s.count(old)); s = s.replace(old, new, 1)
    if crlf: s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode(enc))

sub("tools/build_mod.py",
    '        if out: swap.update(out); notes.append("small talk x%d" % len(out))\n',
    '        if out: swap.update(out); notes.append("small talk x%d" % len(out))\n'
    '    if on("noise_lure") and BIG_SCRIPTS:               # silenced shot impacts lure idle guards over (WoA "coin")\n'
    '        import rr_lure\n'
    '        out = rr_lure.patch(tag, read, zr.namelist())\n'
    '        if out: swap.update(out); notes.append("noise lure")\n')
sub("mod/features.ini", "disguise_enforcers = yes\n",
    "disguise_enforcers = yes\n"
    "; noise lure (WoA-style distraction, every mission): a bullet hitting something 4-12 m from an idle guard who can't\n"
    ";   see you makes him walk over with his weapon raised, look around ~10 s, then go back - a silenced shot into a\n"
    ";   wall is your \"coin\". Needs script_size_limit.\n"
    "noise_lure = yes\n")
sub("mod/handmade/README - Remastered and Restored.txt",
    "- Fibre-wire kills flow straight into dragging the body",
    "- Distractions (World of Assassination style): a silenced shot into a wall or the floor 4-12 m from an idle guard\n"
    "  who can't see you brings him over to check it out - lure him away from a door.\n"
    "- Fibre-wire kills flow straight into dragging the body", enc="latin-1")
print("wired")
