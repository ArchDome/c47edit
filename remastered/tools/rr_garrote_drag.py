"""Remastered and Restored: fibre-wire kills flow straight into dragging the body (WoA-style).

being.sdl (base script of every character, identical in all levels):
  - Strangulated(): the victim waits for the strangle animation, then Killed -> Dead. We note the strangle.
  - Dead(): already sends GeomObj.SendCommand_i(iRefHitman, "ActorDeadRef", ref). After a strangle we also send
    "DragdeadBody" with the body's ref: the engine's character message handler (HitmanDlc ZT1Obj, message slot
    +0x971 -> Drag(body), vtable slot +0x934) starts dragging it, exactly like pressing the action key on a body.
Prints "RRDRAG <ref>" (script log) for the headless test.
"""
import os, re

MEMBER = "\tint\t\t iRRStrangled;\t// R&R: killed by strangulation -> 47 drags the body at once\n"

def patch_being(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    m = re.search(r"\n\tint\s+iDead;[^\n]*\n", text); assert m, "iDead member"
    text = text[:m.end()] + MEMBER.replace("\n", nl) + text[m.end():]
    # the strangle animation finished (before Killed -> ragdoll -> Dead)
    m = re.search(r'\n([ \t]*)system\.print\("strangulate end " # iPlayAnimId\);', text); assert m, "strangulate end"
    text = text[:m.end()] + nl + m.group(1) + "iRRStrangled = 1;" + text[m.end():]
    # respawned characters start clean (constructor and Respawn() reset iDead)
    text, k = re.subn(r'(\n([ \t]*)iDead\s*=\s*0;)', lambda m: m.group(1) + nl + m.group(2) + "iRRStrangled = 0;", text)
    assert k >= 1, "iDead reset"
    m = re.search(r'\n([ \t]*)GeomObj\.SendCommand_i\(iRefHitman,\s*"ActorDeadRef",\s*tmp\);', text); assert m, "ActorDeadRef"
    ind = nl + m.group(1)
    add = (ind + "if (iRRStrangled == 1) {" + ind + "\tSystem.print(\"RRDRAG \" # tmp);" + ind +
           "\tGeomObj.SendCommand_i(iRefHitman, \"DragdeadBody\", tmp);" + ind + "}")
    return text[:m.end()] + add + text[m.end():]

def patch(tag, read, names):
    """read(member) -> bytes, names = zip members. Returns {member: bytes}."""
    out = {}
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == "being.sdl":
            out[n] = patch_being(read(n).decode("latin-1")).encode("latin-1")
    return out
