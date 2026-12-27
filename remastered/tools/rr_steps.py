"""Remastered and Restored: fair footsteps (owner 12-23, Q56: "footsteps are heard and are accurate").

Every level has the same 60-odd step sounds (SNDC "Steps_<Surface>_<L|R><n>", AllLevels\\Waves\\Steps): the floor
material x shoe map picks a surface's set of 3 variants per foot. A step sound's members are [wave, volume 0-100,
p2, p3, u32]; p2 = 1.70 for every step.

  step_even   the variants of one surface spread up to 15 dB in stock (Bare-foot 14.6, Dirt 10.6, Carpet 7.7, Steel 6.8): one step
              loud, the next quiet, which makes a guard's distance hard to judge. Each variant moves STRENGTH of the
              way (in dB) towards its surface's median volume, by at most CAP_DB - modest, so the stock character stays.
  step_reach  p2 is the step's near distance: within it a step plays at full volume, beyond it the level falls with
              distance (1 / d). Measured in C2_2 (Q56): a walking guard's steps at 5-7 m only reach the harbour
              ambience's peaks, and 47's own steps (the listener is the camera, ~3 m behind him) are quieter than a guard's
              4-6 m away. p2 1.7 -> REACH_M: a guard 7-10 m away is 20 log10(REACH_M / 1.7) ~ 6 dB louder (measured
              +6.0 dB). 47's own steps are ~2.7 m from the camera, so they gain too: measured +4 dB (Q56 notes).

Both edit the level's SDNA / SNDC chunk in an open c47spk Level (build_mod patch_level saves it).
Test: tools/tests/test_footstep_audibility.py (live, DSOAL + process loopback) and its static part.
"""
import math, struct

STRENGTH = 0.5          # how far (in dB) each variant moves towards its surface's median: 0 = stock, 1 = all equal
CAP_DB = 4.0            # the most one variant moves
REACH_M = 3.5           # the steps' near distance (stock 1.70)
PREFIX = "Steps_"

def _sndc(lv):
    ands = lv.root.find("SDNA")
    for c in ands.subchunks:
        if struct.pack(">I", c.tag).decode("latin-1")[::-1] == "SNDC": return c
    return None

def _steps(c):
    """[(multidata index of the volume member, name, volume, p2)] of every step sound."""
    m = c.multidata; n = struct.unpack("<I", m[1])[0]; i = 2; out = []
    for _ in range(n):
        name = m[i + 1].split(b"\0")[0].decode("latin-1")
        if name.startswith(PREFIX):
            out.append((i + 3, name, struct.unpack("<f", m[i + 3])[0], struct.unpack("<f", m[i + 4])[0]))
        i += 7
    if i != len(m): raise ValueError("SNDC: %d of %d entries parsed" % (i, len(m)))
    return out

def surface(name):
    """Steps_Concrete_L1 -> Concrete (both feet share one surface set)."""
    return name[len(PREFIX):].rsplit("_", 1)[0]

def evened(vols, strength=STRENGTH, cap_db=CAP_DB):
    """New volumes for one surface's variants: each moves `strength` of the way (dB) to the median, at most cap_db."""
    med = sorted(vols)[len(vols) // 2] if len(vols) % 2 else math.sqrt(sorted(vols)[len(vols) // 2 - 1] * sorted(vols)[len(vols) // 2])
    out = []
    for v in vols:
        if v <= 0: out.append(v); continue
        d = strength * 20 * math.log10(med / v); d = max(-cap_db, min(cap_db, d))
        out.append(round(v * 10 ** (d / 20), 2))
    return out

def even_steps(lv, strength=STRENGTH, cap_db=CAP_DB):
    c = _sndc(lv)
    if c is None: return ""
    groups = {}
    for k, name, vol, p2 in _steps(c): groups.setdefault(surface(name), []).append((k, vol))
    n = 0
    for s, items in groups.items():
        new = evened([v for _, v in items], strength, cap_db)
        for (k, v), nv in zip(items, new):
            if abs(nv - v) > 0.005: c.multidata[k] = struct.pack("<f", nv); n += 1
    if n: lv.dirty.add(lv.objects[0])
    return "step variants evened x%d" % n if n else ""

def step_reach(lv, reach=REACH_M):
    c = _sndc(lv)
    if c is None: return ""
    n = 0
    for k, name, vol, p2 in _steps(c):
        if p2 < reach: c.multidata[k + 1] = struct.pack("<f", reach); n += 1
    if n: lv.dirty.add(lv.objects[0])
    return "step reach %.1f m x%d" % (reach, n) if n else ""

def table(lv):
    """{name: (volume, p2)} of the level's step sounds (tests)."""
    c = _sndc(lv)
    return {name: (vol, p2) for k, name, vol, p2 in _steps(c)} if c else {}

def restore(lv, tab):
    """Put back the step volumes / p2 of `tab` ({name: (volume, p2)}, e.g. table() of the stock level): the
    footstep test's --stock run plays the mod's level with stock step values."""
    c = _sndc(lv); n = 0
    for k, name, vol, p2 in _steps(c):
        if name in tab and (vol, p2) != tab[name]:
            c.multidata[k] = struct.pack("<f", tab[name][0]); c.multidata[k + 1] = struct.pack("<f", tab[name][1]); n += 1
    if n: lv.dirty.add(lv.objects[0])
    return n
