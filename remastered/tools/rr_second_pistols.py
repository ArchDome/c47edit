"""Remastered and Restored: a SECOND copy of every pistol in the laptop shop, for the game's own dual wield (owner,
2026-12-10: "buy two of each pistol"; feature `dual_pistols`, on by default since 2026-12-25; tasks/notes/a2-buymenu.md).

Dual wield = in the item menu hold Tab (the mod's DualKey) and click two pistols: 47 holds both (right = the first,
left = the second; game-checked with any two DIFFERENT pistol items). Two of the SAME item merge in the inventory, so
the second copy is its own item: a clone of the pistol's whole item group (models, sounds, stats come along) named
<item>2, with its inventory button, a locale name = the first copy's (build_mod patch_locale;
playtest 030 dropped the " (2nd)" suffix) and a row in HitmanDlc's
item table (c47menu shop_rows.rs, [Menu] DualBuy=1: flags = pistols | the bit below, the rest copied from the first
copy's row). It is NEVER listed in the shop (no laptop gets its bit): the shop's "2x" box on the first copy's row
(c47menu dual_buy.rs) charges twice and hands this item over at the mission start. Missions only.

Runs after rr_new_pistols (the Silverballer / SD clones, when new_silverballers = yes, are copied with the owner's
models and sounds) and after the Derringer sounds.

python rr_second_pistols.py LEVEL.zip OUT.zip
"""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S
import rr_new_pistols as N

# (first copy, second copy, the first copy's shop bit, the second copy's bit) - pistols section 0x0102; bits 0x100..
# 0x4000 are free (stock 1 2 4 8 0x10 0x40; the new Silverballers 0x80 / 0x20). Keep in step with shop_rows.rs SECOND.
SECOND = (("GunHardBaller", "GunHardBaller2", 0x01, 0x100),
          ("GunSilverballer", "GunSilverballer2", 0x80, 0x200),
          ("GunSilverballerSD", "GunSilverballerSD2", 0x20, 0x400),
          ("GunBeretta92", "GunBeretta92_2", 0x04, 0x800),
          ("GunBeretta92_Silenced", "GunBeretta92_Silenced2", 0x40, 0x1000),
          ("GunDeserteagle", "GunDeserteagle2", 0x02, 0x2000),
          ("GunDerringer", "GunDerringer2", 0x10, 0x4000))
SUFFIX = b""                   # locale: the first copy's own name(s) + this (playtest 030: no " (2nd)" in the inventory)

def pistol_mask(lv):
    """(StateEquipment object, DBL index of its pistol mask) or (None, None)."""
    for o in lv.objects:
        if o.name != "StateEquipment": continue
        names = [e[0] for e in o.props()]
        if "<end ZWINGROUP_StateEquipment>" in names:
            return o, names.index("<end ZWINGROUP_StateEquipment>") + 1 + N.PISTOL_MASK_INDEX
    return None, None

def clone_items(lv):
    """Clone each first copy that is here (and has no second copy yet), with its inventory button; the new names."""
    made = []
    for src, new, _, _ in SECOND:
        g = N.item_group(lv, src)
        if g is None or any(o.name == new for o in lv.objects): continue
        c = lv.clone_subtree(g, new)
        for e in c.dbl.entries:                       # LocaleID (and any other own-name string) -> the new name
            if isinstance(e[2], str) and e[2].lower() == src.lower(): e[2] = new   # case-blind ("GunDesertEagle")
        lv.dirty.add(c); made.append(new)
    for src, new, _, _ in SECOND:                     # the button keeps the first copy's picture (N.PICS has no entry)
        if new in made: N.clone_button(lv, src, new)
    return made

def apply_zip(src, out, log=print):
    """One level zip (mission or laptop); returns a short note ('' = nothing to do)."""
    lv = S.Level(src)
    made = clone_items(lv)
    if not made:
        if src != out: shutil.copy2(src, out)
        return ""
    lv.dirty.add(lv.objects[0])
    tmp = os.path.join(tempfile.gettempdir(), "c47_second_%d.zip" % os.getpid())
    lv.save(tmp); shutil.move(tmp, out)
    return "hidden second pistols x%d" % len(made)

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    print(apply_zip(sys.argv[1], sys.argv[2]) or "nothing to do")
