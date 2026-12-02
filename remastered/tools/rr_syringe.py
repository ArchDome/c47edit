"""Remastered and Restored: the sedative syringe in the shop (feature `syringe`, default off;
tasks/notes/re-nonlethal.md stage 1).

The shop lists an item when (a) HitmanDlc's static shop table has it - PoisonInjection is table slot 8, close-combat
section, bit 0x100 (0x0feb63b0, 24-byte entries; FIXES "Silverballer as a separate shop item") - and (b) the laptop's
StateEquipment object enables that bit in its close-combat mask: the 4th value after the class block
("<end ZWINGROUP_StateEquipment>": 3 money values, then the masks close combat, pistols, SMGs, rifles ...).
A mission also needs the item itself (the PoisonInjection item group, its inventory-list entry, Full / Empty states,
the model) or the bought syringe is not there: stock, only C5_1 (and its laptop) carries them.

This script does the safe part only:
  shop_zip(laptop.zip, out.zip)  sets the bit where the laptop HAS the PoisonInjection item group (else unchanged);
  report(game_dir)               lists the laptops / mission levels with and without the item group.
Copying the item into the other levels and laptops (item group + list entry + states + model + textures, object refs
remapped) is the next step and needs a game run to verify; not done here.

python rr_syringe.py report [GAME_DIR]
python rr_syringe.py shop LAPTOP.zip OUT.zip
"""
import os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S

BIT = 0x100                    # shop table slot 8: PoisonInjection (close combat)
CC_MASK_INDEX = 3              # after the StateEquipment class block: money x3, then the close-combat mask

def has_item(lv):
    for o in lv.objects:
        if o.name != "PoisonInjection": continue
        try:
            if any(n == "LocaleID" for n, t, v in o.props()): return True
        except Exception:
            pass
    return False

def cc_entry(lv):
    """The StateEquipment object and the DBL entry of its close-combat mask (None if not found)."""
    for o in lv.objects:
        if o.name != "StateEquipment": continue
        names = [n for n, t, v in o.props()]
        if "<end ZWINGROUP_StateEquipment>" not in names: continue
        end = names.index("<end ZWINGROUP_StateEquipment>")
        i = end + 1 + CC_MASK_INDEX
        if i < len(o.dbl.entries): return o, o.dbl.entries[i]
    return None, None

def shop(lv):
    """Set the syringe's bit in the close-combat mask if the laptop has the item. Returns 'set', 'already', 'no item', 'no mask'."""
    if not has_item(lv): return "no item"
    o, e = cc_entry(lv)
    if o is None or not isinstance(e[2], int): return "no mask"
    if e[2] & BIT: return "already"
    e[2] = e[2] | BIT; lv.dirty.add(o)
    return "set"

def shop_zip(src, dst):
    lv = S.Level(src)
    r = shop(lv)
    if r == "set":
        t = dst + ".tmp.zip"; lv.save(t); os.replace(t, dst)
    return r

def report(game_dir):
    out = []
    for z in sorted(glob.glob(os.path.join(game_dir, "C*", "C?_?*.zip"))):
        b = os.path.basename(z)
        if "_Pre" in b: continue
        try: lv = S.Level(z)
        except Exception as ex: out.append((b, "unreadable: %s" % ex)); continue
        line = "item" if has_item(lv) else "-"
        if "_lap" in b.lower():
            o, e = cc_entry(lv)
            line += ", close-combat mask %s" % (hex(e[2]) if o is not None and isinstance(e[2], int) else "?")
        out.append((b, line))
    return out

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "report":
        gd = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "Hitman Codename 47 GOG FRESH")
        for b, l in report(gd): print("%-20s %s" % (b, l))
    elif len(sys.argv) == 4 and sys.argv[1] == "shop":
        print(shop_zip(sys.argv[2], sys.argv[3]))
    else:
        print(__doc__)
