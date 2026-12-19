"""Remastered and Restored: C5_1 - the orderly's directions line plays out (switch `portier_line`).

Playtest 040 (owner): after "Dr. Kovacs' office is upstairs..." the orderly (SP_Portier) says a last line about going
across the operating theatre ("Go across the operating theater to see Dr. Kovacs on the 2nd floor." =
C5_1/Dialog/Guard/Information/4G). The subtitle flashed up but the voice was cut off almost at once.

Cause (stock SP_Portier.sdl, state GotoLobby): the line is started with Dialog.ShowText, then a wait loop that was
meant to hold it for 4 s or until 47 walks off:
    float etime = system.getTime() + 4.0;
    while(etime < system.getTime()) { ... }          <- the test is the wrong way round: false at once
    Dialog.RemoveText();                              <- so the line is removed (and its voice stopped) immediately
Both the iZone1/2/3 branch and the else branch have it. Dialog.ShowText returns the line's length (WakeUp uses
`sleep(fTime)` the same way), so now the state sleeps that long before RemoveText. The line before it (3G, "office is
upstairs") is held the same way while he walks to the *ShowWay spot: the walk may be shorter than the line.
"""
MEMBER = "Scripts/C5_Sanitarium/5_1/SP_Portier.sdl"

LOOP = """			float etime = system.getTime() + 4.0;
			while(etime < system.getTime()) {
				if (GeomObj.GetDistanceToObject(iRefHitman) > 4.0) {
					break;
				}
			}
"""
LOOP_ELSE = LOOP.replace("float etime", "etime")
SHOW4 = """			Dialog.ShowText("C5_1/Dialog/Guard/Information/4G");
"""
NEW4 = """			// R&R (rr_portier_line.py): the stock wait loop never ran, so the line was removed at once; hold it for its length
			float fRRt4 = Dialog.ShowText("C5_1/Dialog/Guard/Information/4G");
			system.print("RRPORTIER 4G start " # fRRt4);
			sleep(fRRt4);
			system.print("RRPORTIER 4G end");
"""
NEW4_ELSE = NEW4.replace("float fRRt4", "fRRt4")

OLD3 = """		Dialog.ShowText("C5_1/Dialog/Guard/Information/3G");				//Dr. Kovac's office is upStairs...
		WalkToNamedLocation("*ShowWay");
"""
NEW3 = """		float fRRt3 = Dialog.ShowText("C5_1/Dialog/Guard/Information/3G");				//Dr. Kovac's office is upStairs...
		float fRRe3 = system.getTime() + fRRt3;
		system.print("RRPORTIER 3G start " # fRRt3);
		WalkToNamedLocation("*ShowWay");
		if (system.getTime() < fRRe3) {
			sleep(fRRe3 - system.getTime());       // R&R: let the line finish if the walk was shorter
		}
		system.print("RRPORTIER 3G end");
"""

# RR_PORTIER_PROBE=1 in the build environment: the stock script plus only the RRPORTIER prints (the "before" run of
# tests/test_portier_line.py; the stock wait loop is kept, so the line is removed at once)
PROBE4 = """			Dialog.ShowText("C5_1/Dialog/Guard/Information/4G");
			system.print("RRPORTIER 4G start stock");
"""
PROBE_END = """			system.print("RRPORTIER 4G end");
			Dialog.RemoveText();		
"""

def patch_probe(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    assert t.count(SHOW4) == 2
    t = t.replace(SHOW4, PROBE4)
    old = "\t\t\tDialog.RemoveText();\t\t\n"
    assert t.count(old) == 2
    t = t.replace(old, PROBE_END)
    return t.replace("\n", nl)

def patch_text(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    # the if-branch (float etime) first, then the else branch (etime already declared)
    for old, new in (((SHOW4 + LOOP), NEW4), ((SHOW4 + LOOP_ELSE), NEW4_ELSE), (OLD3, NEW3)):
        assert t.count(old) == 1, ("SP_Portier.sdl not as expected", old[:60], t.count(old))
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch(read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    import os
    if os.environ.get("RR_PORTIER_PROBE"):
        return {MEMBER: patch_probe(read(MEMBER).decode("latin-1")).encode("latin-1")}
    return {MEMBER: patch_text(read(MEMBER).decode("latin-1")).encode("latin-1")}
