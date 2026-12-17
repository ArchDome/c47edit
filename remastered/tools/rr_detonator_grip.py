"""Remastered and Restored: C1_2 - the car bomb's detonator sits better in 47's hand (switch `detonator_grip`).

Playtest 007: "adjust the detonator model's hand placement (clips into 47's leg)". After the bomb is placed,
C1_2_MissionControl gives 47 the item BombCarIgnition (Items/BombCarIgnition, model BombCar_Ignition, 104 verts).
Its model has the same in-hand transform as every small hand item (envelopes, keys, the other remotes, knives:
rotation x->-z, y->-y, z->-x, grip offset (12.67, 1.76, -0.40)), but its mesh is not built round that grip: in the item
group's frame it spans x 1.4..9.7, y -20.5..1.9, z -45.1..4.1 - 49 cm sticking out sideways from the hand (the
BombRemote "Remote" is centred: z -10.6..11.2). The group frame is the hand's: the pistols' muzzles lie along -x.

Fix (MODE "forward"): turn the model about the grip's y axis so its long side runs along -x (where a pistol's barrel
points - those don't clip the leg) and centre it on the grip in y and z. MODE "centre" only moves it so its middle is
where the Remote's is (half the length still sideways). The model gets its own new matrix (XTMP) and position (SOPP)
entries; the shared ones stay as they are. Not seen in game yet: check with a screenshot of 47 holding it.
"""
import math, struct
import numpy as np

ITEM_PATH_END = ["Items", "BombCarIgnition"]
MODEL = "BombCar_Ignition"
MODE = "forward"

# row-vector convention (c47_to_glb.obj_matrix): group = local @ R + t
FORWARD_R = np.array([[0.0, 0.0, -1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]])    # x' = z, z' = -x: -z -> -x

def _matrix(lv, p):
    """Object header p -> 4x4 local matrix (row vectors), decoded like c47_to_glb.obj_matrix: header field 3 = XTMP
    index (16 bytes: r2.x, r2.y, r1.x, r1.y in 2^30 fixed point, bit 0 of the first of each pair = sign of z),
    field 4 = SOPP byte offset of the position."""
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, p[4])
    mo = struct.unpack_from("<4i", lv.root.find("XTMP").maindata, p[3] * 16)
    mc = [v / 1073741824.0 for v in mo]
    r2 = np.array([mc[0], mc[1], math.sqrt(max(0.0, 1 - mc[0] ** 2 - mc[1] ** 2))])
    r1 = np.array([mc[2], mc[3], math.sqrt(max(0.0, 1 - mc[2] ** 2 - mc[3] ** 2))])
    if mo[0] & 1: r2[2] = -r2[2]
    if mo[2] & 1: r1[2] = -r1[2]
    m = np.identity(4); m[0, :3] = np.cross(r1, r2); m[1, :3] = r1; m[2, :3] = r2; m[3, :3] = pos
    return m

def _encode(R):
    """XTMP entry (4 i32) for rotation rows R (r0, r1, r2): r2.x, r2.y, r1.x, r1.y in 2^30 fixed point; bit 0 of the
    first of each pair = the sign of that row's z (obj_matrix's decoding)."""
    def pair(r):
        a = int(round(r[0] * 1073741824.0)); b = int(round(r[1] * 1073741824.0))
        a = (a & ~1) | (1 if r[2] < 0 else 0)
        return [max(-2**31, min(2**31 - 1, a)), max(-2**31, min(2**31 - 1, b))]
    return struct.pack("<4i", *(pair(R[2]) + pair(R[1])))

def _verts(lv, p):
    pver = lv.root.find("REVP")
    return np.frombuffer(pver.maindata, np.float32, p[10] * 3, p[6] * 4).reshape(-1, 3)

def new_transform(lv, o, mode=MODE):
    """(R', t') for the model: the old transform followed by a turn / shift in the item group's frame."""
    p = lv.header(o.hoff); M = _matrix(lv, p); R, t = M[:3, :3], M[3, :3]
    g = _verts(lv, p) @ R + t
    Ra = FORWARD_R if mode == "forward" else np.identity(3)
    g2 = g @ Ra
    lo, hi = g2.min(0), g2.max(0); mid = (lo + hi) / 2
    if mode == "forward":
        d = np.array([0.0, -mid[1], -mid[2]])         # centred on the grip across; the length runs out along -x
        d[0] = max(0.0, -hi[0])                       # (its near end no further back than the grip)
    else:
        d = np.array([2.1, 0.25, 0.3]) - mid          # where the BombRemote Remote's middle is
    return R @ Ra, t @ Ra + d

def apply(lv, mode=MODE):
    """Give the detonator model its own turned / shifted transform. Returns 1 if changed."""
    hits = [o for o in lv.objects if o.name == MODEL and o.path[-2:] == ITEM_PATH_END]
    if len(hits) != 1: return 0
    o = hits[0]
    R2, t2 = new_transform(lv, o, mode)
    ppos, pmtx = lv.root.find("SOPP"), lv.root.find("XTMP")
    sopp = bytearray(ppos.maindata); poff = len(sopp); sopp += struct.pack("<3f", *[float(v) for v in t2])
    xtmp = bytearray(pmtx.maindata); midx = len(xtmp) // 16; xtmp += _encode(R2)
    ppos.maindata = bytes(sopp); pmtx.maindata = bytes(xtmp)
    heads = bytearray(lv.phea.maindata)
    struct.pack_into("<I", heads, o.hoff + 12, midx); struct.pack_into("<I", heads, o.hoff + 16, poff)
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    return 1

def bounds(lv):
    """The model's extent in the item group's frame now (tests / notes)."""
    o = [o for o in lv.objects if o.name == MODEL and o.path[-2:] == ITEM_PATH_END][0]
    p = lv.header(o.hoff); M = _matrix(lv, p)
    g = _verts(lv, p) @ M[:3, :3] + M[3, :3]
    return g.min(0), g.max(0)
