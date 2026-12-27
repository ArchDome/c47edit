"""Switch water_walls (playtest 004: "remove invisible walls that stop bodies - the catwalk above the fountain (C1_4),
rivers, the sides of the Rotterdam port"; then "remove them for 47 too; by river I mean water in general, e.g. C4_1
and Lee Hong's garden; walking into water should do whatever the game does with water").

The walls are ZSTDOBJ boxes with NoWalk 1 + Invisible 1 (tools/scratch/list_invisible.py, water_walls_scan.py); the
same box stops 47 and bodies (no property tells them apart). They are moved 5 km below the level (deleting objects would renumber
every reference). NOT 10 km, as up to 2026-12-26: the game's death scene stands at y -1,000,000, a room's box grows with what is in it,
and in C2_1 the dead 47 there counted as inside C2-1_HarbourSection_01, a room nobody was looking at: the scene had no 47 in it. Which ones (tools/scratch/water_probe.py, what 47 meets
on the other side):
  C1_4  VIPFountain NoWalk_01 / NoWalk_02_Balcony: the box beside the catwalk and the one over the basin (a body
        knocked off the catwalk landed on it 5 m up; put over the edge, 47 drops ~6 m and walks on); GardenBalcony NoWalk_01 / NoWalk_02: Lee Hong's garden stream (its bed
        is made see-through too - deep_bed below); TriadLeaderHQOutside NoWalk_01-21 along the sea, except
        NoWalk_13 (the gap at the escape boat), NoWalk_19 / 20 (the HQ's upper-floor balcony, no water below) and
        NoWalk_01 / 21 (the cliff on the far right of the entrance; kept since 2026-12-25).
        GiantColiBox_01 (the 17 m wall at the waterfall) stays: it is the garden's edge, not a water edge.
  C2_1  every NoWalkBox_* of the harbour and warehouse quays (59).
  C2_2  every NoWalkBox_* of the harbour sections and piers (78); the ship's deck Edge1-4 stay (the ship's rail).
  C4_1, C4_2, C4_3 (the same river, C4_1_River.zip): the river tiles' ColiBox_01 / NoDraw_DeathBox_01 (one box over
        each tile's water, -2..10 m). The bridges' small ColiBox_02-08 and the level's C4-1__ColiBoxes stay.
  C3_1's roof-pool NoHero_01 stays: it is the glass roof over the pool, not a water edge (47 falls 14 m into the
        pool and can't move there).
What 47 does without them (tools/scratch/walkoff_probe.py): at the Rotterdam quays and the C1_4 catwalk he stopped at the
edge as before, so only bodies go over there. (Not a rule of the engine: he walks off the garden drain's sill, 2026-12-25.) Where the
ground slopes into the water he walks in: the C1_4 sea and the C4 river have no floor under the water, he falls
through the world - the game has no water; Lee Hong's garden stream had a bed 2.5-3.3 m under the water that he could
not climb out of, so it gets none either. The VIP fountain is a shallow pool at floor level: he walks in and out. c47menu's Drown=1
(plugins/c47menu/src/drown.rs) ends that fall: he drowns (death screen, as a fatal hit). Bodies sink out of sight,
except in C2_2, whose harbour water is a floor (Background 1): bodies float there, as the game made it.
"""
import struct
from c47_handmade_split import SUNK

DOWN = -SUNK              # 5 km (see above)
HQ_KEEP = {"NoWalk_13", "NoWalk_19", "NoWalk_20",
           # the cliff on the far right of the entrance: back since 2026-12-25 (owner). 02, the corner beside the bridge, stays
           # open on purpose: the way down to the rocks from the right (rr_garden_route.py; the owner walked that slope both ways)
           "NoWalk_01", "NoWalk_21"}
RIVER = ("C4-1_River", "C4-1_Bridge")

def targets(tag, o):
    """True if object o of level `tag` is one of the water walls."""
    par = o.path[-1] if o.path else ""
    if tag == "C1_4":
        if par == "C1-4_VIPFountain": return o.name in ("NoWalk_01", "NoWalk_02_Balcony")
        if par == "C1-4_GardenBalcony": return o.name in ("NoWalk_01", "NoWalk_02")
        if par == "C1-4_TriadLeaderHQOutside": return o.name.startswith("NoWalk_") and o.name not in HQ_KEEP
        return False
    if tag == "C2_1": return o.name.startswith("NoWalkBox_") and par.startswith(("C2-1_HarbourSection_", "C2-1_WareHouseArea_"))
    if tag == "C2_2": return o.name.startswith("NoWalkBox_") and par.startswith(("C2-2_HarbourSection_", "C2-2_Pier_"))
    if tag in ("C4_1", "C4_2", "C4_3"): return o.name in ("ColiBox_01", "NoDraw_DeathBox_01") and par.startswith(RIVER)
    return False

def deep_bed(tag, o):
    """Lee Hong's garden stream bed: the channel is 3-4 m below the banks and its water 2.5-3.3 m deep, with banks too
    steep to walk back up - 47 walking in was trapped down there. Like the other deep water it gets no floor:
    Background 0 (the solid flag - what stops 47 at a wall and holds him up on a floor; NoWalk 1 changes nothing
    for him), as C2_1's harbour water and the sea: he sinks through and drowns, bodies sink out of sight."""
    return tag == "C1_4" and (o.path[-1:] == ["C1-4_GardenBalcony"]) and o.name.startswith("River floor_")

def sea_plane(tag, o):
    """C1_4's sea: OceanWater is one flat sheet at y -687 (Background 0 already) with NoWalk 1, and that alone held 47
    up: he waded in, stood on the sheet and never drowned (the level has no sea bed - nothing else covers the water
    below it). NoWalk 0 lets him through (own DBL, it is the only user of its block anyway)."""
    return tag == "C1_4" and o.classname == "ZSTDOBJ" and o.name == "OceanWater" and o.path[-1:] == ["C1-4_TriadLeaderHQOutside"]

def own_dbl(lv, o):
    """Give o its own property block: DBLs are shared (the stream bed's with 4296 other objects) and c47spk's save
    writes a shared block from the first object that has it, so an edit on a later sharer would be lost - and on the
    first it would change every sharer."""
    import copy
    if sum(1 for x in lv.objects if x.dbloff == o.dbloff) > 1:
        o.dbl = copy.deepcopy(o.dbl); o.dbloff = max(x.dbloff for x in lv.objects) + 1
    lv.dirty.add(o)

def apply(lv, tag):
    """Moves the water walls of level `tag` (e.g. "C2_1") 5 km down (and opens the garden stream's bed).
    Returns how many walls."""
    import c47_handmade_split as H
    sopp = lv.root.find("SOPP"); n = 0
    for o in lv.objects:
        if o.classname != "ZSTDOBJ": continue
        if targets(tag, o) and o.get("NoWalk") == 1 and o.get("Invisible") == 1:
            pos = struct.unpack_from("<3f", sopp.maindata, lv.header(o.hoff)[4])
            if pos[1] < -DOWN / 2: continue                       # already down
            H._set_place(lv, o, pos=(pos[0], pos[1] - DOWN, pos[2])); n += 1
        elif sea_plane(tag, o) and o.get("NoWalk") == 1:
            own_dbl(lv, o); o.set("NoWalk", 0)
        elif deep_bed(tag, o) and o.get("Background") == 1:
            own_dbl(lv, o); o.set("Background", 0)
    return n

def harbour_floor(tag, o):
    """C2_2's harbour water: WaterTop_NN / WaterBottom_NN (the two sheets of each water tile, under the HarbourSection_ and
    Pier_ groups) are Background 1 = solid, a floor 3.7 m under the quay: items and bodies stop on the water (playtest 007).
    C2_1's tiles are Background 0 already (things fall through)."""
    return (tag == "C2_2" and o.classname == "ZSTDOBJ" and o.name.startswith(("WaterTop_", "WaterBottom_"))
            and o.path[-1:] and o.path[-1].startswith(("C2-2_HarbourSection_", "C2-2_Pier_")) and o.get("Background") == 1)

def water_surface(tag, o):
    """The open water's surface sheets of every water level (Background 0 already; they keep BlockSight 1, see clear_water):
    C1_4 the sea (OceanWater) and Lee Hong's garden stream (River Surface); C2_1 / C2_2 the harbour tiles (WaterTop_ /
    WaterBottom_); C4_1-C4_3 the river tiles (C4-1_River*, RiverBend*, Bridge_* groups: River_*_Waves*). Not the beds
    (the garden stream's River floor: a gun lies on the bed under the water), the waterfall or the pools."""
    if o.classname != "ZSTDOBJ" or o.get("Background") != 0: return False
    par = o.path[-1] if o.path else ""
    # the sewers (12-24): the water is a see-through sheet 20 cm (street sewer) / 50 cm (Lee Hong's basement) over a solid
    # bed; 47 wades through it, a dropped gun hung on top. Not C1_3's sewer #0 / #1: no bed mesh under #0's sheet.
    if o.name.startswith("Water_Sewer_") and par == "C1-3_Section_Sewer_01": return True
    if tag == "C1_4" and o.name.startswith("SewerWater_") and par.startswith("C1-4_Basement_Sewer_01"): return True
    if tag == "C1_4":
        return (o.name == "OceanWater" and par == "C1-4_TriadLeaderHQOutside") or \
               (o.name.startswith("River Surface") and par == "C1-4_GardenBalcony")
    if tag == "C2_1": return o.name.startswith(("WaterTop_", "WaterBottom_")) and par.startswith(("C2-1_HarbourSection_", "C2-1_WareHouseArea_"))
    if tag == "C2_2": return o.name.startswith(("WaterTop_", "WaterBottom_")) and par.startswith(("C2-2_HarbourSection_", "C2-2_Pier_"))
    if tag in ("C4_1", "C4_2", "C4_3"): return o.name.startswith("River_") and "Waves" in o.name and par.startswith(RIVER + ("C4-1_RiverBend",))
    return False

def clear_water(lv, tag):
    """Q48 (owner, playtest 041, C2_2: "The gun still floats on the water"): the water surfaces stop holding dropped,
    thrown and disarmed guns (BlockSight 0, own DBL each). A woken item's rigid body (HitmanDlc 0xfe69c30) collides
    with what its scene query 0xfe827b0 / 0xfe82c20 returns: geoms with any of the flag bits 0x800011 (geom +0x3c;
    0x1 = Background, 0x10 = BlockSight, 0x2 = Shot) that are in the rooms the renderer is drawing (+0x3c 0x102000,
    i.e. near 47). Every open water sheet is Background 0 but BlockSight 1, so a gun that 47 (or a guard) lets go of from
    the quay or the bank lands on the water and stays there; a gun dropped while 47 himself falls into the water sank,
    because by then the sheets were out of his drawn rooms (tools/scratch/water_sheet_flags.py,
    tools/tests/test_water_guns.py; tasks/notes/water-guns-q48.md). Shot stays as it is (bullets still hit the water).
    Returns how many sheets changed."""
    n = 0
    for o in lv.objects:
        if water_surface(tag, o) and o.get("BlockSight") == 1:
            own_dbl(lv, o); o.set("BlockSight", 0); n += 1
    return n

def open_floor(lv, tag):
    """Switch water_splash (data half): the C2_2 harbour water is no floor any more (Background 0, own DBL each: the tiles
    share their property blocks). Everything dropped, thrown or knocked into the harbour sinks through it like in C2_1 and the
    sea / rivers of the other levels; 47 falling in is ended by c47menu's Drown. Returns how many sheets changed."""
    n = 0
    for o in lv.objects:
        if harbour_floor(tag, o):
            own_dbl(lv, o); o.set("Background", 0); n += 1
    return n
