r"""EAX room table of a level (Pack.SPK > SDNA > SMOR "rooms"), read and edited with c47spk (feature eax_tuning, tools/build_mod.py).

The sound engine (Sound.dll CEAXLISTENER, HitmanDlc "Room name %s / fEnvironmentSize / fDecayTime ...") gets, for the room 47 is in, the
EAX 2.0 listener properties of that room; with DSOAL (eax_reverb) they become OpenAL Soft EFX reverb. Each room in the level is one record in
the SMOR multi-chunk: [name entry: "<zip>\<room group>"] then 14 four-byte parameters, three zeros and the next room's id:
    +1 preset (EAX 2 environment id: 0 GENERIC 1 PADDEDCELL 2 ROOM 3 BATHROOM 4 LIVINGROOM 5 STONEROOM 6 AUDITORIUM 7 CONCERTHALL 8 CAVE 9 ARENA
       10 HANGAR 11 CARPETEDHALLWAY 12 HALLWAY 13 STONECORRIDOR 14 ALLEY 15 FOREST 16 CITY 17 MOUNTAINS 18 QUARRY 19 PLAIN 20 PARKINGLOT
       21 SEWERPIPE 22 UNDERWATER 23 DRUGGED 24 DIZZY 25 PSYCHOTIC)
    +2 environment size (float, m)     +3 diffusion (float 0-1)     +4 room level (int, mB)    +5 room HF level (int, mB)
    +6 reflections level (int, mB)     +7 reflections delay (float, s)    +8 reverb level (int, mB)     +9 reverb delay (float, s)
    +10 decay time (float, s)          +11 decay HF ratio (float)   +12 rolloff factor (float)  +13 air absorption HF (float, mB/m)   +14 flags (int)
(verified on C1_4: C1-4_RoadOutside07 = preset 16 CITY, size 7.5, diffusion 0.5, room -1000, HF -800, reflections -2273 / 0.007 s, reverb -1691 / 0.011 s,
decay 1.49 s, HF ratio 0.67, rolloff 0, air absorption -5, flags 63 = exactly EAX's CITY values.) The numbers of a room are the level designer's; they are
what the options screen's "Use EAX" plays through DSOAL. Nothing here runs the sound: it edits the numbers.
CLI: python c47_eax.py [level.zip ...]      list rooms (default: the built C1_4) with their parameters
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c47spk as S

PRESETS = ["GENERIC", "PADDEDCELL", "ROOM", "BATHROOM", "LIVINGROOM", "STONEROOM", "AUDITORIUM", "CONCERTHALL", "CAVE", "ARENA", "HANGAR",
           "CARPETEDHALLWAY", "HALLWAY", "STONECORRIDOR", "ALLEY", "FOREST", "CITY", "MOUNTAINS", "QUARRY", "PLAIN", "PARKINGLOT",
           "SEWERPIPE", "UNDERWATER", "DRUGGED", "DIZZY", "PSYCHOTIC"]
# field name -> (offset after the name entry, "i" int or "f" float)
FIELDS = {"preset": (1, "i"), "size": (2, "f"), "diffusion": (3, "f"), "room": (4, "i"), "room_hf": (5, "i"), "reflections": (6, "i"),
          "reflections_delay": (7, "f"), "reverb": (8, "i"), "reverb_delay": (9, "f"), "decay": (10, "f"), "decay_hf_ratio": (11, "f"),
          "rolloff": (12, "f"), "air_absorption": (13, "f"), "flags": (14, "i")}

def rooms_chunk(lv):
    sn = lv.root.find("SDNA")
    return sn.find("SMOR") if sn is not None else None

def records(lv):
    """[(index of the name entry, name)] of every room record."""
    ch = rooms_chunk(lv)
    out = []
    if ch is None: return out
    md = ch.multidata
    for i, e in enumerate(md):
        if len(e) > 4 and b"\\" in e and i + 14 < len(md) and all(len(md[i + k]) == 4 for k in range(1, 15)):
            out.append((i, e.rstrip(b"\0").decode("latin-1")))
    return out

def get(lv, i):
    md = rooms_chunk(lv).multidata
    return {k: struct.unpack("<" + t, md[i + o])[0] for k, (o, t) in FIELDS.items()}

def put(lv, i, **kw):
    md = rooms_chunk(lv).multidata
    for k, v in kw.items():
        o, t = FIELDS[k]; md[i + o] = struct.pack("<" + t, int(round(v)) if t == "i" else float(v))

def table(lv):
    return [(n, get(lv, i)) for i, n in records(lv)]

# ------------------------------------------------------------------ tuning (feature eax_tuning)
LIMITS = {"room": (-10000, 0), "room_hf": (-10000, 0), "reflections": (-10000, 1000), "reverb": (-10000, 2000), "decay": (0.1, 20.0),
          "decay_hf_ratio": (0.1, 2.0), "reflections_delay": (0.0, 0.3), "reverb_delay": (0.0, 0.1), "diffusion": (0.0, 1.0), "size": (1.0, 100.0),
          "air_absorption": (-100.0, 0.0), "rolloff": (0.0, 10.0)}
INI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mod", "eax_tuning.ini")
if not os.path.exists(INI):                            # inside the installer: the bundled copy (package_nexus.DATA_FILES)
    INI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eax_tuning.ini")

def load_table(path=INI, variant=None):
    """mod/eax_tuning.ini -> {"global": {...}, "preset": {NAME: {...}}, "room": {name: {...}}} (values float). `variant`: the section prefix
    ("a" reads [a global] / [a preset X] / [a room Y]); None = [global] / [preset X] / [room Y]."""
    t = {"global": {}, "preset": {}, "room": {}}
    sec = None
    pre = (variant + " ") if variant else ""
    for line in open(path, encoding="utf8"):
        line = line.split(";")[0].strip()
        if not line: continue
        if line.startswith("["):
            parts = line.strip("[]").strip().split(None, 1 + (1 if pre else 0))
            if pre and (not parts or parts[0] != variant): sec = None; continue
            parts = parts[1:] if pre else parts
            if parts and parts[0] == "global": sec = t["global"]
            elif len(parts) == 2 and parts[0] in ("preset", "room"): sec = t[parts[0]].setdefault(parts[1].strip(), {})
            else: sec = None
            continue
        if sec is not None and "=" in line:
            k, v = line.split("=", 1); sec[k.strip()] = float(v)
    return t

def _ops(r, ops):
    """Apply one section: reverb_db (adds db * 100 mB to reverb and reflections), <field>_scale, <field>_add, <field> (absolute)."""
    if "reverb_db" in ops:
        for f in ("reverb", "reflections"): r[f] += 100.0 * ops["reverb_db"]
    for f in FIELDS:
        if f in ("preset", "flags"): continue
        if f + "_scale" in ops: r[f] *= ops[f + "_scale"]
        if f + "_add" in ops: r[f] += ops[f + "_add"]
        if f in ops: r[f] = ops[f]

def tune(r, name, table):
    """New parameter dict for room `name` (the part after the last backslash) with parameters r: global, then its preset, then its own section."""
    r = dict(r); short = name.split("\\")[-1]
    _ops(r, table["global"])
    pn = PRESETS[int(r["preset"])] if 0 <= int(r["preset"]) < len(PRESETS) else None
    if pn in table["preset"]: _ops(r, table["preset"][pn])
    if short in table["room"]: _ops(r, table["room"][short])
    for f, (lo, hi) in LIMITS.items(): r[f] = min(hi, max(lo, r[f]))
    return r

def apply(lv, table=None, variant=None):
    """Tune every room of level `lv` in place; returns how many rooms changed (0 = no table / no rooms). Caller marks lv dirty."""
    table = table or load_table(variant=variant)
    n = 0
    for i, name in records(lv):
        old = get(lv, i); new = tune(old, name, table)
        ch = {k: v for k, v in new.items() if k not in ("preset", "flags") and (abs(v - old[k]) > 1e-9)}
        if ch: put(lv, i, **ch); n += 1
    return n

if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "re"))
    import headless
    paths = sys.argv[1:] or [os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")]
    for p in paths:
        lv = S.Level(p); print(p, len(records(lv)), "rooms")
        for n, r in table(lv):
            print("  %-44s %-15s size %5.1f diff %.2f room %5d HF %5d refl %5d/%.3f rev %5d/%.3f decay %.2f HFr %.2f rolloff %.1f air %.1f flags %d" % (
                n.split("\\")[-1][:44], PRESETS[r["preset"]] if 0 <= r["preset"] < 26 else r["preset"], r["size"], r["diffusion"], r["room"], r["room_hf"],
                r["reflections"], r["reflections_delay"], r["reverb"], r["reverb_delay"], r["decay"], r["decay_hf_ratio"], r["rolloff"], r["air_absorption"], r["flags"]))
