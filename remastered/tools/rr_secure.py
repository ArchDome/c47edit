"""Remastered and Restored: guards secure loose guns (stage 4 of the throwing; feature `throw_any`, c47menu secure_gun.rs).

Blood Money's "secure the weapon" rule is in its mission scripts and not decoded; C47's own simple rule: an idle guard who
sees a loose gun (thrown, dropped, disarmed) walks to it, picks it up, carries it to the nearest storage spot of the level
and puts it there. The plugin finds the guns and does the item work (secure_gun.rs); this patch is the walking.

Patched into the shared Guard.sdl of each level, next to rr_coin's case 21 (so it runs after rr_coin):
  - Msg_Sound type 25 (c47menu: "a loose gun lies at fx fy fz"): an idle guard (iStatus 0) who does not have 47 as a target
    answers with scene int RR_SecAck = his ref and goes to RRSecureGun; others ignore it (the plugin asks the next guard).
  - RRSecureGun: walks to the gun, crouches, scene int RR_SecPickReq = his ref. Msg_Sound 26 = the plugin re-parented the gun
    under him -> RRSecureStore; 27 / nothing in 4 s = it is gone -> back to the post (Alert.StandDown).
  - RRSecureStore: stands up, walks to the storage spot (RRPickStorage: the spot of STORAGE[level] nearest the gun; none ->
    his post, GuardPoint), crouches, scene int RR_SecPutReq = his ref (the plugin puts the gun down at his feet), stands up,
    back to the post.
  - Script log: RRSEC / RRSECPICK / RRSECSTORE / RRSECPUT <ref>.
STORAGE: per level, world positions (x, y, z cm) of places where a guard puts a gun (an armoury shelf, the guard room); a level
with no entry uses each guard's own post. The list is data, not engine: add spots as walkthroughs give them.
He bends down with RR_PickUp_Gun (47's pick-up clip, rr_pickup_anim.py, in the level when `disarm` is on). No guard skeleton has
Crouch_Down / Crouch_Up: until 2026-12-25 he took and put down the gun standing straight; they are only the fallback now.
GSC: separate ifs, no else-if chains; a function after a state is a parse error (rr_disarm notes).
"""
import os, re
import rr_small_talk

# level tag (build_mod's `tag`, e.g. "C1_2") -> [(x, y, z), ...] in cm. Empty = guards use their own post.
STORAGE = {
    # C1_4: Storage07, the storage room beside the Bar2 / lobby bar (floor y 100; pathfinder leaf, flat). Proposal: tasks/notes/gun-storage-proposal.md
    "C1_4": [(-223, 100, 2778)],
}

MEMBERS = """
\t// R&R secure gun (rr_secure.py)
\tfloat\tfRRSecX;
\tfloat\tfRRSecY;
\tfloat\tfRRSecZ;
\tfloat\tfRRStX;
\tfloat\tfRRStY;
\tfloat\tfRRStZ;
\tint\t\tiRRHaveSt;
\tint\t\tiRRSecAnim;\t// 1 = he bent down with 47's pick-up clip (it stands him up again by itself)
"""

FUNC = """
\t// R&R secure gun: the storage spot nearest the gun (none listed: his post)
\tfunction RRPickStorage() {
\t\tiRRHaveSt = 0;
\t\tfloat fRRBest = 1000000000.0;
\t\tfloat fRRdx;
\t\tfloat fRRdz;
\t\tfloat fRRd;
%(spots)s\t}

"""
SPOT = """\t\tfRRdx = fRRSecX - %(x).1f;
\t\tfRRdz = fRRSecZ - %(z).1f;
\t\tfRRd = fRRdx * fRRdx + fRRdz * fRRdz;
\t\tif (fRRd < fRRBest) {
\t\t\tfRRBest = fRRd;
\t\t\tfRRStX = %(x).1f;
\t\t\tfRRStY = %(y).1f;
\t\t\tfRRStZ = %(z).1f;
\t\t\tiRRHaveSt = 1;
\t\t}
"""

CASE = """						case 25: { // R&R secure gun (c47menu secure_gun.rs)
							if (iStatus == 0) {
								if (!IsTarget(iRefHitman)) {
									fRRSecX = ev.fx;
									fRRSecY = ev.fy;
									fRRSecZ = ev.fz;
									System.print("RRSEC " # iRefThis);
									Com.SetSceneInt("RR_SecAck", iRefThis);
									switchAbsDerivedState(RRSecureGun);
									musthandle = true;
								}
							}
						}
"""

STATES = """
\t// R&R secure gun: walk to the loose gun, crouch, ask the plugin to put it in his arms
\tstate RRSecureGun() {
\t\tiStatus = 0;
\t\tUnLockAim();
\t\tint iRRPath = WalkToAbsLocationWait(fRRSecX, fRRSecY, fRRSecZ);
\t\tiRRSecAnim = 0;
\t\tif (TrackLinkObj.PlayAnim("RR_PickUp_Gun")) { iRRSecAnim = 1; }
\t\tif (iRRSecAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Down"); }
\t\tsleep(0.8);
\t\tSystem.print("RRSECPICK " # iRefThis);
\t\tCom.SetSceneInt("RR_SecPickReq", iRefThis);
\t\tsleep(4.0);
\t\tif (iRRSecAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Up"); }
\t\tsleep(0.6);
\t\tswitchAbsDerivedState(Alert.StandDown);
\t\thandleEvent(InEvent ev) {
\t\t\tMsg_Sound: {
\t\t\t\tint iRRMine = 0;
\t\t\t\tif (ev.iSoundType == 26) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tswitchAbsDerivedState(RRSecureStore);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 27) {
\t\t\t\t\tiRRMine = 1;
\t\t\t\t\tswitchAbsDerivedState(Alert.StandDown);
\t\t\t\t}
\t\t\t\tif (ev.iSoundType == 25) { iRRMine = 1; }
\t\t\t\tif (iRRMine == 0) { parentHandler(); }
\t\t\t}
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}

\t// R&R secure gun: carry it to the storage spot and put it down
\tstate RRSecureStore() {
\t\tiStatus = 0;
\t\tif (iRRSecAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Up"); }
\t\tsleep(1.0);
\t\tSystem.print("RRSECSTORE " # iRefThis);
\t\tRRPickStorage();
\t\tif (iRRHaveSt > 0) {
\t\t\tint iRRPath = WalkToAbsLocationWait(fRRStX, fRRStY, fRRStZ);
\t\t}
\t\tif (iRRHaveSt == 0) {
\t\t\tWalkToRefLocationWait(GuardPoint);
\t\t}
\t\tiRRSecAnim = 0;
\t\tif (TrackLinkObj.PlayAnim("RR_PickUp_Gun")) { iRRSecAnim = 1; }
\t\tif (iRRSecAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Down"); }
\t\tsleep(0.8);
\t\tSystem.print("RRSECPUT " # iRefThis);
\t\tCom.SetSceneInt("RR_SecPutReq", iRefThis);
\t\tsleep(1.0);
\t\tif (iRRSecAnim == 0) { TrackLinkObj.PlayAnim("Crouch_Up"); }
\t\tsleep(0.6);
\t\tswitchAbsDerivedState(Alert.StandDown);
\t\thandleEvent(InEvent ev) {
\t\t\tMsg_Sound: {
\t\t\t\tif (ev.iSoundType != 25) {
\t\t\t\t\tif (ev.iSoundType != 26) {
\t\t\t\t\t\tif (ev.iSoundType != 27) { parentHandler(); }
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t\tUnknownEvent: { ParentHandler(); }
\t\t}
\t}
"""

def _nl(text): return "\r\n" if "\r\n" in text else "\n"

def patch_guard(tag, text):
    if "R&R secure gun" in text: return text
    nl = _nl(text)
    fix = lambda s: s.replace("\n", nl)
    m = re.search(r"\n\tint\s+rDeadBody;[^\n]*\n", text); assert m, "Guard rDeadBody member"
    text = text[:m.end()] + fix(MEMBERS) + text[m.end():]
    m = re.search(r"\n\tfunction GoToGuardPoint\(\)", text); assert m, "Guard GoToGuardPoint"
    spots = "".join(SPOT % {"x": x, "y": y, "z": z} for (x, y, z) in STORAGE.get(tag, []))
    text = text[:m.start()] + fix(FUNC % {"spots": spots}) + text[m.start():]
    k = text.find("case 21: { // R&R coin"); assert k >= 0, "rr_coin case 21 (rr_secure runs after rr_coin)"
    k = text.rfind("\n", 0, k) + 1
    text = text[:k] + fix(CASE) + text[k:]
    hs = list(rr_small_talk.MAIN_HANDLER.finditer(text)); assert hs, "Guard handleEvent"
    at = hs[-1].start() + 1
    return text[:at] + fix(STATES) + text[at:]

def patch(tag, read, names):
    """read(member) -> bytes (current content, after rr_coin). Returns {Guard.sdl member: bytes} or {}."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "guard.sdl":
            t = read(n).decode("latin-1")
            if "R&R secure gun" not in t: out[n] = patch_guard(tag, t).encode("latin-1")
    return out
