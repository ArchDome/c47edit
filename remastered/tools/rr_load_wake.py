"""Remastered and Restored: C3_1's hotel guests and C5_2's clones go on at once after a load (switch `load_wake`).

A load builds the level anew and then puts every character's script back into the state it had in the save (saves.rs set_state ->
gsc 0x0fc1c55e). That switch does not touch the time a sleeping script wakes at (vm +0xfb); only the end of an event handler sets it
to 0 (0x0fc1ca9d). So a man whose FRESH script is already in a long Sleep stands in his saved state and does nothing until that sleep
is over. Agent Smith stood 92 s that way (rr_smith_escape.py, 2026-12-25). Of all level scripts only these also start in one:
  C3_1 HotelGuest.sdl  Room -> StartPause: one sleep of 0..120 s, for every guest on every load
  C5_2 Clone.sdl       RegisterMe: while(1) sleep(100), the clones already let out too
  C1_3 (WaitForSignal, WaitForStartSignal): not here, done with the C1_4 work (tasks/notes/load-wake.md)
Now the same waits in short sleeps: a guest still stays 0..120 s in his room, but the script looks up every second.
"""
GUEST = "Scripts/C3_BudapestHotel/HotelGuest.sdl"
CLONE = "Scripts/C5_Sanitarium/Clone.sdl"

GUEST_OLD = "\tstate StartPause() {\n\t\tsleep(System.RandomZO()*120.0);\n\t\tswitchState(Idle);\n"
GUEST_NEW = ("\tstate StartPause() {\n"
             "\t\t// R&R load_wake: was one sleep(System.RandomZO()*120.0); a loaded game puts his saved state back meanwhile\n"
             "\t\tint iRRPause = System.RandomZO()*120.0;\n"
             "\t\twhile(iRRPause > 0) {\n\t\t\tsleep(1.0);\n\t\t\tiRRPause = iRRPause - 1;\n\t\t}\n"
             "\t\tswitchState(Idle);\n")
CLONE_OLD = "\"MSG_CLONEREADY\", iRefThis);\n\t\twhile(1)\n\t\t{\n\t\t\tsleep(100);\n"
CLONE_NEW = "\"MSG_CLONEREADY\", iRefThis);\n\t\twhile(1)\n\t\t{\n\t\t\tsleep(0.25);      // R&R load_wake: was 100; a loaded game puts his saved state back meanwhile\n"
PATCHES = {"C3_1": (GUEST, GUEST_OLD, GUEST_NEW), "C5_2": (CLONE, CLONE_OLD, CLONE_NEW)}

def patch_text(tag, t):
    _, old, new = PATCHES[tag]; nl = "\r\n" if "\r\n" in t else "\n"
    old = old.replace("\n", nl)
    if t.count(old) != 1: return t                     # build_mod's got() says NOT APPLIED
    return t.replace(old, new.replace("\n", nl))

def patch(tag, read):
    """read(zip member) -> bytes. Returns {member: bytes}."""
    if tag not in PATCHES: return {}
    m = PATCHES[tag][0]
    return {m: patch_text(tag, read(m).decode("latin-1")).encode("latin-1")}
