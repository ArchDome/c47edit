"""Remastered and Restored: a syringe victim stays asleep until he is shot (feature `syringe`; tasks/notes/
re-weapons-syringe-coin.md).

Stock C47 has no unconscious state: the syringe strike sends ProjectileHit with damage -1, being.sdl's handler then
runs TrackLinkObj.Die() + Strangulated -> Killed (ragdoll) -> Dead, and Dead is where every death report leaves the
character: OnDead() (the targets' ObjectiveCompleted / BorisKilled / DrugLordKilled / ActivateSwats ...), ActorDeadRef
(the levels' C++ ActorDead name checks, body count, `b<Name>` scene bool) and KillPerson (the laptop's kill fee).

being.sdl (identical in every mission level) gets:
  - SE_ProjectileHit, damage -1 branch: if the plugin set scene int RR_SedHit (c47menu sedative.rs sets it after a
    syringe hit it confirmed; wire kills take the same branch, so the flag tells them apart), take it (back to 0) and
    mark this character iRRSedated = 1.
  - Killed: a sedated character (ragdoll, iDead = 1) goes to the new state RRSedated instead of Dead: no report yet.
  - RRSedated: sleeps; a projectile hit (47's finishing shot) -> iRRSedated = 2, scene int RR_SedKill = his ref (the
    plugin: now a kill, not sedated), then Dead sends everything the stock death would have.
  - SE_ProjectileHit (main handler), after a load: saves.rs brings a sleeper back as a plain corpse (the Die native,
    fresh script); the plugin sets scene int RR_SedFinish = 1 around 47's hit on a body it knows as a sleeper (by
    name) -> the same finish (RR_SedKill, Dead).
Prints "RRSEDATED <ref>" / "RRSEDKILL <ref>" (script log) for the headless test.
"""
import os, re

MEMBER = "\tint\t\t iRRSedated;\t// R&R: put to sleep by the syringe (1), finished off (2)\n"
STATE = """
\t// R&R: asleep after the syringe; the next hit finishes him (then Dead reports the death as usual)
\tstate RRSedated() {
\t\tsleep(10);
\t\thandleEvent(InEvent ev) {
\t\t\tSE_ProjectileHit: {
\t\t\t\t// (after a load the script is fresh, iRRSedated 0: c47menu puts a sleeper here and sets RR_SedFinish
\t\t\t\t// around 47's hit on him - SleepForEver, where the dead lie, swallows every event)
\t\t\t\tif (iRRSedated == 1 || Com.GetSceneInt("RR_SedFinish") == 1) {
\t\t\t\t\tCom.SetSceneInt("RR_SedFinish", 0);
\t\t\t\t\tiRRSedated = 2;
\t\t\t\t\tiDead = 1;
\t\t\t\t\tsystem.print("RRSEDKILL " # iRefThis);
\t\t\t\t\tCom.SetSceneInt("RR_SedKill", iRefThis);
\t\t\t\t\tswitchAbsDerivedState(Dead);
\t\t\t\t}
\t\t\t}
\t\t\tUnknownEvent:{}
\t\t}
\t}
"""

SNORE = ("\t\twhile (iRRSedated == 1) {\n"
         '\t\t\tTrackLinkObj.PlaySound("RR_Snore");\n'
         '\t\t\tsystem.print("RRSNORE " # iRefThis);\n'
         "\t\t\tsleep(9);\n\t\t}\n")

def patch_being(text, snore=False):
    nl = "\r\n" if "\r\n" in text else "\n"
    if "iRRSedated" in text: return text
    m = re.search(r"\n\tint\s+iDead;[^\n]*\n", text); assert m, "iDead member"
    text = text[:m.end()] + MEMBER.replace("\n", nl) + text[m.end():]
    # the hit: damage -1 + the plugin's flag
    m = re.search(r'\n([ \t]*)system\.print\("strangulate proj"\);', text); assert m, "strangulate proj"
    ind = nl + m.group(1)
    add = (ind + 'if (tLastHit.iDamage == -1 && Com.GetSceneInt("RR_SedHit") == 1) {' +
           ind + '\tCom.SetSceneInt("RR_SedHit", 0);' + ind + "\tiRRSedated = 1;" + ind + "}")
    text = text[:m.end()] + add + text[m.end():]
    # Killed: asleep instead of Dead (the Killed state's own iDead / switch, not the commented-out copy in Strangulated)
    k = text.index("state Killed()")
    m = re.compile(r"\n([ \t]*)iDead\s*=\s*1;\s*\n[ \t]*switchAbsDerivedState\(Dead\);").search(text, k); assert m, "Killed -> Dead"
    ind = nl + m.group(1)
    rep = (ind + "iDead=1;" + ind + "if (iRRSedated == 1) {" + ind + '\tsystem.print("RRSEDATED " # iRefThis);' +
           ind + "\tswitchAbsDerivedState(RRSedated);" + ind + "} else {" + ind + "\tswitchAbsDerivedState(Dead);" + ind + "}")
    text = text[:m.start()] + rep + text[m.end():]
    # the new state, before Dead
    k = text.index("\tstate Dead()")
    st = STATE.lstrip("\n")
    if snore:           # feature sleep_sounds (rr_extra_sounds.py adds the sound RR_Snore): snore every 9 s while asleep
        st = st.replace("\t\tsleep(10);\n", SNORE + "\t\tsleep(10);\n", 1)
    text = text[:k] + st.replace("\n", nl) + nl + text[k:]
    # after a load (saves.rs replays the dead with the Die native: the script is fresh, iRRSedated 0): the plugin
    # sets RR_SedFinish = 1 around 47's hit on a body it knows (by name) as a sleeper -> finish him the same way
    m = re.search(r"\n([ \t]*)SE_ProjectileHit:\s*\{[ \t]*\r?\n(?=[ \t]*tLastHitLocation\.fx\s*=\s*ev\.px;)", text)
    assert m, "main SE_ProjectileHit"
    ind = nl + m.group(1) + "\t"
    add = (ind + 'if (Com.GetSceneInt("RR_SedFinish") == 1) {' + ind + '\tCom.SetSceneInt("RR_SedFinish", 0);' +
           ind + "\tiRRSedated = 2;" + ind + "\tiDead = 1;" + ind + '\tsystem.print("RRSEDKILL " # iRefThis);' +
           ind + '\tCom.SetSceneInt("RR_SedKill", iRefThis);' + ind + "\tswitchAbsDerivedState(Dead);" + ind + "}")
    text = text[:m.end()].rstrip("\r\n") + add + nl + text[m.end():]
    # respawned characters start awake (constructor and Respawn() reset iDead)
    text, n = re.subn(r'(\n([ \t]*)iDead\s*=\s*0;)', lambda m: m.group(1) + nl + m.group(2) + "iRRSedated = 0;", text)
    assert n >= 1, "iDead reset"
    return text

def patch(tag, read, names, snore=False):
    """read(member) -> bytes, names = zip members. Returns {member: bytes}."""
    out = {}
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == "being.sdl":
            out[n] = patch_being(read(n).decode("latin-1"), snore).encode("latin-1")
    return out
