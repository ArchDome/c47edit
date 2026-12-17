"""Remastered and Restored: every weapon a level holds gets a row in the in-mission item menu (owner, playtest 010:
"the knife picked up in the C1_3 kitchen disappears from 47's inventory when he holsters it").

The item menu lists an item only through its InventoryListItems ZBUTTON (rr_new_pistols.clone_button). Stock C1_3 has
the CloseCombatKnifeKitchen item group (the kitchen knife on the counter) but no button for it: picked up it sits in
47's hand, and Holster puts it away into nothing (no row = not in the inventory; tools/tests/test_holster_knife.py).
Here each ZITEMGROUPWEAPON without a button gets a clone of the most alike button (same name prefix: CloseCombatKnife*,
CloseCombat*, Gun*, Rifle*, Sub*; else the Beretta's). The clone keeps the donor's monitor picture.

python rr_inventory_rows.py LEVEL.zip [OUT.zip]   (no OUT: list what would be added)
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S
import rr_new_pistols as N

PREFIXES = ("CloseCombatKnife", "CloseCombat", "GunBeretta", "Gun", "RifleSniper", "Rifle", "Sub", "Shotgun")

def _link(o):
    """(string entry index, ref entry index) of an item menu button: [.. (T_STRING, item name), (T_REF, group id) ..]."""
    es = o.dbl.entries
    for k in range(len(es) - 1):
        if es[k][0] == S.T_STRING and isinstance(es[k][2], str) and es[k + 1][0] == S.T_REF: return k, k + 1
    return None

def _buttons(lv):
    """{group id: button} for the level's item menu buttons."""
    out = {}
    for o in lv.objects:
        if o.classname == "ZBUTTON" and o.path[-1:] == ["InventoryListItems"]:
            l = _link(o)
            if l: out[o.dbl.entries[l[1]][2]] = o
    return out

def plan(lv):
    """[(group name, donor group name)] for the weapon groups without an item menu button."""
    btn = _buttons(lv)
    groups = [o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON"]
    have = [g.name for g in groups if g.id in btn]
    out = []
    for g in groups:
        if g.id in btn or g.name.startswith("RR_"): continue          # RR_ groups: hidden on purpose (rr_banana)
        donor = None
        for p in PREFIXES:
            if g.name.startswith(p):
                donor = next((h for h in have if h.startswith(p)), None)
                if donor: break
        donor = donor or next((h for h in have if h.startswith("GunBeretta92")), None) or (have[0] if have else None)
        if donor: out.append((g.name, donor))
    return out

def _short(lv, group):
    """The button's item name: the group's item object (CloseCombatKnifeKitchen -> KnifeKitchen), else the group's."""
    s = group[len("CloseCombat"):] if group.startswith("CloseCombat") else group
    return s if any(o.name == s for o in lv.objects) else group

def add_row(lv, group, donor):
    grp = lambda n: next(o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == n)
    src = _buttons(lv).get(grp(donor).id)
    if src is None or any(o.classname == "ZBUTTON" and o.name == group for o in lv.objects): return False
    lv.clone_subtree(src, group)
    c = next(o for o in lv.objects if o.classname == "ZBUTTON" and o.name == group)   # ids shift: by name
    k, r = _link(c)
    c.dbl.entries[k][2] = _short(lv, group); c.dbl.entries[r][2] = grp(group).id
    lv.dirty.add(c)
    return True

def apply_zip(src, out, log=print):
    lv = S.Level(src)
    made = [g for g, d in plan(lv) if add_row(lv, g, d)]
    if not made:
        if src != out: shutil.copy2(src, out)
        return ""
    tmp = out + ".rows_tmp.zip"                         # Level.save refuses its own source file
    lv.save(tmp); del lv
    os.replace(tmp, out)
    return "item menu rows for " + ", ".join(made)

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    if len(sys.argv) == 2:
        print(plan(S.Level(sys.argv[1])) or "nothing to add")
    else:
        print(apply_zip(sys.argv[1], sys.argv[2]) or "nothing to add")
