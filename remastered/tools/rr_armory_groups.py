"""Remastered and Restored: Armory stage 1 - weapons everywhere (feature `armory`; tasks/notes/re-armory.md).

A weapon can be bought for a mission only when the mission's zip has its item group (the level start hands the
purchase over by template) and the laptop's zip has it too (price, name, ammo row). This copies every weapon group
some mission has into every mission and laptop zip that lacks it, with c47lvl.import_subtree:

- refs to objects the target has under another path prefix (AllLevels/Items.zip/... vs AllLevels/MainSetup.zip/.../
  Items.zip/...) are matched by the longest unique path tail of the same class (tail_resolver);
- refs to objects the target does not have at all (an ammo type, a muzzle flash, a bullet trace) are imported FIRST
  (their own subtree, under the matching parent; their refs the same way), then the group;
- laptops never fire a gun: only ammo (Items/Ammonition/...) is imported there, effects / pointers become null refs.

python rr_armory_groups.py IN.zip OUT.zip DONOR_DIR [WEAPON ...]   (DONOR_DIR: a clean install, levels under C*/)
apply_zip(src, out, donors) is what build_mod calls.
"""
import os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47lvl as L

LAPTOP_DEPS = ("Ammonition",)
WHOLE_DEP_GROUPS = True                # a dep whose parent group the target lacks brings that group (False: the pre-042
                                       # behaviour, "no parent ... skipped", for test_armory_traces' mutate)          # path parts a laptop import may pull in (everything else: null ref)

def is_laptop(path): return "_laptop" in os.path.basename(path).lower()

def weapon_groups(lv):
    return {o.name: o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON"}

def parent_of(lv, o):
    for p in lv.objects:
        if any(c is o.chunk for c in p.chunk.subchunks): return p
    return None

def tail_resolver(dst):
    """src object -> dst id of the same object: exact path, else the longest path tail (>= 2 parts) matching exactly
    one dst object of the same name and class. 0 = none."""
    by_name = {}
    for o in dst.objects: by_name.setdefault(o.name, []).append(o)
    def resolve(t):
        tp = L.path_of(t).split("/"); cand = [o for o in by_name.get(t.name, []) if o.classname == t.classname]
        for k in range(len(tp), 1, -1):
            hit = [o for o in cand if L.path_of(o).split("/")[-k:] == tp[-k:]]
            if len(hit) == 1: return hit[0].id
        return 0
    return resolve

def external_refs(src, so):
    """src objects outside so's subtree that so's subtree refers to."""
    sub = L.subtree(src, so); inside = {x.id for x in sub}; out = {}
    for x in sub:
        for v in L._refs_in(x.dbl):
            if v and v not in inside and v in src.byid: out[v] = src.byid[v]
    return list(out.values())

def import_with_deps(dst, src, so, laptop, log, depth=0, seen=None):
    """Import src object so (and its subtree) into dst under its parent's counterpart, after the objects it refers to
    that dst lacks. Returns the new top Obj or None."""
    seen = seen if seen is not None else set()
    if so.id in seen: return None
    seen.add(so.id)
    for t in external_refs(src, so):
        if tail_resolver(dst)(t): continue
        if laptop and not any(p in L.path_of(t).split("/") for p in LAPTOP_DEPS): continue
        import_with_deps(dst, src, t, laptop, log, depth + 1, seen)
    if tail_resolver(dst)(so): return None                    # (a dep already brought it)
    sp = parent_of(src, so)
    pid = tail_resolver(dst)(sp) if sp is not None else 0
    if WHOLE_DEP_GROUPS and not pid and depth and sp is not None and parent_of(src, sp) is not None:
        # a dep whose group the target lacks (the minigun's PosBox_MuzzleExit -> WeaponBulletTrace_06/MiniGunFire01;
        # C1_4 has no WeaponBulletTrace_06): bring the whole group, which brings the dep (playtest 042: the C1_4
        # minigun fired with no bullet trace)
        import_with_deps(dst, src, sp, laptop, log, depth, seen)
        return None
    if not pid:
        log("  %s: no parent for %s in the target - skipped" % (os.path.basename(dst.zpath), L.path_of(so))); return None
    parent = dst.byid[pid]
    n0 = len(dst.lvl_warnings)
    new = L.import_subtree(dst, src, so, parent, missing="null", resolve=tail_resolver(dst))
    w = dst.lvl_warnings[n0:]
    if depth: log("  %s: + %s (needed by the weapon)" % (os.path.basename(dst.zpath), L.path_of(so).split("Items.zip/")[-1]))
    if w and not laptop: log("  %s: %s: %d refs left null: %s" % (os.path.basename(dst.zpath), so.name, len(w), "; ".join(w[:3])))
    return new

def donor_map(donor_dir):
    """{weapon group: (zip path of the first MISSION that has it, Level)}"""
    out = {}
    for z in sorted(glob.glob(os.path.join(donor_dir, "C*", "*.zip"))):
        if not re.match(r"^C\d_\d\.zip$", os.path.basename(z), re.I): continue
        lv = L.open_level(z)
        for w in weapon_groups(lv):
            if w not in out: out[w] = (z, lv)
    return out

def buttons_of(lv):
    """{weapon group name: its InventoryListItems ZBUTTON} (the item menu lists an item only through one)."""
    gid = {o.id: o.name for o in lv.objects if o.classname == "ZITEMGROUPWEAPON"}; out = {}
    for o in lv.objects:
        if o.classname == "ZBUTTON" and o.path[-1:] == ["InventoryListItems"]:
            for v in L._refs_in(o.dbl):
                if v in gid: out.setdefault(gid[v], o)
    return out

def button_donors(donors):
    """{weapon group: (zip, Level, ZBUTTON)} from the first donor level that lists it."""
    out = {}; seen = set()
    for z, lv in donors.values():
        if z in seen: continue
        seen.add(z)
        for w, b in buttons_of(lv).items():
            if w not in out: out[w] = (z, lv, b)
    return out

def apply_zip(src_zip, out_zip, donors, only=None, log=print, buttons=None, repeat_dir=None):
    """Add every donor weapon group the level lacks, and (missions) an item-menu button for every weapon group without
    one; save to out_zip. Returns the names added (groups, and "+button Name"). repeat_dir: the global Repeat.PAL /
    .DXT folder for a PackRepeat level (c47lvl.open_level; default the level's own game folder)."""
    dst = L.open_level(src_zip, repeat_dir); have = weapon_groups(dst); laptop = is_laptop(src_zip); added = []
    for w in sorted(donors):
        if w in have or (only and w not in only): continue
        z, src = donors[w]
        if os.path.abspath(z) == os.path.abspath(src_zip): continue
        if import_with_deps(dst, src, weapon_groups(src)[w], laptop, log) is not None: added.append(w)
    if not laptop:
        bd = buttons if buttons is not None else button_donors(donors)
        has_btn = buttons_of(dst)
        for w in sorted(weapon_groups(dst)):
            if w in has_btn or w not in bd or (only and w not in only): continue
            z, src, b = bd[w]
            if os.path.abspath(z) == os.path.abspath(src_zip): continue
            if import_with_deps(dst, src, b, False, log) is not None: added.append("+button " + w)
    added += secret_weapons(dst, laptop, only)
    if added: L.save(dst, out_zip, base=src_zip)
    return added

# Stage 4, the owner's secret weapons: 47 can take the Taser and the Blowpipe from the orderlies / natives (stock:
# HeroCanPickup 0), and the Chinese sword (an NPC prop: also no button, no name, no price). Prices for the 0-priced.
SECRET = {
    "CloseCombatStungun":      {"HeroCanPickup": 1},
    "RifleBlowgun":            {"HeroCanPickup": 1, "Price": 400.0},
    "PoisonInjection":         {"Price": 300.0},
    "CloseCombatChineseSword": {"HeroCanPickup": 1, "Price": 150.0, "LocaleID": "ChineseSword"},
}
SWORD, SWORD_BTN_FROM = "CloseCombatChineseSword", "CloseCombatKnifeMeatCleaver"
LOCALE = ((b"KnifeMeatCleaver", b"ChineseSword", b"Chinese sword"),)   # build_mod patch_locale: (stock id, new id, name)

def secret_weapons(lv, laptop, only=None):
    """Set the SECRET props on the groups lv has; on missions give the sword a button (a clone of the cleaver's).
    Returns what changed ("secret Name", "+button Name")."""
    out = []; g = weapon_groups(lv)
    for w, props in SECRET.items():
        if w not in g or (only and w not in only): continue
        o = g[w]; ch = False
        for k, v in props.items():
            if o.get(k) != v: o.set(k, v); ch = True
        if ch: lv.dirty.add(o); out.append("secret " + w)
    if not laptop and SWORD in g and (not only or SWORD in only):
        b = buttons_of(lv)
        if SWORD not in b and SWORD_BTN_FROM in b:
            lv.clone_subtree(b[SWORD_BTN_FROM], SWORD)
            c = [o for o in lv.objects if o.classname == "ZBUTTON" and o.name == SWORD][0]
            es = c.dbl.entries; gid_from = weapon_groups(lv)[SWORD_BTN_FROM].id
            for k in range(1, len(es)):
                if es[k][2] == gid_from and isinstance(es[k - 1][2], str):
                    es[k - 1][2] = SECRET[SWORD]["LocaleID"]; es[k][2] = weapon_groups(lv)[SWORD].id
            lv.dirty.add(c); out.append("+button " + SWORD)
    return out

def main():
    a = sys.argv[1:]
    if len(a) < 3: raise SystemExit(__doc__)
    added = apply_zip(a[0], a[1], donor_map(a[2]), set(a[3:]) or None)
    print("%s: %d weapon groups added: %s" % (os.path.basename(a[0]), len(added), ", ".join(added)))

if __name__ == "__main__":
    main()
