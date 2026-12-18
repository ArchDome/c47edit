"""Remastered and Restored: per-level distance fog colour (switch `fog_colours`, playtest 032).

Owner (playtest 032): "in the jungle levels the fog is a white color, but I think it should be green, and that would help
it blend in a little better."

Where the fog colour comes from (2026-12-17, worktree agent-afc5c4547ddf189ed):
  - Every level's Pack.SPK has a ZDEF block of scene globals (declared in HitmanDlc's camera control:
    "long CameraBackColor[3]={0,0,0}", next to CameraNear / CameraFar / CameraFogBegin / CameraFogFull). The camera
    control reads it at start-up (HitmanDlc 0xfce3eb1: packed 0xRRGGBB into control+0x1d8) and hands it to the gameplay
    camera (MouseConCam +0x18e, vfunc 0x374); the camera also draws its background quad in it (0xfd55f40).
  - It IS the distance fog colour: C4_1 with CameraBackColor patched to (0, 200, 0) turned every distant tree bright
    green (tools/test-results/fogprobe/C4_1_green_view.png). Poking MouseConCam +0x18e at run time changes nothing (the
    renderer took its copy at start-up), and RenderOpenGL's glFog cache (0xfbbd64f) stays black / 0..8000 in play:
    the visible fog is not that GL fog state.
  - The ZCAMERA objects' own BackCol members are not it for gameplay (MouseConCam's is 50,50,50 in every level), except
    cutscene cameras named "*_OverrideBackCol", which copy theirs (white, 255) onto the main camera while they run.
  - Stock values: C4_1 / C4_2 / C4_3 (36, 42, 28) a near-black olive; C2_1 (0, 0, 0); C1_2 (54, 62, 70).

apply(lv, tag) rewrites the three longs in place (same size) for the levels in COLOURS. The C2_1 entry keeps it black
(already the stock value: 7e08b40's C2_1 "hazeblack" only acts inside c47gfx's DepthHaze; the engine fog there was
black all along).

Playtest 034 ("distant fog might be a little too green, it might be nice if as I adjust the color grade the fog color
shifts too"): the jungle green is no longer baked in. C4_1..C4_3 keep their stock colour here, and c47gfx shifts it at
run time with the grade strength (post.rs fog_follow: BeginView reads the camera's colour at +0x18e on every view, so a
write just before it sets that frame's fog). JUNGLE_SHIFT mirrors post.rs FOG_SHIFT[4] (the shift at 100 %).
"""
import re, struct

JUNGLE_STOCK = (36, 42, 28)                    # C4_1..C4_3's own CameraBackColor
JUNGLE_SHIFT = (6, 24, 7)                      # c47gfx FOG_SHIFT[4]: 100 % -> (42, 66, 35), 200 % -> (48, 90, 42)
JUNGLE = (46, 82, 40)                          # the 032 baked colour (history; no longer applied)
COLOURS = {"C2_1": (0, 0, 0)}
DECL = b"long CameraBackColor[3]"
# a long[3] in a DBL: type byte 0x83 (int, first of an array) then 0x43 / 0x43 (int, continued), 4 bytes each
TRIPLE = re.compile(rb"\x83([\x00-\xff]{4})\x43([\x00-\xff]{4})\x43([\x00-\xff]{4})")

def find(lv):
    """(ZDEF chunk, offset of the 0x83 byte in its value block, [r, g, b]) of CameraBackColor, or None."""
    z = lv.root.find("FEDZ")                          # ZDEF: multi-data [0] member names "...,CameraFOV,CameraBackColor,...",
    if z is None or not z.has_multi or len(z.multidata) < 3: return None   # [1] their values (a DBL), [2] the declarations
    names, vals, decl = z.multidata[:3]
    if DECL not in decl or b"CameraBackColor" not in names.split(b"\0")[0].split(b","): return None
    # CameraBackColor is the only long[3] among the values (the rest: refs, doubles, a Color)
    hits = [(m.start(), [struct.unpack("<i", m.group(n))[0] for n in (1, 2, 3)]) for m in TRIPLE.finditer(vals)]
    hits = [h for h in hits if all(0 <= x <= 255 for x in h[1])]
    return (z, hits[0][0], hits[0][1]) if len(hits) == 1 else None

def get(lv):
    f = find(lv)
    return tuple(f[2]) if f else None

def apply(lv, tag, colours=None):
    """Returns a note ("fog colour 36,42,28 -> 46,82,40") or "" (level not in the table, not found, already so)."""
    want = (colours or COLOURS).get(tag)
    if want is None: return ""
    f = find(lv)
    if f is None: return "fog colour: CameraBackColor not found"
    z, off, old = f
    if tuple(old) == tuple(want): return ""
    d = bytearray(z.multidata[1])
    for n, v in enumerate(want): struct.pack_into("<i", d, off + 1 + 5 * n, int(v))
    z.multidata[1] = bytes(d)
    lv.dirty.add(lv.objects[0])                         # (save() writes the chunk tree, the ZDEF block included)
    return "fog colour %d,%d,%d -> %d,%d,%d" % (tuple(old) + tuple(want))
