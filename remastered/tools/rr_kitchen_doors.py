"""Remastered and Restored: C1_4 - the kitchen back-exit doors are never locked (switch `kitchen_doors_open`).

Playtest 009 (owner): "Lee Hong's restaurant: the kitchen back-exit doors must never be locked." Stock C1_4_Lei.sdl
holds three door refs (refDoor1..3, "door at kitchen backyard") and, in state CutSeq_Ladder, makes them stuck
(ProtectStart sent to each door, Lei is the protector) while the goodbye cut sequence plays; ProtectEnd after. A door
under protection answers the player's use with "Locked" - the exit is shut for the length of the sequence, and for good
if the sequence never reaches its ProtectEnd (a skipped / interrupted ladder sequence, a reload in the middle).
Lei's own ProtectDoor / UnprotectDoor functions are used for these three doors only, so both become no-ops: no
ProtectStart is ever sent to a kitchen door. (Her OnDead UnProtectDoor calls stay harmless.)
"""
MEMBER = "Scripts/C1_HongKong/C1_4_Lei.sdl"

OLD = """		TrackLinkObj.SendCommand_i(rDoor,"ProtectStart", iRefThis);"""
NEW = """		// R&R (rr_kitchen_doors.py): the kitchen back-exit doors are never locked: no ProtectStart
		ip.uprintf( "LEI: ProtectDoor skipped" );"""

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    old = OLD.replace("\n", nl)
    assert t.count(old) == 1, "Lei ProtectDoor not as expected"
    return t.replace(old, NEW.replace("\n", nl))

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
