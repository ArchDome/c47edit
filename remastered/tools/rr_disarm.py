"""Remastered and Restored: disarm by shooting (feature `disarm`, off by default; tasks/notes/disarm-pickup.md).

Stock C47 tells every character which limb a bullet hit (being.sdl SE_ProjectileHit -> iLastHitLink: 1 head, 2 torso,
3 left arm, 4 right arm, 5 / 6 legs) and nothing uses it. Now an armed character hit in the gun arm (right arm, link 4;
the left arm too with scene int RR_DisarmLeftArm) who survives drops his gun, with the chance in percent that c47menu
disarm.rs writes to scene int RR_DisarmOn ([Disarm] Chance; 0 / unset = the feature is off in this level):
  - man.sdl HitByWeapon (the not-killed branch): RRDisarmHit() decides; a character already disarmed goes back to his
    disarm state (RRDisarmResume) instead of the stock "attacked" reaction.
  - Armed.sdl (every armed character):
      RRDisarmHit: gun drawn + arm hit + chance -> iRRDisarmed = 1, scene int RR_DisarmReq = his ref (the plugin drops
        the gun on the game thread: the dead-guard drop of HitmanDlc 0x0fdf6550 run on him), state RRDisarmed.
      RRDisarmed: waits for the plugin's answer, posted as Msg_Sound (coin.rs's way) with sound type 22 = "your gun
        lies at fx fy fz" -> RRFetchGun; 23 = "no gun was in your hand" -> armed again. No answer in 4 s: nothing was
        dropped (the plugin answers in a frame), so drawWeapon is safe.
      RRFetchGun: runs to the spot, crouches, scene int RR_PickupReq = his ref; answer 24 = the plugin put the gun back
        in his hand slot -> RRRearm (drawWeapon re-attaches THAT item, PullWeapon's "has an item" branch); 22 = not
        there yet (a new spot); 23 = the gun is gone (47 took it) -> RRUnarmed. Three tries.
      RRUnarmed: he stays put, unarmed (stage 2: he looks for another gun).
      drawWeapon / fire*: do nothing while iRRDisarmed > 0. PullWeapon on an EMPTY hand makes a NEW gun from his Weapon
        item group (0x0fdff720), so this is what stops a second gun. Armed.sdl holds the only PullWeapon calls of the
        mission levels except C0_1 Personel01.sdl and C5_2 Scientist.sdl, which are gated the same way here.
  - Guard.sdl: AttackTarget / Guard / GuardAlert / Attacked entries send a disarmed guard back to his disarm state.
Script log: RRDISARM / RRFETCH / RRREARMED / RRUNARMED / RRDISARMTIMEOUT <ref> (the headless test reads them).
Test hook: scene int RR_DisarmTestLink > 0 replaces the hit's link (the test can't aim at an arm).
GSC: separate ifs, no else-if chains.
"""
import os, re

# "= 0": a script member without an initializer is NOT zeroed - guards whose garbage was non-zero never fired
# (test_body_blame, 2026-12-14)
BEING_MEMBER = "\tint\t\t iRRDisarmed = 0;\t// R&R disarm: 0 armed, 1 gun dropped (waiting for its spot), 2 fetching it, 3 lost it\n"
BEING_FUNCS = """
\t// R&R disarm (rr_disarm.py): Armed.sdl overrides these
\tfunction int RRDisarmHit() { return 0; }
\tfunction RRDisarmResume() {}
"""

ARMED_MEMBERS = """
\t// R&R disarm (rr_disarm.py)
\tfloat\tfRRGunX;
\tfloat\tfRRGunY;
\tfloat\tfRRGunZ;
\tint\t\tiRRTries;
\tint\t\tiRRPickAnim;\t// 1 while 47's pick-up (RR_PickUp_Gun, rr_pickup_anim.py) plays
\tint\t\tiRRFetchPh;\t// RRFetchGun: 0 not started, 1 running to the gun, 2 picking it up
"""

ARMED_FUNCS = """
\t// R&R disarm: an arm hit made him drop his gun? (tasks/notes/disarm-pickup.md)
\tfunction int RRDisarmHit() {
\t\tif (!WeaponDrawn) { return 0; }
\t\tint iRROn = Com.GetSceneInt("RR_DisarmOn");
\t\tif (iRROn <= 0) { return 0; }
\t\tint iRRLink = iLastHitLink;
\t\tint iRRT = Com.GetSceneInt("RR_DisarmTestLink");
\t\tif (iRRT > 0) { iRRLink = iRRT; }
\t\tint iRRArm = 0;
\t\tif (iRRLink == 4) { iRRArm = 1; }
\t\tif (iRRLink == 3) {
\t\t\tif (Com.GetSceneInt("RR_DisarmLeftArm") > 0) { iRRArm = 1; }
\t\t}
\t\tif (iRRArm == 0) { return 0; }
\t\tfloat fRRC = iRROn;
\t\tif (system.random() * 100.0 >= fRRC) { return 0; }
\t\tiRRDisarmed = 1;
\t\tiRRTries = 0;
\t\tiRRFetchPh = 0;
\t\tWeaponDrawn = false;
\t\tbLockAimEnabled = false;
\t\tTrackLinkObj.AimWeaponAtThreat(0);
\t\tSystem.print("RRDISARM " # iRefThis);
\t\tCom.SetSceneInt("RR_DisarmReq", iRefThis);
\t\tswitchAbsDerivedState(RRDisarmed);
\t\treturn 1;
\t}

\tfunction RRDisarmResume() {
\t\tif (iRRDisarmed == 1) { switchAbsDerivedState(RRDisarmed); }
\t\tif (iRRDisarmed == 2) { switchAbsDerivedState(RRFetchGun); }
\t\tif (iRRDisarmed == 3) { switchAbsDerivedState(RRUnarmed); }
\t}

\t// after the re-arm: Guard.sdl overrides this (straight at 47); other armed characters take the stock reaction
\tfunction RRAfterRearm() { switchAbsDerivedState(Attacked); }
\tfunction RRRearmTarget() {}

"""

ARMED_STATES = """
\t// R&R disarm: the gun left his hand; wait for the plugin to say where it landed
\tstate RRDisarmed() {
\t\tTrackLinkObj.StopMoving();
\t\tsleep(4.0);
\t\tSystem.print("RRDISARMTIMEOUT " # iRefThis);
\t\tiRRDisarmed = 0;
\t\tiRRPickAnim = 2;
\t\tswitchAbsDerivedState(RRRearm);
\t\thandleEvent(InEvent ev) {
\t\t\tMsg_Sound: {
\t\t\t\tint iRRMine = 0;
\t\t\t\tif (ev.iSoundType == 22) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tfRRGunX = ev.fx;
\t\t\t\t\tfRRGunY = ev.fy;
\t\t\t\t\tfRRGunZ = ev.fz;
\t\t\t\t\tiRRDisarmed = 2;
\t\t\t\t\tswitchAbsDerivedState(RRFetchGun);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 23) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tiRRDisarmed = 0;
\t\t\t\t\tiRRPickAnim = 2;
\t\t\t\t\tswitchAbsDerivedState(RRRearm);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 24) { iRRMine = 1; }
\t\t\t\tif (ev.iSoundType == 25) {
\t\t\t\t\t// not disarmable (his skeleton has no RR_PickUp_Gun): the plugin left the gun in his hand, drawn
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tiRRDisarmed = 0;
\t\t\t\t\tWeaponDrawn = true;
\t\t\t\t\tSystem.print("RRNODISARM " # iRefThis);
\t\t\t\t\tswitchAbsDerivedState(Attacked);
\t\t\t\t}
\t\t\t\tif (iRRMine == 0) { parentHandler(); }
\t\t\t}
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}

\t// R&R disarm: run to the gun and pick it up (the plugin puts it back in his hand slot)
\tstate RRFetchGun() {
\t\tSystem.print("RRFETCH " # iRefThis);
\t\tint iRRPath = 0;
\t\t// re-entered while picking it up (a hit, or Guard.sdl's redirect out of his fight reaction): ask now instead of
\t\t// running and crouching all over again (playtest 022: a guard under fire restarted every 0.3-0.7 s, never got it)
\t\tif (iRRFetchPh == 2) { Com.SetSceneInt("RR_PickupReq", iRefThis); }
\t\tif (iRRFetchPh < 2) {
\t\t\tiRRFetchPh = 1;
\t\t\tTrackLinkObj.EnablePathFinder(1);   // R&R: shot out of his hand on a straight hunt run (rr_hunt_ai.py): the pathfinder was off
\t\t\tiRRPath = RunToAbsLocationWait(fRRGunX, fRRGunY, fRRGunZ);
\t\t\tiRRFetchPh = 2;
\t\t\t// 47's floor pick-up (rr_pickup_anim.py): the hand is at the floor at frame 20 = 0.8 s
\t\t\tiRRPickAnim = 0;
\t\t\tif (TrackLinkObj.PlayAnim("RR_PickUp_Gun")) { iRRPickAnim = 1; }
\t\t\tif (iRRPickAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Down"); }
\t\t\tsleep(0.8);
\t\t\tCom.SetSceneInt("RR_PickupReq", iRefThis);
\t\t}
\t\tsleep(3.0);
\t\tiRRFetchPh = 0;
\t\tiRRTries = iRRTries + 1;
\t\tif (iRRTries < 3) { switchAbsDerivedState(RRFetchGun); }
\t\tiRRDisarmed = 3;
\t\tswitchAbsDerivedState(RRUnarmed);
\t\thandleEvent(InEvent ev) {
\t\t\tMsg_Sound: {
\t\t\t\tint iRRMine = 0;
\t\t\t\tif (ev.iSoundType == 24) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tiRRDisarmed = 0;
\t\t\t\t\tiRRTries = 0;
\t\t\t\t\tSystem.print("RRREARMED " # iRefThis);
\t\t\t\t\t// 47 is his target now, here: in a fight his own reaction (Guard's main handler) can replace the
\t\t\t\t\t// switch below in the same frame (test_disarm: RRRearm often never ran), and whatever state he gets then
\t\t\t\t\t// must know who shot the gun out of his hand
\t\t\t\t\tRRRearmTarget();
\t\t\t\t\tswitchAbsDerivedState(RRRearm);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 23) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tiRRDisarmed = 3;
\t\t\t\t\tswitchAbsDerivedState(RRUnarmed);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 22) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tfRRGunX = ev.fx;
\t\t\t\t\tfRRGunY = ev.fy;
\t\t\t\t\tfRRGunZ = ev.fz;
\t\t\t\t}
\t\t\t\tif (iRRMine == 0) { parentHandler(); }
\t\t\t}
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}

\t// R&R disarm: gun back in his hand slot - draw it (re-attaches that same item) and fight on
\tstate RRRearm() {
\t\tSystem.print("RRREARMSTATE " # iRefThis);
\t\tRRRearmTarget();\t// Guard.sdl: 47 is his target from now on (an event can switch his state before RRAfterRearm)
\t\t// the pick-up clip stands him up again (frames 20-45, 1 s); the stock crouch needs Crouch_Up
\t\tif (iRRPickAnim == 1) { sleep(1.0); }
\t\tif (iRRPickAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Up"); }
\t\tiRRPickAnim = 0;
\t\tdrawWeapon();
\t\tSystem.print("RRREARMDRAWN " # iRefThis);
\t\tRRAfterRearm();
\t\thandleEvent(InEvent ev) {
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}

\t// R&R disarm: his gun is gone (47 took it)
\tstate RRUnarmed() {
\t\tSystem.print("RRUNARMED " # iRefThis);
\t\tTrackLinkObj.StopMoving();
\t\tsleep(1000.0);
\t\thandleEvent(InEvent ev) {
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}
"""

REDIRECT = "if (iRRDisarmed > 0) { RRDisarmResume(); } // R&R disarm"
GATE_PULL = "if (iRRDisarmed == 0) { TrackLinkObj.PullWeapon(); } // R&R disarm: no second gun"

def _nl(text): return "\r\n" if "\r\n" in text else "\n"

def patch_being(text):
    if "iRRDisarmed" in text: return text
    nl = _nl(text)
    m = re.search(r"\n\tint\s+iDead;[^\n]*\n", text); assert m, "being iDead member"
    text = text[:m.end()] + BEING_MEMBER.replace("\n", nl) + text[m.end():]
    m = re.search(r"\n\tfunction OnPreAttacked\(\) \{\}[^\n]*\n", text); assert m, "being OnPreAttacked"
    return text[:m.end()] + BEING_FUNCS.replace("\n", nl) + text[m.end():]

def patch_man(text):
    if "RRDisarmHit" in text: return text
    nl = _nl(text)
    h = text.index("function HitByWeapon()")
    m = re.compile(r"\n([ \t]*)ActionOnAttacked\(\);").search(text, h); assert m, "man HitByWeapon ActionOnAttacked"
    ind = nl + m.group(1)
    rep = (ind + "if (iRRDisarmed > 0) { RRDisarmResume(); } // R&R disarm: back to fetching his gun" +
           ind + "if (iRRDisarmed == 0) {" + ind + "\tif (RRDisarmHit() == 0) { ActionOnAttacked(); }" + ind + "}")
    return text[:m.start()] + rep + text[m.end():]

def patch_armed(text):
    if "RRDisarmHit" in text: return text
    nl = _nl(text)
    m = re.search(r"\n\tbool\s+WeaponDrawn;[^\n]*\n", text); assert m, "Armed WeaponDrawn member"
    text = text[:m.end()] + ARMED_MEMBERS.replace("\n", nl) + text[m.end():]
    # drawWeapon: nothing while disarmed (the constructor's PullWeapon runs at spawn, before any hit: left alone)
    d = text.index("function drawWeapon()")
    m = re.compile(r"\n([ \t]*)TrackLinkObj\.PullWeapon\(\);").search(text, d); assert m, "drawWeapon PullWeapon"
    text = text[:m.start()] + nl + m.group(1) + GATE_PULL + text[m.end():]
    # fire*: no shots without a gun
    text = re.sub(r"(?<![\w.])TrackLinkObj\.(FireWeapon|AutoFireWeapon)\(", r"if (iRRDisarmed == 0) TrackLinkObj.\1(", text)
    text = re.sub(r"if \(iRRDisarmed == 0\) (TrackLinkObj\.\w+\([^;]*\);)", r"if (iRRDisarmed == 0) { \1 }", text)
    # the new functions before OnStrangulate; the states after every function, before the script's own handler
    # (GSC: a function after a state is a parse error, "Malformed global event handler statement")
    m = re.search(r"\n\tfunction OnStrangulate\(\)", text); assert m, "Armed OnStrangulate"
    text = text[:m.start()] + ARMED_FUNCS.replace("\n", nl) + text[m.start():]
    hs = list(re.finditer(r"\n\thandleEvent\(", text)); assert hs, "Armed handleEvent"
    at = hs[-1].start()
    return text[:at] + ARMED_STATES.replace("\n", nl) + text[at:]

GUARD_STATES = ("state AttackTarget()", "state Guard()", "state GuardAlert()", "state Attacked()")
GUARD_REARM = """
\t// R&R disarm: re-armed (rr_disarm.py) - at 47 if he is armed, else the stock reaction
\tfunction RRRearmTarget() {
\t\tif (TrackLinkObj.IsObjectArmed(iRefHitman)) { NewTarget(iRefHitman); }
\t}
\tfunction RRAfterRearm() {
\t\tif (TrackLinkObj.IsObjectArmed(iRefHitman)) {
\t\t\tSystem.print("RRREARMATTACK " # iRefThis);
\t\t\tNewTarget(iRefHitman);
\t\t\tswitchAbsDerivedState(AttackTarget);
\t\t}
\t\tswitchAbsDerivedState(Attacked);
\t}
"""

def patch_guard(text):
    if "R&R disarm" in text: return text
    nl = _nl(text)
    for st in GUARD_STATES:
        pos = 0
        while True:
            i = text.find(st, pos)
            if i < 0: break
            b = text.index("{", i) + 1
            m = re.compile(r"\n([ \t]*)\S").search(text, b)
            text = text[:b] + nl + m.group(1) + REDIRECT + text[b:]
            pos = b + len(REDIRECT)
    assert text.count(REDIRECT) >= 4, "Guard state entries"
    # after the re-arm: back at 47, the armed man who shot the gun out of his hand. The stock Attacked state attacks only
    # if 47 is in view as it starts - after the crouch he often faces away and then stood "tense" for his whole patience
    # (test_disarm --visible: 2 of 4 runs, 0 shots in 10 s, state Guard.Alert.Attacked throughout). AttackTarget hunts
    # 47 when he is out of sight. An unarmed 47: the stock reaction. GSC: functions before the first state.
    m = re.search(r"\n\tstate ", text); assert m, "Guard first state"
    text = text[:m.start()] + GUARD_REARM.replace("\n", nl) + text[m.start():]
    return text

def patch_other(text):
    """Personel01.sdl / Scientist.sdl: their own direct PullWeapon calls."""
    if "R&R disarm" in text: return text
    return re.sub(r"(?<![\w.])TrackLinkObj\.PullWeapon\(\);", GATE_PULL, text)

PATCHERS = {"being.sdl": patch_being, "man.sdl": patch_man, "armed.sdl": patch_armed, "guard.sdl": patch_guard,
            "personel01.sdl": patch_other, "scientist.sdl": patch_other}

def patch(tag, read, names):
    """read(member) -> bytes (current content). Returns {member: bytes} for the changed scripts, or {}."""
    out = {}
    for n in names:
        f = PATCHERS.get(os.path.basename(n).lower())
        if not f: continue
        t = read(n).decode("latin-1")
        t2 = f(t)
        if t2 != t: out[n] = t2.encode("latin-1")
    return out
