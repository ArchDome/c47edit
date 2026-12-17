"""Remastered and Restored: C2_2 - the pier's second ladder can be climbed (switch `pier_ladder`).

Playtest 030 snapshot 015 (owner: "a ladder 47 can't climb"; the F12 snapshot names the level C2_1, the scene is C2_2,
group C2-2_Pier_01). The pier has two identical platforms with a ladder each: PierPlatform6_00 / Ladder6_00 at z -4845 and
PierPlatform6_01 / Ladder6_01 at z +4755 (the platform and ladder objects are copies, 9600 apart). 47 climbs the first: a
ZSHAPE "T1Guide_Stairs_01" (Routs ZSHAPE_T1GuideControler, no mesh) at (-8478, 760, -4755), 90 units in front of the ladder,
is the guide the engine's ladder grab uses (T1Guide* shapes, see tasks/notes/fp-third-person.md). The second platform has no
guide - the stock level simply lacks it - so 47 stands in front of the ladder and nothing happens.
apply() copies the guide (clone_subtree: same shape data, same routine) as T1Guide_Stairs_02 into the same group, moved the
same 9600 along z as the ladder copy. Nothing references a guide by id (tools/tests/test_pier_ladder.py checks the data)."""
import struct

GROUP = "C2-2_Pier_01"
SRC = "T1Guide_Stairs_01"
NEW = "T1Guide_Stairs_02"
DZ = 9600.0                       # Ladder6_01 minus Ladder6_00 (local positions are equal; the platforms are 9600 apart in z)

def apply(lv, tag):
    """Returns 1 if the second guide was added, else 0 (other level, already there, or no pier)."""
    if tag != "C2_2": return 0
    guides = [o for o in lv.objects if o.name == SRC and o.path[-1:] == [GROUP]]
    if len(guides) != 1 or any(o.name == NEW and o.path[-1:] == [GROUP] for o in lv.objects): return 0
    import c47_handmade_split as H
    src = guides[0]
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, lv.header(src.hoff)[4])
    new = lv.clone_subtree(src, NEW)
    H._set_place(lv, new, pos=(pos[0], pos[1], pos[2] + DZ))
    lv.dirty.add(new)
    return 1
