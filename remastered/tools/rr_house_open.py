"""Remastered and Restored: C1_4 - nobody locks Lee Hong's house (switch house_stays_open; owner, 2026-12-25: "The doors shouldn't be locked
when Lee hong dies ... The player should be free to leave").

Stock: a door is locked by "ProtectStart" with a protector's ref; it keeps a list of protectors and stays shut for 47 while one of
them exists, also a dead one (HitmanDlc 0x0fcc69a7: ProtectEnd takes the ref in its argument off that list, whoever sends it).
Two scripts lock the house's front double door (rHQDooor) and nobody ever opens it again:
  C1_4_PatrolGuardLeader   20 to 30 s after Lee Hong's death. Taken out; his message to the guards stays.
  C1_4_AlarmGuard          a guard who found a body runs to the house and locks it, before or after the death. Taken out, with the message that
                           the house has been locked; he still runs there, warns Lee Hong and calls the others to their posts.
A first version let the leader lock and unlock it, on a message from the alarm guard; in the game that message never reached him (12-25).
Checked: every other lock of the level (Lei's roof door and kitchen doors, the pimp's, the hall room's, the safes) has nothing to do with him.
"""
D = "Scripts/C1_HongKong/"
LEADER, ALARM = D + "C1_4_PatrolGuardLeader.sdl", D + "C1_4_AlarmGuard.sdl"

DEATH_LOCK = '				TrackLinkObj.SendCommand_i(rHQDooor, "ProtectStart", iRefThis);\n'
A_LOCK = '		ip.uprintf("Locking door!");\n		ProtectDoor(rDoor);\n		bLockedDoor = true;\n'
A_NEW = '		System.print("RRHOUSE warned, not locked");		// R&R: the house stays open (rr_house_open.py)\n'
A_TEXT = '''		if (TrackLinkObj.GetSharedval_i("TriadLeaderDead") == 0)
			TrackLinkObj.DisplayInfo( "AllLevels/Info/HQHasBeenLocked", 1, 0.0, 0.0, 0.0 );
'''


def _cut(t, *edits):
    nl = "\r\n" if "\r\n" in t else "\n"; t = "\n".join(x.rstrip() for x in t.replace("\r\n", "\n").split("\n"))
    for a, b in edits:
        if t.count(a) != 1: raise AssertionError("rr_house_open: %d x %r" % (t.count(a), a[:50]))
        t = t.replace(a, b)
    return t.replace("\n", nl)


def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {LEADER: _cut(read(LEADER).decode("latin-1"), (DEATH_LOCK, "")).encode("latin-1"),
            ALARM: _cut(read(ALARM).decode("latin-1"), (A_LOCK, A_NEW), (A_TEXT, "")).encode("latin-1")}
