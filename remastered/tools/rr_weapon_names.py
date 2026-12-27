"""Remastered and Restored: which weapons 47 can carry in a mission of THIS build, for scripts that search him.

A script asks for an item by its template name (Item.GetRef(iRefHitman, "GunHardBaller")), so a list written for the
stock level misses what our features add: the new Silverballers (new_silverballers), the second copy of every pistol
(dual_pistols, "<name>2") and every other mission's weapons (armory). Used by rr_patdown.py (the brothel search in C1_4)
and rr_swat_ids.py (the SWAT ID check in C5_1). tools/tests/test_frisk_weapons.py checks the lists against the levels.
"""
import rr_new_pistols, rr_second_pistols

WIRE = "CloseCombatPianoWire"            # never found by a search

# every ZITEMGROUPWEAPON of the 13 clean missions but the fibre wire: what rr_armory_groups puts into every mission
ARMORY = ["CloseCombatChineseSword", "CloseCombatKnifeKitchen", "CloseCombatKnifeMeatCleaver", "CloseCombatKnifeOyabun",
          "CloseCombatKnifePentagon", "CloseCombatStungun", "GunBeretta92", "GunBeretta92_Silenced", "GunDerringer",
          "GunDeserteagle", "GunHardBaller", "GunLugerP08", "GunSawnOffShotgun", "PoisonInjection", "RifleBlowgun",
          "RifleFranchiPA3Pumpgun", "RifleKalashnikovAK47", "RifleKalasknikovAK103", "RifleM16A2", "RifleM60",
          "RifleMinigun", "RiflePersuaderWood", "RifleR93Tactical", "RifleWaltherWA2000", "SubHKMP5", "SubHKMP5SD", "SubUzi"]

def is_gun(name): return name.startswith(("Gun", "Sub", "Rifle"))

def with_features(base, on, guns_only=False):
    """`base` (the level's own weapons, a list) + what the switches that are on add to it. on(key) -> bool."""
    out = list(base)
    def add(n):
        if n not in out and (is_gun(n) or not guns_only): out.append(n)
    if on("armory"):
        for n in ARMORY: add(n)
    if on("new_silverballers"):          # cloned from a pistol the level has (after the armory, as in build_mod)
        for src, new, _ in rr_new_pistols.CLONES:
            if src in out: add(new)
    if on("dual_pistols"):
        for src, new, _, _ in rr_second_pistols.SECOND:
            if src in out: add(new)
    return out
